"""Official Website Finder: verify candidate websites via permitted sources and HTML/JSON-LD evidence."""
from __future__ import annotations

import json
import re
from urllib.parse import quote, urlsplit

from bs4 import BeautifulSoup

from ..database import now
from sqlalchemy import select
from ..models import Company
from ..review import log
from ..net import AccessRestrictedError, SafeHttpClient, SSRFBlockedError
from ..safety import website

_CORP_STOPWORDS = {
    "pvt",
    "ltd",
    "limited",
    "private",
    "inc",
    "llc",
    "llp",
    "corp",
    "corporation",
    "technologies",
    "technology",
    "solutions",
    "services",
    "india",
    "global",
    "the",
    "and",
    "of",
}


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    filtered = {w for w in words if w not in _CORP_STOPWORDS and len(w) >= 2}
    return filtered or set(words)


def _extract_org_signals(html: str) -> tuple[str, list[str], str | None]:
    soup = BeautifulSoup(html, "lxml")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    names: list[str] = []
    for meta_sel in (
        ('meta[property="og:site_name"]', "content"),
        ('meta[name="application-name"]', "content"),
        ('meta[name="author"]', "content"),
    ):
        el = soup.select_one(meta_sel[0])
        if el and el.get(meta_sel[1]):
            names.append(str(el.get(meta_sel[1])).strip())
    canonical = None
    can_el = soup.select_one('link[rel="canonical"]')
    if can_el and can_el.get("href"):
        canonical = str(can_el.get("href")).strip()
    for script in soup.select('script[type="application/ld+json"]'):
        raw = script.string or script.get_text()
        if not raw:
            continue
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            continue
        stack = payload if isinstance(payload, list) else [payload]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                if "@graph" in node and isinstance(node["@graph"], list):
                    stack.extend(node["@graph"])
                kind = str(node.get("@type", "")).lower()
                if "organization" in kind or "corporation" in kind or "governmentorganization" in kind:
                    if isinstance(node.get("name"), str):
                        names.append(node["name"].strip())
    return title, names, canonical


async def find_candidate_via_wikidata(company_name: str, client: SafeHttpClient) -> tuple[str | None, str | None]:
    """Query Wikidata public API (when permitted) for official website (P856) without guessing."""
    search_url = (
        "https://www.wikidata.org/w/api.php?action=wbsearchentities&format=json&language=en&limit=3&search="
        + quote(company_name)
    )
    if not (await client.check_robots(search_url, rpm=15)).allowed:
        return None, None
    resp = await client.fetch(search_url, rpm=15, same_host=True)
    data = json.loads(resp.text)
    target_tokens = _tokens(company_name)
    for item in data.get("search", []):
        label = item.get("label", "")
        qid = item.get("id")
        if not qid or not target_tokens:
            continue
        overlap = len(target_tokens & _tokens(label)) / max(1, len(target_tokens))
        if overlap < 0.5:
            continue
        entity_url = f"https://www.wikidata.org/wiki/Special:EntityData/{qid}.json"
        if not (await client.check_robots(entity_url, rpm=15)).allowed:
            return None, None
        e_resp = await client.fetch(entity_url, rpm=15, same_host=True)
        e_data = json.loads(e_resp.text)
        entity = e_data.get("entities", {}).get(qid, {})
        claims = entity.get("claims", {})
        p856 = claims.get("P856", [])
        for claim in p856:
            val = claim.get("mainsnak", {}).get("datavalue", {}).get("value")
            if isinstance(val, str):
                try:
                    clean = website(val if val.startswith("https://") else val.replace("http://", "https://", 1))
                    return clean, f"Wikidata entity {qid} ({label}) P856"
                except ValueError:
                    continue
    return None, None


async def _assess_website(
    db,
    company: Company,
    client: SafeHttpClient,
    *,
    candidate_url: str | None = None,
    use_wikidata: bool = False,
) -> dict:
    """Discover (from permitted evidence) and verify a company's official website.

    Never guesses a domain and automatically marks it verified.
    """
    evidence_items: list[str] = []
    target = candidate_url or company.website
    if not target and use_wikidata:
        try:
            wd_url, wd_note = await find_candidate_via_wikidata(company.name, client)
            if wd_url:
                target = wd_url
                evidence_items.append(f"Candidate from {wd_note}")
        except Exception as exc:
            evidence_items.append(f"Wikidata lookup unavailable: {exc}")

    if not target:
        company.website_status = "unknown"
        company.verification_confidence = 0.0
        company.verification_evidence = "; ".join(evidence_items) or "No candidate website provided"
        company.last_verified_at = now()
        return {
            "company_id": company.id,
            "website_status": company.website_status,
            "official_domain": company.official_domain,
            "confidence": company.verification_confidence,
            "evidence": company.verification_evidence,
        }

    try:
        clean_target = website(target)
    except ValueError as exc:
        company.website_status = "invalid"
        company.verification_confidence = 0.0
        company.verification_evidence = f"Invalid URL ({exc})"
        company.last_verified_at = now()
        return {
            "company_id": company.id,
            "website_status": company.website_status,
            "official_domain": company.official_domain,
            "confidence": company.verification_confidence,
            "evidence": company.verification_evidence,
        }

    try:
        robots = await client.check_robots(clean_target, rpm=10)
        evidence_items.append(f"robots.txt={robots.status}")
        if not robots.allowed:
            company.website = clean_target
            company.official_domain = urlsplit(clean_target).hostname
            company.website_status = "candidate"
            company.verification_confidence = 0.2
            company.verification_evidence = "; ".join(evidence_items + ["Root fetch disallowed by robots.txt"])
            company.last_verified_at = now()
            return {
                "company_id": company.id,
                "website_status": company.website_status,
                "official_domain": company.official_domain,
                "confidence": company.verification_confidence,
                "evidence": company.verification_evidence,
            }

        resp = await client.fetch(clean_target, rpm=10)
    except (SSRFBlockedError, AccessRestrictedError) as exc:
        company.website_status = "unreachable" if isinstance(exc, AccessRestrictedError) else "invalid"
        company.verification_confidence = 0.0
        company.verification_evidence = "; ".join(evidence_items + [str(exc)])
        company.last_verified_at = now()
        return {
            "company_id": company.id,
            "website_status": company.website_status,
            "official_domain": company.official_domain,
            "confidence": company.verification_confidence,
            "evidence": company.verification_evidence,
        }
    except Exception as exc:
        company.website = company.website or clean_target
        company.official_domain = urlsplit(clean_target).hostname
        company.website_status = "unreachable"
        company.verification_confidence = 0.0
        company.verification_evidence = "; ".join(evidence_items + [f"Fetch error: {exc}"])
        company.last_verified_at = now()
        return {
            "company_id": company.id,
            "website_status": company.website_status,
            "official_domain": company.official_domain,
            "confidence": company.verification_confidence,
            "evidence": company.verification_evidence,
        }

    final_host = urlsplit(resp.final_url).hostname or ""
    title, org_names, canonical = _extract_org_signals(resp.text)
    company_tokens = _tokens(company.name)
    signal_texts = [title, *org_names]
    host_label = final_host.removeprefix("www.").split(".")[0]
    best_overlap = 0.0
    for sig in signal_texts:
        sig_tokens = _tokens(sig)
        if company_tokens and sig_tokens:
            score = len(company_tokens & sig_tokens) / len(company_tokens)
            best_overlap = max(best_overlap, score)

    domain_match = any(tok in host_label for tok in company_tokens if len(tok) >= 3)
    confidence = 0.25  # reachable HTTPS 2xx
    if best_overlap >= 0.5:
        confidence += 0.45 * min(1.0, best_overlap)
    elif best_overlap > 0:
        confidence += 0.2 * best_overlap
    if org_names and best_overlap >= 0.5:
        confidence += 0.15
    if domain_match:
        confidence += 0.15
    if canonical and urlsplit(canonical).hostname == final_host:
        confidence += 0.05
    confidence = round(min(1.0, confidence), 2)

    same_domain = final_host.removeprefix("www.") == (urlsplit(clean_target).hostname or "").removeprefix("www.")
    text = BeautifulSoup(resp.text[:524288], "lxml").get_text(" ", strip=True)
    legal_match = company.name.casefold() in text.casefold()
    named = any(_tokens(n) == company_tokens for n in org_names)
    conflict = (not same_domain or (canonical and urlsplit(canonical).hostname and
                urlsplit(canonical).hostname.removeprefix("www.") != final_host.removeprefix("www."))
                or (org_names and not named))
    if conflict:
        evidence_items.append("Identity or redirect conflict, manual review required")
    verified = bool(resp.status_code == 200 and not conflict and domain_match
                    and (legal_match or (named and best_overlap == 1)))
    if legal_match:
        evidence_items.append("Full registered name on site")
    company.website = resp.final_url
    company.official_domain = final_host
    company.website_status = "verified" if verified else "candidate"
    company.verification_confidence = confidence
    if verified and company.company_status == "discovered":
        company.company_status = "verified"

    evidence_items.append(f"HTTP {resp.status_code} at {resp.final_url}")
    if title:
        evidence_items.append(f"title={title[:90]!r}")
    if org_names:
        evidence_items.append(f"org={org_names[0][:80]!r}")
    evidence_items.append(f"confidence={confidence}")
    company.verification_evidence = "; ".join(evidence_items)
    company.last_verified_at = now()
    return {
        "company_id": company.id,
        "website_status": company.website_status,
        "official_domain": company.official_domain,
        "confidence": company.verification_confidence,
        "evidence": company.verification_evidence,
    }


async def verify_company_website(db, company, client, *, candidate_url=None, use_wikidata=False):
    previous = company.website_status
    previous_url = company.website
    requested = candidate_url or company.website
    result = await _assess_website(db, company, client, candidate_url=candidate_url, use_wikidata=use_wikidata)
    destination = company.website
    with db.no_autoflush:
        conflict = destination and db.scalar(select(Company.id).where(
            Company.id != company.id, (Company.website == destination) |
            (Company.official_domain == urlsplit(destination).hostname)))
    if conflict:
        company.website = previous_url
        company.website_status = "invalid"
        company.verification_evidence = f"Identity conflict with company #{conflict}"
        company.verification_confidence = 0
    if company.website_status != "verified":
        company.official_domain = None
        if company.company_status == "verified":
            company.company_status = "discovered"
    log(db, "company", company.id, "website", previous, company.website_status,
        requested=requested, final=destination, confidence=company.verification_confidence,
        evidence=company.verification_evidence)
    db.commit()
    return {**result, "website_status": company.website_status, "official_domain": company.official_domain,
            "evidence": company.verification_evidence, "confidence": company.verification_confidence}

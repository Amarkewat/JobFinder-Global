"""Official Website Discovery & Multi-Signal Employer Identity Verification Engine."""
from __future__ import annotations

from datetime import timedelta
import json
import re
from urllib.parse import quote, urlsplit

from bs4 import BeautifulSoup
from sqlalchemy import select

from ..database import now
from ..models import Company, CompanyWebsiteCandidate
from ..net import AccessRestrictedError, BudgetExceededError, SafeHttpClient, SSRFBlockedError
from ..review import log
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

_PARKED_RE = re.compile(
    r"\b(?:domain\s+(?:is\s+)?(?:for\s+sale|available)|buy\s+this\s+domain|this\s+domain\s+has\s+expired|"
    r"sedoparking|hugedomains|godaddy\s+parking|parked\s+free|dan\.com|afternic)\b",
    re.IGNORECASE,
)
_SUSPICIOUS_RE = re.compile(
    r"\b(?:online\s+casino|slot\s+gacor|betting\s+bonus|phishing|verify\s+your\s+bank\s+otp)\b",
    re.IGNORECASE,
)
_INACTIVE_RE = re.compile(
    r"\b(?:coming\s+soon|site\s+under\s+construction|page\s+under\s+maintenance|default\s+web\s+page|apache2?\s+default\s+page)\b",
    re.IGNORECASE,
)
_CIN_RE = re.compile(r"\b([UL]\d{5}[A-Z]{2}\d{4}[A-Z]{3}\d{6})\b")
_LEI_RE = re.compile(r"\b([A-Z0-9]{20})\b")


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    filtered = {w for w in words if w not in _CORP_STOPWORDS and len(w) >= 2}
    return filtered or set(words)


def _extract_org_signals(html: str, final_url: str = "") -> dict:
    soup = BeautifulSoup(html[:524288], "lxml")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    meta_desc = ""
    desc_el = soup.select_one('meta[name="description"]') or soup.select_one('meta[property="og:description"]')
    if desc_el and desc_el.get("content"):
        meta_desc = str(desc_el.get("content")).strip()[:400]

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

    parent_names: list[str] = []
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
                if any(k in kind for k in ("organization", "corporation", "governmentorganization", "localbusiness")):
                    for k in ("name", "legalName"):
                        if isinstance(node.get(k), str) and node[k].strip():
                            names.append(node[k].strip())
                    po = node.get("parentOrganization")
                    if isinstance(po, dict) and isinstance(po.get("name"), str):
                        parent_names.append(po["name"].strip())
                    elif isinstance(po, str) and po.strip():
                        parent_names.append(po.strip())

    final_host = (urlsplit(final_url).hostname or "").lower().removeprefix("www.")
    trust_links: dict[str, str] = {}
    emails: set[str] = set()
    for a in soup.select("a[href]"):
        href = str(a.get("href") or "").strip()
        txt = a.get_text(" ", strip=True).lower()
        low_href = href.lower()
        if low_href.startswith("mailto:"):
            addr = low_href.removeprefix("mailto:").split("?", 1)[0].strip()
            if "@" in addr:
                emails.add(addr)
        elif any(k in low_href or k in txt for k in ("about", "company")):
            trust_links.setdefault("about", href)
        elif any(k in low_href or k in txt for k in ("privacy",)):
            trust_links.setdefault("privacy", href)
        elif any(k in low_href or k in txt for k in ("terms", "legal")):
            trust_links.setdefault("terms", href)
        elif "contact" in low_href or "contact" in txt:
            trust_links.setdefault("contact", href)

    body_text = soup.get_text(" ", strip=True)
    for m in re.findall(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})", body_text):
        emails.add(f"contact@{m.lower()}")
    matching_email_domain = any(
        e.split("@")[-1].lower().removeprefix("www.") == final_host
        for e in emails
        if final_host
    )

    cins = set(_CIN_RE.findall(body_text))
    leis = {x for x in _LEI_RE.findall(body_text) if any(c.isdigit() for c in x)}

    return {
        "title": title,
        "meta_description": meta_desc,
        "org_names": list(dict.fromkeys(names)),
        "parent_names": list(dict.fromkeys(parent_names)),
        "canonical": canonical,
        "trust_links": trust_links,
        "emails": sorted(emails)[:10],
        "matching_email_domain": matching_email_domain,
        "cins": sorted(cins)[:5],
        "leis": sorted(leis)[:5],
        "body_text": body_text,
    }


def upsert_website_candidate(
    db,
    *,
    company_id: int,
    candidate_url: str,
    discovery_method: str,
    evidence_source: str,
    confidence_score: float,
    verification_status: str,
    evidence_details: dict | None = None,
    rejection_reason: str | None = None,
    verified_ts=None,
) -> CompanyWebsiteCandidate:
    norm_domain = (urlsplit(candidate_url).hostname or "").lower()
    with db.no_autoflush:
        row = db.scalar(
            select(CompanyWebsiteCandidate).where(
                CompanyWebsiteCandidate.company_id == company_id,
                CompanyWebsiteCandidate.candidate_url == candidate_url,
            )
        )
    ts = verified_ts or now()
    details_json = json.dumps(evidence_details)[:4000] if evidence_details is not None else None
    if row is None:
        row = CompanyWebsiteCandidate(
            company_id=company_id,
            candidate_url=candidate_url,
            normalized_domain=norm_domain,
            discovery_method=discovery_method[:64],
            evidence_source=evidence_source[:500],
            evidence_details_json=details_json,
            confidence_score=confidence_score,
            discovered_at=ts,
            verification_status=verification_status,
            rejection_reason=rejection_reason[:500] if rejection_reason else None,
            last_verified_at=None if discovery_method == "seed_import" else ts,
        )
        db.add(row)
    else:
        row.normalized_domain = norm_domain
        if discovery_method == "seed_import":
            # An upload cannot replace an earlier check or demote a verified site.
            return row
        if row.discovery_method == "seed_import":
            original = json.loads(row.evidence_details_json or "{}")
            original["verification"] = evidence_details
            row.evidence_details_json = json.dumps(original)
        else:
            row.discovery_method = discovery_method[:64]
            row.evidence_source = evidence_source[:500]
            row.evidence_details_json = details_json or row.evidence_details_json
        row.confidence_score = confidence_score
        row.verification_status = verification_status
        row.rejection_reason = rejection_reason[:500] if rejection_reason else None
        row.last_verified_at = ts
    return row


async def find_candidate_via_wikidata(
    company_name: str,
    client: SafeHttpClient,
    *,
    country: str = "IN",
) -> tuple[str | None, str | None]:
    """Query Wikidata public API (when permitted) for official website (P856) with entity/country checks."""
    search_url = (
        "https://www.wikidata.org/w/api.php?action=wbsearchentities&format=json&language=en&limit=4&search="
        + quote(company_name)
    )
    if not (await client.check_robots(search_url, rpm=15)).allowed:
        return None, "Wikidata lookup skipped (robots.txt disallows /w/api.php)"
    resp = await client.fetch(search_url, rpm=15, same_host=True)
    data = json.loads(resp.text)
    target_tokens = _tokens(company_name)
    for item in data.get("search", []):
        label = item.get("label", "")
        qid = item.get("id")
        if not qid or not target_tokens:
            continue
        overlap = len(target_tokens & _tokens(label)) / max(1, len(target_tokens))
        if overlap < 0.65:
            continue
        entity_url = f"https://www.wikidata.org/wiki/Special:EntityData/{qid}.json"
        if not (await client.check_robots(entity_url, rpm=15)).allowed:
            return None, None
        e_resp = await client.fetch(entity_url, rpm=15, same_host=True)
        e_data = json.loads(e_resp.text)
        entity = e_data.get("entities", {}).get(qid, {})
        claims = entity.get("claims", {})
        # If India-first and Wikidata explicitly specifies a non-India country (P17 != Q668), avoid misattribution.
        p17_vals = [
            c.get("mainsnak", {}).get("datavalue", {}).get("value", {}).get("id")
            for c in claims.get("P17", [])
            if isinstance(c, dict)
        ]
        if country == "IN" and p17_vals and "Q668" not in p17_vals:
            continue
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
    discovery_method: str | None = None,
    evidence_source: str | None = None,
) -> dict:
    """Discover (from permitted evidence) and verify a company's official website via multi-signal checks."""
    evidence_items: list[str] = []
    target = candidate_url or company.website
    used_method = discovery_method or ("manual_or_existing" if target else "none")
    used_source = evidence_source or (f"existing:{company.discovery_source or 'record'}" if target else "none")

    # Also check GLEIF metadata for pre-recorded URL if present
    if not target and company.discovery_metadata:
        try:
            meta = json.loads(company.discovery_metadata)
            if isinstance(meta, dict) and isinstance(meta.get("official_website"), str):
                target = meta["official_website"]
                used_method = "gleif_or_dataset_metadata"
                used_source = f"metadata:{company.discovery_source or 'dataset'}"
        except Exception:
            pass

    if not target and use_wikidata:
        try:
            wd_url, wd_note = await find_candidate_via_wikidata(company.name, client, country=company.country)
            if wd_url:
                target = wd_url
                used_method = "wikidata_p856"
                used_source = wd_note or "Wikidata P856"
                evidence_items.append(f"Candidate from {wd_note}")
            elif wd_note:
                evidence_items.append(wd_note)
        except BudgetExceededError:
            raise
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

    target_host = (urlsplit(clean_target).hostname or "").lower()
    try:
        robots = await client.check_robots(clean_target, rpm=10)
        evidence_items.append(f"robots.txt={robots.status}")
        if not robots.allowed:
            company.website = clean_target
            company.official_domain = target_host
            company.website_status = "candidate"
            company.verification_confidence = 0.2
            company.verification_evidence = "; ".join(evidence_items + ["Root fetch disallowed by robots.txt"])
            company.last_verified_at = now()
            upsert_website_candidate(
                db,
                company_id=company.id,
                candidate_url=clean_target,
                discovery_method=used_method,
                evidence_source=used_source,
                confidence_score=0.2,
                verification_status="candidate",
                rejection_reason="Root fetch disallowed by robots.txt",
            )
            return {
                "company_id": company.id,
                "website_status": company.website_status,
                "official_domain": company.official_domain,
                "confidence": company.verification_confidence,
                "evidence": company.verification_evidence,
            }

        try:
            resp = await client.fetch(clean_target, rpm=10, allow_any_status=True, same_host=True)
        except SSRFBlockedError as ssrf_exc:
            # Permit apex <-> www subdomain only when still public/unblocked and matching base domain
            if "Cross-host redirect" in str(ssrf_exc):
                try:
                    trial = await client.fetch(clean_target, rpm=10, allow_any_status=True, same_host=False)
                except BudgetExceededError:
                    raise
                except Exception:
                    raise ssrf_exc
                fhost = (urlsplit(trial.final_url).hostname or "").lower()
                if fhost.removeprefix("www.") != target_host.removeprefix("www."):
                    company.website = clean_target
                    company.website_status = "under_review"
                    company.verification_confidence = 0.15
                    company.verification_evidence = "; ".join(
                        evidence_items + [f"Cross-host redirect to {fhost}; manual identity review required"]
                    )
                    company.last_verified_at = now()
                    upsert_website_candidate(
                        db,
                        company_id=company.id,
                        candidate_url=clean_target,
                        discovery_method=used_method,
                        evidence_source=used_source,
                        confidence_score=0.15,
                        verification_status="under_review",
                        rejection_reason=f"Cross-host redirect to {fhost}",
                    )
                    return {
                        "company_id": company.id,
                        "website_status": company.website_status,
                        "official_domain": None,
                        "confidence": 0.15,
                        "evidence": company.verification_evidence,
                    }
                resp = trial
            else:
                raise
    except BudgetExceededError:
        raise
    except (SSRFBlockedError, AccessRestrictedError) as exc:
        company.website_status = "unreachable" if isinstance(exc, AccessRestrictedError) else "invalid"
        company.verification_confidence = 0.0
        company.last_discovery_error = str(exc)[:500]
        company.verification_evidence = "; ".join(evidence_items + [str(exc)])
        company.last_verified_at = now()
        upsert_website_candidate(
            db,
            company_id=company.id,
            candidate_url=clean_target,
            discovery_method=used_method,
            evidence_source=used_source,
            confidence_score=0.0,
            verification_status=company.website_status,
            rejection_reason=str(exc),
        )
        return {
            "company_id": company.id,
            "website_status": company.website_status,
            "official_domain": company.official_domain,
            "confidence": company.verification_confidence,
            "evidence": company.verification_evidence,
        }
    except Exception as exc:
        company.website = company.website or clean_target
        company.official_domain = target_host
        company.website_status = "unreachable"
        company.verification_confidence = 0.0
        company.last_discovery_error = f"Fetch error: {exc}"[:500]
        company.verification_evidence = "; ".join(evidence_items + [f"Fetch error: {exc}"])
        company.last_verified_at = now()
        upsert_website_candidate(
            db,
            company_id=company.id,
            candidate_url=clean_target,
            discovery_method=used_method,
            evidence_source=used_source,
            confidence_score=0.0,
            verification_status="unreachable",
            rejection_reason=f"Fetch error: {exc}",
        )
        return {
            "company_id": company.id,
            "website_status": company.website_status,
            "official_domain": company.official_domain,
            "confidence": company.verification_confidence,
            "evidence": company.verification_evidence,
        }

    final_host = (urlsplit(resp.final_url).hostname or "").lower()
    if resp.status_code in (404, 410):
        company.website = clean_target
        company.website_status = "inactive"
        company.verification_confidence = 0.0
        company.last_discovery_error = f"HTTP {resp.status_code}"
        company.verification_evidence = "; ".join(evidence_items + [f"Inactive HTTP {resp.status_code} at {resp.final_url}"])
        company.last_verified_at = now()
        upsert_website_candidate(
            db,
            company_id=company.id,
            candidate_url=clean_target,
            discovery_method=used_method,
            evidence_source=used_source,
            confidence_score=0.0,
            verification_status="inactive",
            rejection_reason=f"HTTP {resp.status_code}",
        )
        return {
            "company_id": company.id,
            "website_status": "inactive",
            "official_domain": None,
            "confidence": 0.0,
            "evidence": company.verification_evidence,
        }

    if resp.status_code >= 400:
        company.website = clean_target
        company.website_status = "unreachable"
        company.verification_confidence = 0.0
        company.last_discovery_error = f"HTTP {resp.status_code}"
        company.verification_evidence = "; ".join(evidence_items + [f"HTTP {resp.status_code}"])
        company.last_verified_at = now()
        upsert_website_candidate(
            db,
            company_id=company.id,
            candidate_url=clean_target,
            discovery_method=used_method,
            evidence_source=used_source,
            confidence_score=0.0,
            verification_status="unreachable",
            rejection_reason=f"HTTP {resp.status_code}",
        )
        return {
            "company_id": company.id,
            "website_status": "unreachable",
            "official_domain": None,
            "confidence": 0.0,
            "evidence": company.verification_evidence,
        }

    sig = _extract_org_signals(resp.text, resp.final_url)
    body_low = sig["body_text"].casefold()
    title = sig["title"]
    org_names = sig["org_names"]
    canonical = sig["canonical"]

    # Check parked / suspicious / inactive pages cleanly
    if _SUSPICIOUS_RE.search(title + " " + sig["body_text"][:10000]):
        reason = "Suspicious keywords detected on destination"
        company.website = resp.final_url
        company.website_status = "suspicious"
        company.verification_confidence = 0.0
        company.last_discovery_error = reason
        company.verification_evidence = "; ".join(evidence_items + [reason])
        company.last_verified_at = now()
        upsert_website_candidate(
            db,
            company_id=company.id,
            candidate_url=resp.final_url,
            discovery_method=used_method,
            evidence_source=used_source,
            confidence_score=0.0,
            verification_status="suspicious",
            evidence_details={"signals": {"suspicious": True, "title": title}},
            rejection_reason=reason,
        )
        return {
            "company_id": company.id,
            "website_status": "suspicious",
            "official_domain": None,
            "confidence": 0.0,
            "evidence": company.verification_evidence,
        }

    if _PARKED_RE.search(title + " " + sig["body_text"][:10000]):
        reason = "Parked or for-sale domain detected"
        company.website = resp.final_url
        company.website_status = "suspicious"
        company.verification_confidence = 0.0
        company.last_discovery_error = reason
        company.verification_evidence = "; ".join(evidence_items + [reason])
        company.last_verified_at = now()
        upsert_website_candidate(
            db,
            company_id=company.id,
            candidate_url=resp.final_url,
            discovery_method=used_method,
            evidence_source=used_source,
            confidence_score=0.0,
            verification_status="suspicious",
            evidence_details={"signals": {"parked": True, "title": title}},
            rejection_reason=reason,
        )
        return {
            "company_id": company.id,
            "website_status": "suspicious",
            "official_domain": None,
            "confidence": 0.0,
            "evidence": company.verification_evidence,
        }

    if _INACTIVE_RE.search(title + " " + sig["body_text"][:4000]) and not org_names:
        reason = "Inactive or under-construction website placeholder"
        company.website = resp.final_url
        company.website_status = "inactive"
        company.verification_confidence = 0.0
        company.last_discovery_error = reason
        company.verification_evidence = "; ".join(evidence_items + [reason])
        company.last_verified_at = now()
        upsert_website_candidate(
            db,
            company_id=company.id,
            candidate_url=resp.final_url,
            discovery_method=used_method,
            evidence_source=used_source,
            confidence_score=0.0,
            verification_status="inactive",
            rejection_reason=reason,
        )
        return {
            "company_id": company.id,
            "website_status": "inactive",
            "official_domain": None,
            "confidence": 0.0,
            "evidence": company.verification_evidence,
        }

    company_tokens = _tokens(company.name)
    signal_texts = [title, *org_names]
    host_label = final_host.removeprefix("www.").split(".")[0]
    best_overlap = 0.0
    for txt_sig in signal_texts:
        sig_tokens = _tokens(txt_sig)
        if company_tokens and sig_tokens:
            score = len(company_tokens & sig_tokens) / len(company_tokens)
            best_overlap = max(best_overlap, score)

    domain_match = any(tok in host_label for tok in company_tokens if len(tok) >= 3)
    same_apex = final_host.removeprefix("www.") == target_host.removeprefix("www.")
    can_host = (urlsplit(canonical).hostname or "").lower() if canonical else ""
    canonical_match = bool(can_host and can_host.removeprefix("www.") == final_host.removeprefix("www."))
    canonical_conflict = bool(can_host and can_host.removeprefix("www.") != final_host.removeprefix("www."))

    legal_names = [n for n in (company.legal_name, company.name, company.display_name) if n]
    legal_match = any(n.casefold() in body_low for n in legal_names)
    named_org = any(_tokens(n) == company_tokens for n in org_names)
    org_conflict = bool(org_names and not named_org and all(len(company_tokens & _tokens(n)) / max(1, len(company_tokens)) < 0.5 for n in org_names))

    # Registration ID match (LEI / CIN)
    reg_match = False
    if company.registration_id and company.registration_id.lower() in body_low:
        reg_match = True
        evidence_items.append(f"Registration ID match ({company.registration_id})")

    # Locality corroboration
    location_match = bool(
        (company.city and company.city.casefold() in body_low)
        or (company.state and company.state.casefold() in body_low)
    )
    trust_count = len(sig["trust_links"])
    corroborations = sum(
        bool(x)
        for x in (
            canonical_match,
            sig["matching_email_domain"],
            location_match,
            reg_match,
            trust_count >= 2,
        )
    )

    # Check rebrand/parent relationship cues
    if sig["parent_names"] and not company.parent_company_name:
        company.parent_company_name = sig["parent_names"][0][:160]

    confidence = 0.25
    if best_overlap >= 0.5:
        confidence += 0.35 * min(1.0, best_overlap)
    elif best_overlap > 0:
        confidence += 0.15 * best_overlap
    if named_org:
        confidence += 0.15
    if domain_match:
        confidence += 0.15
    if legal_match or reg_match:
        confidence += 0.1
    confidence += min(0.1, 0.03 * corroborations)
    confidence = round(min(1.0, confidence), 2)

    conflict = (not same_apex) or canonical_conflict or (bool(org_names) and not named_org)
    if conflict:
        evidence_items.append("Identity or redirect conflict, manual review required")
    if legal_match:
        evidence_items.append("Company or brand name on site")
    if sig["matching_email_domain"]:
        evidence_items.append(f"Matching contact email domain (@{final_host.removeprefix('www.')})")
    if location_match:
        evidence_items.append(f"Locality matched ({company.city or company.state})")
    if trust_count:
        evidence_items.append(f"Corporate links={sorted(sig['trust_links'].keys())}")

    # Strict multi-signal verification invariant:
    # Neither similar name nor domain token alone verifies; require domain match + (exact legal/reg match OR exact org name + >=1/2 corroborations) + zero conflict.
    strong_identity = bool(
        reg_match
        or (legal_match and (named_org or canonical_match or domain_match))
        or (named_org and best_overlap == 1.0 and (corroborations >= 1 or legal_match))
    )
    verified = bool(resp.status_code == 200 and not conflict and domain_match and strong_identity)

    if verified:
        new_status = "verified"
        rej_reason = None
    elif org_conflict and not legal_match and best_overlap == 0.0 and not (company_tokens & _tokens(title)):
        # Distinct unrelated entity verified cleanly on this domain with zero brand overlap -> rejected
        new_status = "rejected"
        rej_reason = f"Domain belongs to unrelated organization ({org_names[0][:80]})"
    elif conflict:
        # Preserve 'candidate' on org/redirect conflicts for review queue compatibility
        new_status = "candidate"
        rej_reason = "Identity or redirect conflict"
    elif domain_match or best_overlap >= 0.5:
        new_status = "under_review" if (best_overlap >= 0.5 and corroborations == 0 and not org_conflict) else "candidate"
        rej_reason = "Needs corroborating legal/contact/registration evidence"
    else:
        new_status = "rejected"
        rej_reason = "Insufficient brand and legal identity overlap"

    company.website = resp.final_url
    company.official_domain = final_host if new_status == "verified" else None
    company.website_status = new_status
    company.verification_confidence = confidence
    if verified and company.company_status == "discovered":
        company.company_status = "verified"
    company.last_discovery_error = None if verified else rej_reason

    evidence_items.append(f"HTTP {resp.status_code} at {resp.final_url}")
    if title:
        evidence_items.append(f"title={title[:90]!r}")
    if org_names:
        evidence_items.append(f"org={org_names[0][:80]!r}")
    evidence_items.append(f"confidence={confidence}")
    company.verification_evidence = "; ".join(evidence_items)
    company.last_verified_at = now()

    upsert_website_candidate(
        db,
        company_id=company.id,
        candidate_url=resp.final_url,
        discovery_method=used_method,
        evidence_source=used_source,
        confidence_score=confidence,
        verification_status=new_status,
        evidence_details={
            "domain_match": domain_match,
            "legal_match": legal_match,
            "named_org": named_org,
            "reg_match": reg_match,
            "location_match": location_match,
            "matching_email_domain": sig["matching_email_domain"],
            "canonical_match": canonical_match,
            "trust_links": sorted(sig["trust_links"].keys()),
            "org_names": org_names[:3],
            "title": title[:120],
        },
        rejection_reason=rej_reason,
    )
    return {
        "company_id": company.id,
        "website_status": company.website_status,
        "official_domain": company.official_domain,
        "confidence": company.verification_confidence,
        "evidence": company.verification_evidence,
        "homepage_html": resp.text if new_status == "verified" else None,
    }


async def verify_company_website(
    db,
    company: Company,
    client: SafeHttpClient,
    *,
    candidate_url: str | None = None,
    use_wikidata: bool = False,
    discovery_method: str | None = None,
    evidence_source: str | None = None,
) -> dict:
    from .priority import score_single_company

    previous = company.website_status
    previous_url = company.website
    requested = candidate_url or company.website
    company.discovery_attempts = (company.discovery_attempts or 0) + 1
    result = await _assess_website(
        db,
        company,
        client,
        candidate_url=candidate_url,
        use_wikidata=use_wikidata,
        discovery_method=discovery_method,
        evidence_source=evidence_source,
    )
    destination = company.website
    with db.no_autoflush:
        dest_host = (urlsplit(destination).hostname or "").lower() if destination else None
        conflict = (
            destination
            and dest_host
            and db.scalar(
                select(Company.id).where(
                    Company.id != company.id,
                    Company.duplicate_of_company_id.is_(None),
                    (Company.website == destination) | (Company.official_domain == dest_host),
                )
            )
        )
    if conflict:
        company.website = previous_url
        company.website_status = "invalid"
        company.verification_evidence = f"Identity conflict with company #{conflict}"
        company.verification_confidence = 0.0
        company.last_discovery_error = company.verification_evidence
    if company.website_status != "verified":
        company.official_domain = None
        if company.company_status == "verified":
            company.company_status = "discovered"
        if company.website_status in ("unreachable", "invalid") and company.discovery_attempts >= 2:
            company.discovery_cooldown_until = now() + timedelta(hours=24)
    else:
        company.discovery_cooldown_until = None
        company.last_discovery_error = None

    with db.no_autoflush:
        score_single_company(db, company, commit=False)
    log(
        db,
        "company",
        company.id,
        "website",
        previous,
        company.website_status,
        requested=requested,
        final=destination,
        confidence=company.verification_confidence,
        evidence=company.verification_evidence,
    )
    db.commit()
    return {
        "company_id": company.id,
        "website_status": company.website_status,
        "official_domain": company.official_domain,
        "evidence": company.verification_evidence,
        "confidence": company.verification_confidence,
        "priority_score": company.priority_score,
        "priority_tier": company.priority_tier,
        "homepage_html": result.get("homepage_html"),
    }

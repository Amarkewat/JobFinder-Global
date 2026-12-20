"""Permitted source terms, robots, API/RSS, attribution, and policy evidence discovery."""
from __future__ import annotations

import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup
from sqlalchemy import select

from ..database import now
from ..models import CareerSite, Permission, ReviewEvent, Source
from ..net import SafeHttpClient
from ..review import log
from ..safety import classify_evidence_quality, is_robots_evidence_url, website

_POLICY_LINK_RE = re.compile(
    r"\b(?:terms(?:\s+of\s+(?:use|service))?|terms\s*&\s*conditions|legal(?:\s+notice)?|privacy(?:\s+policy)?|api[-_\s]+(?:docs|terms|policy|license)|license|copyright)\b",
    re.IGNORECASE,
)
_POLICY_HREF_RE = re.compile(
    r"/(?:terms|terms-of-use|terms-and-conditions|tos|legal|privacy|privacy-policy|api-terms|api-policy|developers/terms|license)(?:[/?#]|$)",
    re.IGNORECASE,
)
_NON_POLICY_PATH_RE = re.compile(
    r"/(?:blog|blogs|news|press|media|stocks?|mutual-funds?|platform|products?|solutions?|features?|careers?|jobs?)(?:/|$)",
    re.IGNORECASE,
)
_SCRAPE_PROHIBITION_RE = re.compile(
    r"\b(?:prohibit(?:ed|s)?[^.]{0,60}(?:scraping|crawler|automated|spider|robot)|"
    r"no\s+(?:scraping|crawling|data\s+mining|automated\s+collection|reproduction)|"
    r"(?:may\s+not|must\s+not|shall\s+not)\s+(?:scrape|crawl|republish|redistribute|reproduce)|"
    r"without\s+(?:our\s+)?prior\s+written\s+(?:consent|permission))\b",
    re.IGNORECASE,
)
_OPEN_LICENSE_RE = re.compile(
    r"\b(?:creative\s+commons\s+(?:cc0|attribution|cc[\s-]?by)|dedicated to the public domain|cc0\s*1\.0)\b",
    re.IGNORECASE,
)
_ATTRIBUTION_RE = re.compile(
    r"([^.]{0,120}\b(?:attribution|credit\s+(?:must|should)|all\s+rights\s+reserved|copyright\s*©?[^.\n]{0,80})[^.\n]{0,100})",
    re.IGNORECASE,
)


async def discover_source_permission_evidence(
    db,
    source: Source,
    client: SafeHttpClient,
    *,
    homepage_html: str | None = None,
    max_policy_pages: int = 2,
    linked_only: bool = False,
) -> dict:
    """Inspect robots.txt and public terms/legal pages to record factual permission evidence without auto-granting reuse."""
    base_url = website(source.url)
    host = source.host or (urlsplit(base_url).hostname or "")
    robots = await client.check_robots(base_url, rpm=10)

    scored_links: list[tuple[int, str]] = []
    seen: set[str] = set()

    def _policy_rank(u: str, txt: str) -> int:
        low = (urlsplit(u).path + " " + txt).lower()
        if any(k in low for k in ("terms", "tos", "conditions")):
            return 0
        if any(k in low for k in ("legal", "license")):
            return 1
        if "privacy" in low:
            return 2
        return 3

    def add_link(raw_href: str, txt: str = "") -> None:
        try:
            u = website(urljoin(base_url, raw_href))
        except ValueError:
            return
        parts = urlsplit(u)
        u_host = (parts.hostname or "").removeprefix("www.")
        if _NON_POLICY_PATH_RE.search(parts.path):
            return
        if u_host == host.removeprefix("www.") and u not in seen:
            seen.add(u)
            scored_links.append((_policy_rank(u, txt), u))

    if homepage_html:
        soup = BeautifulSoup(homepage_html[:262144], "lxml")
        for a in soup.select("a[href]"):
            href = str(a.get("href") or "").strip()
            txt = a.get_text(" ", strip=True)
            if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
                continue
            if _POLICY_HREF_RE.search(href) or _POLICY_LINK_RE.search(txt):
                add_link(href, txt)
    if not scored_links and not linked_only:
        for suffix in ("/terms", "/terms-of-use", "/terms-and-conditions", "/legal", "/privacy", "/privacy-policy"):
            add_link(suffix)

    scored_links.sort(key=lambda item: item[0])
    policy_links = [u for _, u in scored_links]

    fetched_url: str | None = None
    fetched_rank: int = 99
    summary_parts: list[str] = [f"robots.txt={robots.status} ({robots.notes})"]
    prohibitions: list[str] = []
    attribution_note: str | None = None
    explicit_open_license = False

    checked = 0
    for candidate_url in policy_links:
        if checked >= max_policy_pages:
            break
        try:
            r_pol = await client.check_robots(candidate_url, rpm=10)
            if not r_pol.allowed:
                continue
            checked += 1
            resp = await client.fetch(candidate_url, rpm=10, same_host=True, allow_any_status=True)
            if resp.status_code != 200 or "html" not in (resp.content_type or "html"):
                continue
            text = BeautifulSoup(resp.text[:262144], "lxml").get_text(" ", strip=True)
            if len(text) < 80:
                continue
            cur_rank = _policy_rank(resp.final_url, "")
            if fetched_url is None or cur_rank < fetched_rank:
                fetched_url = resp.final_url
                fetched_rank = cur_rank
            m_proh = _SCRAPE_PROHIBITION_RE.search(text)
            if m_proh:
                prohibitions.append(m_proh.group(0)[:180])
            m_attr = _ATTRIBUTION_RE.search(text)
            if m_attr and not attribution_note:
                attribution_note = " ".join(m_attr.group(1).split())[:300]
            if _OPEN_LICENSE_RE.search(text):
                explicit_open_license = True
            if fetched_url == resp.final_url and not m_proh and not attribution_note:
                summary_parts.append(f"Terms page fetched ({resp.final_url})")
        except Exception:
            continue

    if prohibitions:
        summary_parts.append("Restrictions detected: " + "; ".join(prohibitions[:2]))
    if explicit_open_license:
        summary_parts.append("Open license reference detected (requires human confirmation)")

    # Detect API / RSS hints strictly from validated career sites / source metadata
    has_rss = bool(
        db.scalar(select(CareerSite.id).where(CareerSite.source_id == source.id, CareerSite.page_type == "rss_feed"))
    )
    has_api = bool(
        db.scalar(
            select(CareerSite.id).where(
                CareerSite.source_id == source.id,
                CareerSite.page_type.in_(("api_endpoint", "ats_board")),
            )
        )
    )

    evidence_url = fetched_url or f"https://{host}/robots.txt"
    evidence_quality = (
        "terms_documented"
        if fetched_url and not is_robots_evidence_url(fetched_url)
        else classify_evidence_quality(evidence_url, source_kind=source.kind)
    )

    perm = db.scalar(select(Permission).where(Permission.source_id == source.id))
    # Never auto-grant republication or commercial rights from AI/policy parsing; fail-closed pending review!
    rpm_val = 10
    if robots.crawl_delay and robots.crawl_delay >= 1:
        rpm_val = max(1, min(60, int(60 // robots.crawl_delay)))

    terms_summary = "; ".join(summary_parts)[:2000]
    notes = (
        f"Discovered evidence via {evidence_url}; automated collection/republication remains disabled pending operator review."
    )
    if prohibitions:
        notes += " Explicit automated-access restriction wording present."

    if perm is None:
        perm = Permission(
            source_id=source.id,
            collection_allowed=False,
            storage_allowed=False,
            reuse_allowed=False,
            republication_allowed=False,
            commercial_reuse_allowed=False,
            api_available=has_api,
            rss_available=has_rss,
            robots_status=robots.status,
            terms_summary=terms_summary,
            attribution_requirements=attribution_note,
            discovered_policy_url=fetched_url,
            evidence_quality=evidence_quality,
            rate_limit_rpm=rpm_val,
            playwright_allowed=False,
            evidence_url=evidence_url,
            notes=notes[:2000],
        )
        db.add(perm)
        action = "discover_permission"
    else:
        before_q = perm.evidence_quality
        perm.robots_status = robots.status
        perm.api_available = perm.api_available or has_api
        perm.rss_available = perm.rss_available or has_rss
        if fetched_url:
            perm.discovered_policy_url = fetched_url
            if is_robots_evidence_url(perm.evidence_url):
                perm.evidence_url = fetched_url
        perm.terms_summary = terms_summary
        if attribution_note:
            perm.attribution_requirements = attribution_note
        # Never upgrade a revoked grant or robots_only into active collection automatically!
        if perm.revoked_at is None and not (perm.republication_allowed or perm.commercial_reuse_allowed):
            perm.evidence_quality = evidence_quality
        if prohibitions:
            perm.collection_allowed = False
            perm.storage_allowed = False
            perm.reuse_allowed = False
            perm.republication_allowed = False
            perm.commercial_reuse_allowed = False
        perm.rate_limit_rpm = min(perm.rate_limit_rpm, rpm_val)
        action = "refresh_permission_evidence" if before_q == perm.evidence_quality else "update_permission_evidence"

    db.flush()
    log(
        db,
        "source",
        source.id,
        action,
        robots.status,
        perm.evidence_quality,
        policy_url=fetched_url,
        prohibition_found=bool(prohibitions),
        checked_at=now().isoformat(),
    )
    return {
        "source_id": source.id,
        "permission_id": perm.id,
        "robots_status": robots.status,
        "evidence_quality": perm.evidence_quality,
        "discovered_policy_url": fetched_url,
        "attribution_requirements": perm.attribution_requirements,
        "prohibition_detected": bool(prohibitions),
        "terms_summary": terms_summary,
    }

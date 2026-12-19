"""Career Page Discovery: detect and verify recruitment pages, sitemaps, subdomains and ATS links."""
from __future__ import annotations

from dataclasses import dataclass
import re
from urllib.parse import urljoin, urlsplit
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup
from sqlalchemy import select

from ..database import now
from ..models import CareerSite, Company, Source
from ..net import AccessRestrictedError, SafeHttpClient, SSRFBlockedError
from ..safety import website

CAREER_PATHS = (
    "/careers",
    "/jobs",
    "/career",
    "/vacancies",
    "/recruitment",
    "/join-us",
    "/opportunities",
)

CAREER_KEYWORDS = (
    "career",
    "careers",
    "job",
    "jobs",
    "vacanc",
    "recruit",
    "join-us",
    "join us",
    "job opportunities",
    "openings",
    "hiring",
    "work-with-us",
)

ATS_HOST_PATTERNS: tuple[tuple[str, str], ...] = (
    ("greenhouse", r"(?:boards|job-boards)\.greenhouse\.io"),
    ("lever", r"jobs\.lever\.co"),
    ("ashby", r"jobs\.ashbyhq\.com"),
    ("smartrecruiters", r"jobs\.smartrecruiters\.com"),
    ("workday", r"[a-z0-9-]+\.wd\d+\.myworkdayjobs\.com"),
    ("workable", r"apply\.workable\.com"),
    ("bamboohr", r"[a-z0-9-]+\.bamboohr\.com"),
)


@dataclass
class DiscoveredCareerPage:
    url: str
    host: str
    page_type: str  # career_page | ats_board | rss_feed | sitemap | api_endpoint
    ats_provider: str | None
    discovery_method: str
    http_status: int
    has_job_posting_schema: bool
    title: str
    application_links: list[str]


def detect_ats_provider(url: str, html: str = "") -> str | None:
    low_url = url.lower()
    host = urlsplit(low_url).hostname or ""
    for provider, pattern in ATS_HOST_PATTERNS:
        if re.fullmatch(pattern, host):
            return provider
    low_html = html[:65536].lower()
    if "boards.greenhouse.io" in low_html or "job-boards.greenhouse.io" in low_html:
        return "greenhouse"
    if "jobs.lever.co" in low_html or "api.lever.co" in low_html:
        return "lever"
    if "jobs.ashbyhq.com" in low_html:
        return "ashby"
    if "jobs.smartrecruiters.com" in low_html:
        return "smartrecruiters"
    if "myworkdayjobs.com" in low_html:
        return "workday"
    return None


def _base_registrable_suffix(host: str) -> str:
    parts = host.lower().split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else host.lower()


def _is_career_candidate(url: str, anchor_text: str, origin_host: str) -> tuple[bool, str | None]:
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    path = parts.path.lower()
    text = anchor_text.lower()

    ats = detect_ats_provider(url)
    if ats:
        return True, ats

    same_org = host == origin_host or host.endswith("." + origin_host.removeprefix("www."))
    if not same_org:
        return False, None

    if host != origin_host and any(sub in host.split(".")[0] for sub in ("career", "careers", "job", "jobs", "talent", "recruit")):
        return True, None

    if any(p == path.rstrip("/") or path.startswith(p + "/") for p in CAREER_PATHS):
        return True, None

    if any(kw in path or kw in text for kw in CAREER_KEYWORDS):
        return True, None

    return False, None


async def _parse_sitemap_urls(sitemap_url: str, origin_host: str, client: SafeHttpClient) -> list[str]:
    found: list[str] = []
    try:
        robots = await client.check_robots(sitemap_url, rpm=15)
        if not robots.allowed:
            return []
        resp = await client.fetch(sitemap_url, rpm=15, max_bytes=2 * 1024 * 1024)
        root = ET.fromstring(resp.body)
    except Exception:
        return []

    for elem in root.iter():
        if elem.tag.lower().endswith("loc") and elem.text:
            loc = elem.text.strip()
            try:
                clean = website(loc)
            except ValueError:
                continue
            is_match, _ = _is_career_candidate(clean, "", origin_host)
            if is_match and clean not in found:
                found.append(clean)
                if len(found) >= 15:
                    break
    return found


async def verify_career_url(
    url: str,
    discovery_method: str,
    client: SafeHttpClient,
    *,
    expected_page_type: str | None = None,
) -> DiscoveredCareerPage | None:
    """Verify a candidate career/ATS/RSS URL before returning or saving it."""
    try:
        clean_url = website(url)
        robots = await client.check_robots(clean_url, rpm=12)
        if not robots.allowed:
            return None
        resp = await client.fetch(clean_url, rpm=12)
    except (SSRFBlockedError, AccessRestrictedError):
        return None
    except Exception:
        return None

    if resp.status_code >= 400:
        return None

    final_url = resp.final_url
    host = urlsplit(final_url).hostname or ""
    if host != urlsplit(clean_url).hostname:
        return None
    ats = detect_ats_provider(final_url, resp.text)
    ct = resp.content_type
    if expected_page_type == "rss_feed" or "rss" in ct or "atom" in ct or "<rss" in resp.text[:512].lower() or "<feed" in resp.text[:512].lower():
        page_type = "rss_feed"
    elif "json" in ct:
        page_type = "api_endpoint"
    elif ats:
        page_type = "ats_board"
    elif expected_page_type == "sitemap":
        page_type = "sitemap"
    else:
        page_type = "career_page"

    has_schema = '"jobposting"' in resp.text.lower() or "jobposting" in resp.text.lower()
    soup = BeautifulSoup(resp.text[:262144], "lxml") if "html" in ct or not ct else None
    title = soup.title.get_text(" ", strip=True)[:160] if soup and soup.title else final_url
    if page_type == "career_page" and not has_schema:
        if not soup or not re.search(r"career|open positions|job openings|current openings|vacancies|join (our|us)|open roles|we.re hiring|apply now", soup.get_text(" ", strip=True), re.I):
            return None
        headings = " ".join(el.get_text(" ", strip=True) for el in soup.select("h1, main h2")[:6])
        if not urlsplit(final_url).path.strip("/") or not re.search(
                r"\b(careers?|jobs?|hiring|join us|join our|vacancies|open roles|open positions|work with us)\b",
                title + " " + headings, re.I):
            return None
    applications = []
    if soup:
        for anchor in soup.select("a[href]"):
            if not re.search(r"\bapply\b", anchor.get_text(" ", strip=True), re.I):
                continue
            try:
                target = website(urljoin(final_url, str(anchor["href"])))
            except ValueError:
                continue
            if urlsplit(target).hostname == host or detect_ats_provider(target):
                applications.append(target)
            if len(applications) == 25:
                break
    return DiscoveredCareerPage(
        application_links=list(dict.fromkeys(applications)),
        url=final_url,
        host=host,
        page_type=page_type,
        ats_provider=ats,
        discovery_method=discovery_method,
        http_status=resp.status_code,
        has_job_posting_schema=has_schema,
        title=title,
    )


async def discover_career_pages(
    db,
    base_url: str,
    client: SafeHttpClient,
    *,
    company: Company | None = None,
    save: bool = False,
    max_candidates: int = 12,
    linked_only: bool = False,
) -> list[dict]:
    """Discover recruitment pages, career subdomains, sitemaps, RSS feeds and ATS boards."""
    clean_base = website(base_url)
    origin_host = urlsplit(clean_base).hostname or ""
    candidates: list[tuple[str, str, str | None]] = []  # (url, method, expected_page_type)
    seen_urls: set[str] = set()

    def add_candidate(raw_url: str, method: str, ptype: str | None = None) -> None:
        try:
            u = website(raw_url)
        except ValueError:
            return
        if u not in seen_urls:
            seen_urls.add(u)
            candidates.append((u, method, ptype))

    # 1. Check robots.txt + sitemaps
    sitemaps: list[str] = []
    robots = await client.check_robots(clean_base, rpm=12)
    sitemaps.extend(robots.sitemaps)
    if not robots.allowed:
        return []
    if not sitemaps:
        sitemaps.append(f"https://{origin_host}/sitemap.xml")

    # 2. Parse homepage navigation, footer, RSS links & external ATS links
    if robots.allowed:
        try:
            home_resp = await client.fetch(clean_base, rpm=12)
            soup = BeautifulSoup(home_resp.text, "lxml")
            for link_el in soup.select('link[rel="alternate"]'):
                ltype = str(link_el.get("type", "")).lower()
                href = link_el.get("href")
                if href and ("rss" in ltype or "atom" in ltype):
                    add_candidate(urljoin(home_resp.final_url, str(href)), "html_rss_link", "rss_feed")
            for anchor in soup.select("a[href]"):
                href = str(anchor.get("href", "")).strip()
                if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
                    continue
                abs_url = urljoin(home_resp.final_url, href)
                try:
                    clean_abs = website(abs_url)
                except ValueError:
                    continue
                is_match, ats = _is_career_candidate(clean_abs, anchor.get_text(" ", strip=True), origin_host)
                if "json" in str(anchor.get("type", "")).lower() and is_match:
                    add_candidate(clean_abs, "html_api_link", "api_endpoint")
                if is_match:
                    method = f"html_ats_link:{ats}" if ats else "html_navigation"
                    add_candidate(clean_abs, method, "ats_board" if ats else "career_page")
            # Also detect ATS iframes/scripts embedded directly on the page
            for tag in soup.select("iframe[src], script[src]"):
                src = str(tag.get("src", "")).strip()
                if src:
                    abs_src = urljoin(home_resp.final_url, src)
                    ats = detect_ats_provider(abs_src)
                    if ats:
                        add_candidate(abs_src, f"html_embed:{ats}", "ats_board")
        except (SSRFBlockedError, AccessRestrictedError):
            pass
        except Exception:
            pass

    # 3. Check sitemaps for career URLs
    for sm_url in ([] if linked_only else sitemaps[:2]):
        if urlsplit(sm_url).hostname != origin_host:
            continue
        for sm_hit in await _parse_sitemap_urls(sm_url, origin_host, client):
            add_candidate(sm_hit, "sitemap")

    # 4. Probe standard career paths on the base host
    for path in (() if linked_only else CAREER_PATHS):
        add_candidate(f"https://{origin_host}{path}", "standard_path", "career_page")

    verified: list[DiscoveredCareerPage] = []
    verified_urls: set[str] = set()
    for cand_url, method, ptype in candidates[:max_candidates]:
        if linked_only and urlsplit(cand_url).hostname != origin_host:
            continue
        res = await verify_career_url(cand_url, method, client, expected_page_type=ptype)
        if res and res.url not in verified_urls:
            verified_urls.add(res.url)
            verified.append(res)

    if save and company is not None and verified:
        for item in verified:
            existing_site = db.scalar(select(CareerSite).where(CareerSite.url == item.url))
            if existing_site:
                if existing_site.company_id != company.id or existing_site.discovery_method == "rejected":
                    continue
                existing_site.http_status = item.http_status
                existing_site.last_verified_at = now()
                existing_site.ats_provider = existing_site.ats_provider or item.ats_provider
                existing_site.page_type = item.page_type
                continue
            source = db.scalar(select(Source).where(Source.host == item.host))
            if source is None:
                source_kind = "ats" if item.ats_provider else ("rss" if item.page_type == "rss_feed" else "official")
                base_name = f"{company.name} ({item.host})"[:155]
                # Ensure unique source name
                candidate_name = base_name
                suffix = 2
                while db.scalar(select(Source.id).where(Source.name == candidate_name)):
                    candidate_name = f"{base_name[:148]} #{suffix}"
                    suffix += 1
                source = Source(
                    name=candidate_name,
                    kind=source_kind,
                    url=f"https://{item.host}/",
                    host=item.host,
                    enabled=False,
                    category_group="ats" if item.ats_provider else "employer",
                    country=company.country,
                    status="validated",
                    permitted_method="ats_api" if item.ats_provider else ("rss" if item.page_type == "rss_feed" else "api" if item.page_type == "api_endpoint" else "manual_only"),
                    availability_status="reachable",
                    last_validated_at=now(),
                    validation_notes=f"Discovered via {item.discovery_method} for {company.name}",
                )
                db.add(source)
                db.flush()
            db.add(
                CareerSite(
                    company_id=company.id,
                    source_id=source.id,
                    url=item.url,
                    host=item.host,
                    enabled=False,
                    page_type=item.page_type,
                    ats_provider=item.ats_provider,
                    discovery_method=item.discovery_method,
                    http_status=item.http_status,
                    last_verified_at=now(),
                    notes=item.title,
                )
            )
        db.commit()

    return [
        {
            "url": item.url,
            "host": item.host,
            "page_type": item.page_type,
            "ats_provider": item.ats_provider,
            "discovery_method": item.discovery_method,
            "http_status": item.http_status,
            "has_job_posting_schema": item.has_job_posting_schema,
            "title": item.title,
            "application_candidates": item.application_links,
        }
        for item in verified
    ]

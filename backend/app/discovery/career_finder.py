"""Career Page Discovery & ATS Platform Identification Engine (18+ platforms)."""
from __future__ import annotations

from dataclasses import dataclass
import json
import re
from urllib.parse import urljoin, urlsplit
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup
from sqlalchemy import select

from ..database import now
from ..models import CareerSite, Company, Source
from ..net import AccessRestrictedError, SafeHttpClient, SSRFBlockedError
from ..review import log
from ..safety import website

CAREER_PATHS: tuple[str, ...] = (
    "/careers",
    "/jobs",
    "/career",
    "/vacancies",
    "/recruitment",
    "/join-us",
    "/opportunities",
    "/work-with-us",
    "/open-positions",
    "/current-openings",
    "/internships",
    "/graduate-program",
    "/apprenticeships",
)

CAREER_KEYWORDS: tuple[str, ...] = (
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
    "current openings",
    "open positions",
    "hiring",
    "work-with-us",
    "work with us",
    "graduate program",
    "internship",
    "apprenticeship",
)

_NON_CAREER_PATH_RE = re.compile(
    r"/(?:mutual-funds?|funds?|stocks?|equit(?:y|ies)|share-price|nav-history|etfs?|bonds?|loans?|"
    r"insurance|wealth|markets?|ipo|investor-relations|investors|shareholders|blog|blogs|news|press|media|"
    r"pricing|products?|solutions?|services?|platform|calculators?|tools?|guides?|articles?|reports?|"
    r"case-studies|testimonials|faq|privacy|terms|legal|contact|contact-us|login|signin|sign-in|register|"
    r"cart|checkout|remote-work-statistics)(?:/|$)|(?:share-price|stock-price|-fund(?:-|$))",
    re.IGNORECASE,
)

_CAREER_PATH_SEGMENT_RE = re.compile(
    r"(?:^|/)(?:careers?|jobs?|vacanc(?:y|ies)|recruit(?:ment|ing)?|join[-_]?us|work[-_]?with[-_]?us|"
    r"open[-_]?(?:positions?|roles?)|current[-_]?openings?|internships?|graduate[-_]?programs?|"
    r"apprenticeships?|talent|hiring|opportunities)(?:/|$)",
    re.IGNORECASE,
)

ATS_HOST_PATTERNS: tuple[tuple[str, str], ...] = (
    ("greenhouse", r"(?:boards|job-boards(?:\.eu)?|boards-api)\.greenhouse\.io"),
    ("keka", r"[a-z0-9-]+\.keka\.com"),
    ("darwinbox", r"[a-z0-9-]+\.darwinbox\.(?:in|com)"),
    ("lever", r"(?:jobs|api)\.lever\.co"),
    ("ashby", r"(?:jobs|api)\.ashbyhq\.com"),
    ("smartrecruiters", r"(?:jobs|api)\.smartrecruiters\.com"),
    ("workday", r"[a-z0-9-]+\.wd\d+\.myworkdayjobs\.com"),
    ("recruitee", r"[a-z0-9-]+\.recruitee\.com"),
    ("teamtailor", r"(?:jobs|career|[a-z0-9-]+)\.teamtailor\.com"),
    ("bamboohr", r"[a-z0-9-]+\.bamboohr\.com"),
    ("workable", r"apply\.workable\.com"),
    ("jazzhr", r"(?:[a-z0-9-]+\.applytojob\.com|app\.jazz\.co)"),
    ("zoho_recruit", r"[a-z0-9-]+\.(?:zohorecruit\.com|zohorecruit\.in)"),
    ("icims", r"[a-z0-9-]+\.icims\.com"),
    ("oracle_recruiting", r"[a-z0-9.-]+\.fa\.[a-z0-9-]+\.oraclecloud\.com"),
    ("sap_successfactors", r"[a-z0-9.-]+\.(?:successfactors\.com|successfactors\.eu)"),
    ("phenom", r"[a-z0-9.-]+\.phenompeople\.com"),
)

_HTML_ATS_MARKERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("greenhouse", ("boards.greenhouse.io", "job-boards.greenhouse.io", "boards-api.greenhouse.io")),
    ("lever", ("jobs.lever.co", "api.lever.co")),
    ("ashby", ("jobs.ashbyhq.com", "api.ashbyhq.com")),
    ("smartrecruiters", ("jobs.smartrecruiters.com", "api.smartrecruiters.com")),
    ("workday", ("myworkdayjobs.com",)),
    ("recruitee", ("recruitee.com",)),
    ("teamtailor", ("teamtailor.com",)),
    ("bamboohr", ("bamboohr.com",)),
    ("workable", ("apply.workable.com", "workable.com/embed")),
    ("jazzhr", ("applytojob.com", "app.jazz.co")),
    ("zoho_recruit", ("zohorecruit.com", "zohorecruit.in")),
    ("icims", ("icims.com",)),
    ("oracle_recruiting", ("candidateexperience", "oraclecloud.com/hcmui")),
    ("sap_successfactors", ("successfactors.com", "successfactors.eu")),
    ("phenom", ("phenompeople.com",)),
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
    confidence: float = 0.0
    verification_status: str = "candidate"
    employer_relationship: str = "same_domain"
    evidence: str = ""
    board_identifier: str | None = None


def detect_ats_provider(url: str, html: str = "") -> str | None:
    low_url = url.lower()
    host = urlsplit(low_url).hostname or ""
    for provider, pattern in ATS_HOST_PATTERNS:
        if re.fullmatch(pattern, host):
            if provider in ("keka", "darwinbox") and "careers" not in urlsplit(low_url).path.split("/"):
                continue
            if provider == "oracle_recruiting" and "candidateexperience" not in low_url:
                continue
            return provider
    low_html = html[:65536].lower()
    for provider, markers in _HTML_ATS_MARKERS:
        if any(m in low_html for m in markers):
            return provider
    return None


def extract_board_identifier(provider: str | None, url: str) -> str | None:
    """Extract real explicit ATS board token/slug from a validated ATS URL without inventing."""
    if not provider:
        return None
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    segs = [s for s in parts.path.strip("/").split("/") if s]
    if provider == "greenhouse" and segs:
        return segs[2] if host == "boards-api.greenhouse.io" and len(segs) >= 3 else segs[0]
    if provider == "workable" and segs:
        return segs[4] if len(segs) >= 5 and segs[0] == "api" and segs[3] == "accounts" else segs[0]
    if provider in ("lever", "ashby", "smartrecruiters") and segs:
        if host.startswith("api.") and len(segs) >= 3:
            return segs[2]
        return segs[0]
    if provider == "oracle_recruiting":
        tenant = host.split(".")[0]
        site_id = segs[segs.index("sites") + 1] if "sites" in segs and segs.index("sites") + 1 < len(segs) else None
        return f"{tenant}:{site_id}" if site_id else tenant
    if provider in ("keka", "darwinbox", "recruitee", "teamtailor", "bamboohr", "jazzhr", "zoho_recruit", "icims", "workday"):
        sub = host.split(".")[0]
        if sub and sub not in ("www", "jobs", "career", "apply", "app"):
            return sub
    return None


def identify_ats_platforms(url: str, html: str = "") -> list[dict]:
    """Identify all ATS providers and structured endpoints referenced in a career URL or HTML document."""
    found: list[dict] = []
    seen: set[tuple[str, str]] = set()
    primary = detect_ats_provider(url, "")
    if primary:
        seen.add((primary, url))
        found.append({"provider": primary, "url": url, "board_identifier": extract_board_identifier(primary, url)})

    if html:
        soup = BeautifulSoup(html[:262144], "lxml")
        for tag in soup.select("a[href], iframe[src], script[src]"):
            raw = str(tag.get("href") or tag.get("src") or "").strip()
            if not raw or raw.startswith(("#", "mailto:", "tel:", "javascript:")):
                continue
            abs_u = urljoin(url, raw)
            prov = detect_ats_provider(abs_u, "")
            if prov and (prov, abs_u) not in seen:
                seen.add((prov, abs_u))
                found.append({"provider": prov, "url": abs_u, "board_identifier": extract_board_identifier(prov, abs_u)})
        for prov, markers in _HTML_ATS_MARKERS:
            if any(m in html[:65536].lower() for m in markers) and not any(x["provider"] == prov for x in found):
                found.append({"provider": prov, "url": url, "board_identifier": None})
    return found


def _base_registrable_suffix(host: str) -> str:
    parts = host.lower().split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else host.lower()


def _is_career_candidate(url: str, anchor_text: str, origin_host: str) -> tuple[bool, str | None]:
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    path = parts.path.lower()
    text = anchor_text.lower()

    if _NON_CAREER_PATH_RE.search(path):
        return False, None

    ats = detect_ats_provider(url)
    if ats:
        return True, ats

    origin_clean = origin_host.removeprefix("www.")
    same_org = host == origin_host or host == origin_clean or host.endswith("." + origin_clean)
    if not same_org:
        return False, None

    if host != origin_host and any(sub in host.split(".")[0] for sub in ("career", "careers", "job", "jobs", "talent", "recruit", "hiring")):
        return True, None

    if any(p == path.rstrip("/") or path.startswith(p + "/") for p in CAREER_PATHS):
        return True, None

    if _CAREER_PATH_SEGMENT_RE.search(path):
        return True, None

    if text and any(kw in text for kw in CAREER_KEYWORDS) and not path.startswith(("/stocks/", "/mutual-funds/", "/blog", "/news")):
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


def _classify_employer_relationship(final_host: str, origin_host: str, ats: str | None) -> str:
    if ats:
        return "verified_ats_board"
    if not origin_host:
        return "same_domain"
    norm_f = final_host.lower().removeprefix("www.")
    norm_o = origin_host.lower().removeprefix("www.")
    if norm_f == norm_o:
        return "same_domain"
    if norm_f.endswith("." + norm_o):
        return "official_subdomain"
    return "unconfirmed_third_party"


async def verify_career_url(
    url: str,
    discovery_method: str,
    client: SafeHttpClient,
    *,
    expected_page_type: str | None = None,
    origin_host: str | None = None,
    company_name: str | None = None,
) -> DiscoveredCareerPage | None:
    """Verify a candidate career/ATS/RSS URL before returning or saving it."""
    if _NON_CAREER_PATH_RE.search(urlsplit(url).path):
        return None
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
    if _NON_CAREER_PATH_RE.search(urlsplit(final_url).path):
        return None

    board_provider = detect_ats_provider(final_url)
    ats = board_provider or detect_ats_provider(final_url, resp.text)
    ct = resp.content_type
    if expected_page_type == "rss_feed" or "rss" in ct or "atom" in ct or "<rss" in resp.text[:512].lower() or "<feed" in resp.text[:512].lower():
        page_type = "rss_feed"
    elif "json" in ct:
        page_type = "api_endpoint"
    elif board_provider:
        page_type = "ats_board"
    elif expected_page_type == "sitemap":
        page_type = "sitemap"
    else:
        page_type = "career_page"

    has_schema = '"jobposting"' in resp.text.lower() or "jobposting" in resp.text.lower()
    soup = BeautifulSoup(resp.text[:262144], "lxml") if "html" in ct or not ct else None
    title = soup.title.get_text(" ", strip=True)[:160] if soup and soup.title else final_url
    if page_type == "career_page" and not has_schema:
        if not soup or not re.search(
            r"career|open positions|job openings|current openings|vacancies|join (our|us)|open roles|we.re hiring|apply now|work with us|internship|apprenticeship|graduate program",
            soup.get_text(" ", strip=True),
            re.I,
        ):
            return None
        headings = " ".join(el.get_text(" ", strip=True) for el in soup.select("h1, main h2")[:6])
        final_path = urlsplit(final_url).path
        career_sub = any(
            sub in host.split(".")[0] for sub in ("career", "careers", "job", "jobs", "talent", "recruit", "hiring")
        )
        if (
            not (career_sub or _CAREER_PATH_SEGMENT_RE.search(final_path))
            or not re.search(
                r"\b(careers?|jobs?|hiring|join us|join our|vacancies|open roles|open positions|current openings|work with us|recruitment|internships?|apprenticeships?|opportunities)\b",
                title + " " + headings,
                re.I,
            )
        ):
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

    rel = _classify_employer_relationship(host, origin_host or host, board_provider)
    if rel == "unconfirmed_third_party":
        return None

    conf = 0.65
    if has_schema or ats:
        conf += 0.25
    if rel in ("same_domain", "official_subdomain"):
        conf += 0.1
    conf = round(min(1.0, conf), 2)
    board_id = extract_board_identifier(board_provider, final_url)
    if rel == "verified_ats_board":
        # A vendor hostname or a partial name match does not prove tenant ownership.
        linked = discovery_method.startswith(("html_ats_link:", "html_embed:"))
        heading = " ".join(el.get_text(" ", strip=True) for el in soup.select("title, h1")) if soup else ""
        if not (linked and board_id and company_name and company_name.casefold() in heading.casefold()):
            rel = "unconfirmed_third_party"
    v_status = "verified" if rel in ("same_domain", "official_subdomain", "verified_ats_board") else "candidate"
    ev = f"HTTP {resp.status_code}; method={discovery_method}; rel={rel}"
    if ats:
        ev += f"; ats={ats}" + (f" ({board_id})" if board_id else "")
    if has_schema:
        ev += "; JSON-LD JobPosting detected"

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
        confidence=conf,
        verification_status=v_status,
        employer_relationship=rel,
        evidence=ev,
        board_identifier=board_id,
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
    """Discover recruitment pages, career subdomains, sitemaps, RSS feeds and ATS boards cleanly."""
    if save and company is not None and company.website_status != "verified":
        raise PermissionError("Company identity and official website must be verified before saving career pages")

    clean_base = website(base_url)
    origin_host = urlsplit(clean_base).hostname or ""
    candidates: list[tuple[str, str, str | None]] = []  # (url, method, expected_page_type)
    seen_urls: set[str] = set()

    def add_candidate(raw_url: str, method: str, ptype: str | None = None) -> None:
        try:
            u = website(raw_url)
        except ValueError:
            return
        if _NON_CAREER_PATH_RE.search(urlsplit(u).path):
            return
        if linked_only:
            # Inspect employer-linked navigation only. No feeds, vendor boards or API probes.
            host = urlsplit(u).hostname or ""
            if ptype != "career_page" or _classify_employer_relationship(host, origin_host, None) == "unconfirmed_third_party":
                return
        if u not in seen_urls:
            seen_urls.add(u)
            candidates.append((u, method, ptype))

    robots = await client.check_robots(clean_base, rpm=12)
    sitemaps: list[str] = list(robots.sitemaps)
    if not robots.allowed:
        return []
    if not sitemaps:
        sitemaps.append(f"https://{origin_host}/sitemap.xml")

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

    for sm_url in ([] if linked_only else sitemaps[:2]):
        if urlsplit(sm_url).hostname != origin_host:
            continue
        for sm_hit in await _parse_sitemap_urls(sm_url, origin_host, client):
            add_candidate(sm_hit, "sitemap")

    for path in (() if linked_only else CAREER_PATHS):
        add_candidate(f"https://{origin_host}{path}", "standard_path", "career_page")

    verified: list[DiscoveredCareerPage] = []
    verified_urls: set[str] = set()
    for cand_url, method, ptype in candidates[:max_candidates]:
        res = await verify_career_url(
            cand_url,
            method,
            client,
            expected_page_type=ptype,
            origin_host=origin_host,
            company_name=company.name if company else None,
        )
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
                existing_site.confidence = item.confidence
                existing_site.verification_status = item.verification_status
                existing_site.employer_relationship = item.employer_relationship
                existing_site.evidence = item.evidence
                existing_site.board_identifier = existing_site.board_identifier or item.board_identifier
                continue
            source = db.scalar(select(Source).where(Source.host == item.host))
            if source is None:
                source_kind = "ats" if item.ats_provider else ("rss" if item.page_type == "rss_feed" else "official")
                base_name = f"{company.name} ({item.host})"[:155]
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
                    permitted_method=(
                        "ats_api"
                        if item.ats_provider in {"greenhouse", "lever", "ashby", "smartrecruiters", "workday"}
                        else ("rss" if item.page_type == "rss_feed" else "api" if item.page_type == "api_endpoint" else "manual_only")
                    ),
                    availability_status="reachable",
                    last_validated_at=now(),
                    validation_notes=f"Discovered via {item.discovery_method} for {company.name}; disabled until permission review",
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
                    confidence=item.confidence,
                    verification_status=item.verification_status,
                    employer_relationship=item.employer_relationship,
                    evidence=item.evidence,
                    board_identifier=item.board_identifier,
                )
            )
            log(
                db,
                "company",
                company.id,
                "career_discovered",
                None,
                item.url,
                page_type=item.page_type,
                ats_provider=item.ats_provider,
                verification_status=item.verification_status,
            )
        db.commit()

    return [
        {
            "url": item.url,
            "host": item.host,
            "page_type": item.page_type,
            "ats_provider": item.ats_provider,
            "board_identifier": item.board_identifier,
            "discovery_method": item.discovery_method,
            "http_status": item.http_status,
            "confidence": item.confidence,
            "verification_status": item.verification_status,
            "employer_relationship": item.employer_relationship,
            "evidence": item.evidence,
            "has_job_posting_schema": item.has_job_posting_schema,
            "title": item.title,
            "application_candidates": item.application_links,
        }
        for item in verified
    ]

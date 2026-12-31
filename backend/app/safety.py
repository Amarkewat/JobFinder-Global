"""URL, domain, DNS/SSRF validation, block-list checks and permission predicates."""
import ipaddress
import re
import socket
from urllib.parse import urlsplit, urlunsplit

from sqlalchemy import func, literal, or_, select

from .database import now
from .models import AppSettings, Block, CareerSite, Company, GovernmentNotice, Job, Permission, Source

_NAT64_WELL_KNOWN = ipaddress.ip_network("64:ff9b::/96")
_NAT64_LOCAL = ipaddress.ip_network("64:ff9b:1::/48")
_IPV4_COMPAT = ipaddress.ip_network("::/96")


def domain(value: str) -> str:
    host = value.lower().rstrip(".")
    parts = host.split(".")
    if (
        len(host) > 253
        or len(parts) < 2
        or not re.fullmatch("[a-z]{2,63}", parts[-1])
        or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", p) for p in parts)
        or parts[-1] in {"internal", "local", "localhost", "home", "lan", "arpa", "onion", "invalid"}
    ):
        raise ValueError("Enter a public domain name, without a port or IP address")
    return host


def website(value: str) -> str:
    if re.search(r"[\s\\\x00-\x1f\x7f]", value):
        raise ValueError("URL contains invalid characters")
    url = urlsplit(value)
    host = domain(url.hostname or "")
    if url.scheme != "https" or url.netloc.lower() not in (host, host + ":443") or url.fragment:
        raise ValueError("Use HTTPS without credentials, custom ports or fragments")
    return urlunsplit(("https", host, url.path or "/", url.query, ""))


def is_public_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address | str) -> bool:
    addr = ipaddress.ip_address(ip) if isinstance(ip, str) else ip
    if not addr.is_global or addr.is_multicast or addr.is_reserved:
        return False
    if addr.version == 6 and (
        addr.ipv4_mapped
        or addr.sixtofour
        or addr.teredo
        or addr in _NAT64_WELL_KNOWN
        or addr in _NAT64_LOCAL
        or addr in _IPV4_COMPAT
    ):
        return False
    return True


def resolve_public(url: str) -> set[str]:
    """Validate URL syntax and DNS answers; return public IP strings for pinned transport."""
    host = urlsplit(website(url)).hostname
    answers = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    addresses = {ipaddress.ip_address(info[4][0]) for info in answers}
    # A DNS64 resolver may synthesize the matching AAAA alongside A.
    # Never dial translated addresses. Require independent native IPv4
    # evidence in this answer set and reject conflicting/mixed results.
    translated = {a for a in addresses if a in _NAT64_WELL_KNOWN}
    for a in translated:
        native = ipaddress.IPv4Address(int(a) & 0xffffffff)
        if native not in addresses or not is_public_ip(native) or a.scope_id:
            raise ValueError("Unconfirmed or unsafe DNS64 answer")
    addresses -= translated
    if not addresses or any(not is_public_ip(a) or getattr(a, 'scope_id', None) for a in addresses):
        raise ValueError("Non-public DNS answer")
    return {str(a) for a in addresses}


def unblocked(host):
    return ~select(Block.id).where(or_(host == Block.host, host.like(literal("%.") + Block.host))).exists()


def is_host_blocked(db, host: str) -> bool:
    clean = domain(host)
    return not bool(db.scalar(select(unblocked(literal(clean)))))


def is_robots_evidence_url(url: str | None) -> bool:
    if not url or not url.strip():
        return True
    try:
        path = urlsplit(url.strip()).path.lower().rstrip("/")
    except ValueError:
        return True
    return path == "/robots.txt" or path.endswith("/robots.txt")


def classify_evidence_quality(
    evidence_url: str | None,
    *,
    source_kind: str = "third_party",
    terms_summary: str | None = None,
    explicit: str | None = None,
) -> str:
    if is_robots_evidence_url(evidence_url):
        return "robots_only"
    if explicit in {"explicit_written", "official_employer", "terms_documented"}:
        return explicit
    path = (urlsplit((evidence_url or "").strip()).path or "/").rstrip("/")
    if source_kind == "official" and path:
        return "official_employer"
    if path or (terms_summary and terms_summary.strip()):
        return "terms_documented"
    return "unverified"


def _valid_permission_base():
    return (
        Permission.revoked_at.is_(None)
        & (Permission.expires_on.is_(None) | (Permission.expires_on >= now().date()))
        & Permission.evidence_quality.in_(("explicit_written", "official_employer", "terms_documented"))
        & Permission.rate_limit_rpm.between(1, 120)
        & Permission.robots_status.not_in(("disallowed", "unreachable"))
        & func.lower(Permission.evidence_url).like("https://%")
        & ~func.lower(Permission.evidence_url).like("%/robots.txt/%")
        & ~func.lower(Permission.evidence_url).like("%/robots.txt")
        & ~func.lower(Permission.evidence_url).like("%/robots.txt?%")
        & (func.length(func.trim(Permission.evidence_url)) > 8)
        & (func.length(func.trim(Permission.notes)) >= 3)
        & ((func.length(func.trim(Permission.attribution_requirements)) > 0)
           | (func.length(func.trim(Permission.terms_summary)) > 0))
    )


def local_collection_permitted():
    """Permit private collection and storage with valid non-robots evidence (commercial reuse NOT required)."""
    return Source.permission.has(
        Permission.collection_allowed
        & Permission.storage_allowed
        & _valid_permission_base()
    )


def local_display_permitted():
    """Permit private localhost search/display (public republication & commercial reuse NOT required)."""
    return local_collection_permitted() & Source.permission.has(
        Permission.local_display_allowed & Permission.reuse_allowed
    )


def manual_local_display_permitted():
    """Permit operator-entered factual job references locally without granting automated scraping."""
    return Source.permission.has(
        Permission.storage_allowed
        & Permission.local_display_allowed
        & Permission.reuse_allowed
        & _valid_permission_base()
    )


def collection_permitted():
    return local_collection_permitted() & Source.permission.has(
        Permission.reuse_allowed
        & Permission.commercial_reuse_allowed
    )


def documented():
    return collection_permitted() & Source.permission.has(Permission.republication_allowed)


def verified_employer():
    return (
        Company.company_status.in_(("verified", "actively_hiring"))
        & (Company.website_status == "verified")
        & Company.duplicate_of_company_id.is_(None)
        & Company.quarantine_reason.is_(None)
        & Company.last_verified_at.is_not(None)
        & Company.website.is_not(None)
        & (func.length(func.trim(Company.verification_evidence)) > 0)
        & Company.official_domain.is_not(None)
        & unblocked(Company.official_domain)
    )


def verified_endpoint():
    """Bind a grant to one reviewed employer endpoint, including the tenant on a shared ATS."""
    owned = (
        (CareerSite.employer_relationship.in_(("same_domain", "official_subdomain")))
        & ((CareerSite.host == Company.official_domain)
           | CareerSite.host.like(literal("%.") + func.replace(Company.official_domain, "www.", "")))
        & Source.kind.in_(("official", "rss", "api"))
    )
    board = (
        (Source.kind == "ats") & (CareerSite.page_type == "ats_board")
        & (CareerSite.employer_relationship == "verified_ats_board")
        & (func.length(func.trim(CareerSite.board_identifier)) > 0)
        & CareerSite.ats_provider.is_not(None)
    )
    return (
        (CareerSite.source_id == Source.id) & (CareerSite.url == Source.url)
        & (CareerSite.host == Source.host) & (CareerSite.company_id == Company.id)
        & CareerSite.enabled & (CareerSite.verification_status == "verified")
        & (CareerSite.discovery_method != "rejected") & CareerSite.last_verified_at.is_not(None)
        & verified_employer() & (owned | board)
    )


def authorized_feed_or_api_source():
    """Documented multi-employer API or RSS feed endpoint approved under explicit license/terms."""
    return (
        Source.kind.in_(("api", "rss"))
        & Source.permitted_method.in_(("api", "rss"))
        & unblocked(Source.host)
        & Source.permission.has(
            (Permission.api_available | Permission.rss_available)
            & Permission.evidence_quality.in_(("terms_documented", "explicit_written"))
        )
    )


def collection_ready():
    return (
        Source.status.in_(("approved", "validated", "candidate"))
        & Source.permitted_method.in_(("html_permitted", "rss", "api", "ats_api"))
        & unblocked(Source.host)
        & collection_permitted()
        & (
            select(CareerSite.id).join(Company).where(verified_endpoint()).correlate(Source).exists()
            | authorized_feed_or_api_source()
        )
    )


def local_collection_ready():
    """Readiness for private localhost collection/storage without demanding commercial reuse or public republication."""
    return (
        Source.status.in_(("approved", "validated", "candidate"))
        & Source.permitted_method.in_(("html_permitted", "rss", "api", "ats_api"))
        & unblocked(Source.host)
        & local_collection_permitted()
        & (
            select(CareerSite.id).join(Company).where(verified_endpoint()).correlate(Source).exists()
            | authorized_feed_or_api_source()
        )
    )


def local_toggle_ready():
    """Allow enabling an approved source for commercial collection, explicit local display, or manual factual entry."""
    local_auto = local_collection_ready() & Source.permission.has(Permission.local_display_allowed & Permission.reuse_allowed)
    manual_src = (
        Source.status.in_(("approved", "validated"))
        & (Source.permitted_method == "manual_only")
        & unblocked(Source.host)
        & manual_local_display_permitted()
    )
    return collection_ready() | local_auto | manual_src


def source_operational():
    """Whether an already-enabled approved source retains valid commercial, local, or manual rights."""
    return Source.enabled & (Source.status == "approved") & local_toggle_ready()


def authorized_source():
    return Source.enabled & (Source.status == "approved") & collection_ready()


def approved_source():
    return authorized_source() & Source.permission.has(Permission.republication_allowed)


def eligible():
    days = select(AppSettings.freshness_days).where(AppSettings.id == 1).scalar_subquery()
    current = now()
    binding = (
        select(CareerSite.id).join(Company).join(Source, Source.id == CareerSite.source_id)
        .where(verified_endpoint(), CareerSite.company_id == Job.company_id, Source.id == Job.source_id,
               Source.enabled, Source.status == "approved", documented(), unblocked(Source.host),
               Job.source_url == Source.url,
               Source.permitted_method.in_(("html_permitted", "rss", "api", "ats_api")),
               (Job.apply_host == Company.official_domain) | (Job.apply_host == Source.host))
        .correlate(Job).exists()
    )
    return (
        unblocked(Job.apply_host) & binding
        & (Job.posted_at <= current)
        & (func.julianday(Job.posted_at) >= func.julianday(current) - days)
        & (func.length(func.trim(Job.requisition_id)) > 0)
        & (func.length(func.trim(Job.qualification)) > 0)
        & Job.quarantine_reason.is_(None)
        & Job.rejection_reason.is_(None)
        & (Job.deadline.is_(None) | (Job.deadline >= now().date()))
    )


def local_eligible():
    """Eligibility predicate strictly for private localhost search & display (never public exports or cloud sync)."""
    days = select(AppSettings.freshness_days).where(AppSettings.id == 1).scalar_subquery()
    current = now()
    api_or_feed_ok = (
        select(Source.id)
        .where(
            Source.id == Job.source_id,
            Source.enabled,
            Source.status == "approved",
            local_display_permitted(),
            authorized_feed_or_api_source(),
            Job.source_url == Source.url,
            Job.apply_host.is_not(None),
            func.length(func.trim(Job.apply_host)) > 0,
        )
        .correlate(Job)
        .exists()
    )
    employer_endpoint_ok = (
        select(CareerSite.id)
        .join(Company)
        .join(Source, Source.id == CareerSite.source_id)
        .where(
            verified_endpoint(),
            CareerSite.company_id == Job.company_id,
            Source.id == Job.source_id,
            Source.enabled,
            Source.status == "approved",
            local_display_permitted(),
            unblocked(Source.host),
            Job.source_url == Source.url,
            Source.permitted_method.in_(("html_permitted", "rss", "api", "ats_api")),
            (Job.apply_host == Company.official_domain) | (Job.apply_host == Source.host),
        )
        .correlate(Job)
        .exists()
    )
    manual_ok = (
        Job.ingestion_method.in_(("manual_entry", "manual_url", "csv_import", "xlsx_import", "json_import"))
        & select(Source.id)
        .where(
            Source.id == Job.source_id,
            Source.enabled,
            Source.status == "approved",
            Source.status != "blocked",
            Source.status != "restricted",
            unblocked(Source.host),
            manual_local_display_permitted(),
        )
        .correlate(Job)
        .exists()
    )
    # An official notice needs its own reviewed identity and a live grant on every read.
    from .government.registry import PORT, PORT_POLICY, GOA, GOA_POLICY, TAX, TAX_POLICY, PIB, PIB_POLICY, PIB_RSS, PIB_FEEDS, SSB, SSB_POLICY, SSB_APPLICATION
    from .government.maharashtra import WRITTEN
    written = (Source.url.in_(tuple(WRITTEN)) & (Source.country == "IN")
               & Source.permission.has((Permission.evidence_quality == "explicit_written")
                                      & ~Permission.collection_allowed
                                      & (func.length(func.trim(Permission.attribution_requirements)) > 0))
               & (Job.apply_host == Source.host)
               & Job.source_evidence.startswith(literal("https://")+Source.host+"/"))
    notice_ok = select(GovernmentNotice.id).where(
        GovernmentNotice.job_id == Job.id, GovernmentNotice.status == "active",
        func.json_extract(GovernmentNotice.payload, "$.title") == Job.title,
        select(Company.id).where(Company.id == Job.company_id, Company.sector == "government",
            Company.name == func.json_extract(GovernmentNotice.payload, "$.issuer"),
            Company.country == Job.country).correlate(Job, GovernmentNotice).exists(),
        func.json_extract(GovernmentNotice.payload, "$.application") == Job.apply_url,
        func.json_extract(GovernmentNotice.payload, "$.pdf") == Job.source_evidence,
        func.json_extract(GovernmentNotice.payload, "$.advertisement") == Job.requisition_id,
        func.json_extract(GovernmentNotice.payload, "$.deadline") == Job.deadline,
        select(Source.id).where(Source.id == Job.source_id, Source.enabled, Source.status == "approved",
             Source.url == Job.source_url, unblocked(Source.host),
             ((Job.ingestion_method == "government_manual") & (Source.kind == "official")
              & (written | ((Source.url == GOA) & Source.permission.has(Permission.evidence_url == GOA_POLICY))
                 | ((Source.url == PORT) & (Source.host=="mumbaiport.gov.in")
                    & Source.permission.has(Permission.evidence_url==PORT_POLICY)
                    & (Job.source_evidence==PORT) & (Job.apply_url==PORT)
                    & (Job.location_state=="Maharashtra")
                    & (func.json_extract(GovernmentNotice.payload,"$.issuer")=="Mumbai Port Authority"))
                 | ((Source.url == SSB) & Source.permission.has(Permission.evidence_url == SSB_POLICY)
                    & (Job.source_evidence == SSB) & (Job.apply_url == SSB_APPLICATION))
                 | ((Source.url == PIB) & Source.permission.has(Permission.evidence_url == PIB_POLICY)
                    & Job.source_evidence.startswith(PIB + "PressReleasePage.aspx?PRID=")
                    & (Job.apply_url == "https://upsconline.nic.in/")))
              & (Source.permitted_method == "manual_only") & manual_local_display_permitted())
             | ((Job.ingestion_method == "government_rss") & (Source.kind == "rss")
                & (((Source.url == TAX) & Source.permission.has(Permission.evidence_url == TAX_POLICY)
                    & unblocked(literal("www.incometaxindia.gov.in")))
                   | ((Source.url == PIB_RSS) & Source.permission.has(Permission.evidence_url == PIB_FEEDS)
                      & Job.source_evidence.startswith(PIB + "PressReleasePage.aspx?PRID=")
                      & (Job.apply_url == "https://upsconline.nic.in/") & unblocked(literal("www.pib.gov.in"))))
                & authorized_feed_or_api_source() & local_display_permitted())
        ).correlate(Job, GovernmentNotice).exists()
    ).correlate(Job).exists()
    company_ok = (
        select(Company.id)
        .where(
            Company.id == Job.company_id,
            Company.company_status != "quarantined",
            Company.duplicate_of_company_id.is_(None),
            Company.official_domain.is_(None) | unblocked(Company.official_domain),
        )
        .correlate(Job)
        .exists()
    )
    posted_or_created = func.coalesce(Job.posted_at, Job.created_at)
    return (
        unblocked(Job.apply_host)
        & company_ok
        & (((~Job.ingestion_method.in_(("government_manual", "government_rss")))
            & (employer_endpoint_ok | api_or_feed_ok | manual_ok))
           | (Job.ingestion_method.in_(("government_manual", "government_rss")) & notice_ok))
        & (Job.expires_at.is_(None) | (Job.expires_at > current))
        & (posted_or_created <= current)
        & (func.julianday(posted_or_created) >= func.julianday(current) - days)
        & (func.length(func.trim(Job.location)) > 0)
        & (func.length(func.trim(Job.apply_url)) > 8)
        & Job.quarantine_reason.is_(None)
        & Job.rejection_reason.is_(None)
        & (Job.deadline.is_(None) | (Job.deadline >= now().date()))
    )


def local_visible():
    """Vacancies visible exclusively in localhost mode under local private collection/display permissions."""
    return (
        (Job.visibility_scope == "private_local")
        & (Job.state == "verified")
        & Job.verified_at.is_not(None)
        & Job.local_published_at.is_not(None)
        & local_eligible()
    )


def visible():
    return (
        (Job.visibility_scope == "public_export")
        & ~Job.ingestion_method.in_(("government_manual", "government_rss"))
        & (Job.state == "published")
        & Job.verified_at.is_not(None)
        & Job.published_at.is_not(None)
        & eligible()
    )


def review_target(db, site_id: int) -> str:
    """Return a permitted, configured URL for preflight. Never perform I/O."""

    site = db.scalar(
        select(CareerSite)
        .join(Source)
        .where(
            CareerSite.id == site_id,
            CareerSite.enabled,
            CareerSite.url == Source.url,
            approved_source(),
        )
    )
    if site is None or urlsplit(website(site.url)).hostname != site.host:
        raise PermissionError("Site is disabled, blocked or lacks documented collection and reuse rights")
    return site.url


def can_automate_source(db, source_id: int) -> Source:
    """Check whether a source is currently enabled, unblocked, and permitted for commercial automated collection."""
    source = db.scalar(
        select(Source).where(
            Source.id == source_id,
            authorized_source(),
        )
    )
    if source is None:
        raise PermissionError("Source is disabled, restricted, blocked, or lacks unexpired collection rights")
    return source


def can_collect_locally(db, source_id: int) -> Source:
    """Check whether a source is enabled, unblocked, and permitted for private local collection & storage."""
    source = db.scalar(
        select(Source).where(
            Source.id == source_id,
            Source.enabled,
            Source.status == "approved",
            local_collection_ready(),
        )
    )
    if source is None:
        raise PermissionError(
            "Source is disabled, restricted, blocked, or lacks unexpired private collection and storage permissions"
        )
    return source

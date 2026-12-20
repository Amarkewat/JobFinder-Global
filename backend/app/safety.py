"""URL, domain, DNS/SSRF validation, block-list checks and permission predicates."""
import ipaddress
import re
import socket
from urllib.parse import urlsplit, urlunsplit

from sqlalchemy import func, literal, or_, select

from .database import now
from .models import AppSettings, Block, CareerSite, Company, Job, Permission, Source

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


def collection_permitted():
    return Source.permission.has(
        Permission.collection_allowed
        & Permission.storage_allowed
        & Permission.reuse_allowed
        & Permission.commercial_reuse_allowed
        & _valid_permission_base()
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


def collection_ready():
    return (
        Source.status.in_(("approved", "validated", "candidate"))
        & Source.permitted_method.in_(("html_permitted", "rss", "api", "ats_api"))
        & unblocked(Source.host)
        & collection_permitted()
        & select(CareerSite.id).join(Company).where(verified_endpoint()).correlate(Source).exists()
    )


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


def visible():
    return (Job.state == "published") & Job.verified_at.is_not(None) & Job.published_at.is_not(None) & eligible()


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
    """Check whether a source is currently enabled, unblocked, and permitted for automated collection."""
    source = db.scalar(
        select(Source).where(
            Source.id == source_id,
            authorized_source(),
        )
    )
    if source is None:
        raise PermissionError("Source is disabled, restricted, blocked, or lacks unexpired collection rights")
    return source

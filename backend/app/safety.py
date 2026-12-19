"""URL, domain, DNS/SSRF validation, block-list checks and permission predicates."""
import ipaddress
import re
import socket
from urllib.parse import urlsplit, urlunsplit

from sqlalchemy import literal, or_, select

from .database import now
from .models import Block, Job, Permission, Source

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


def collection_permitted():
    return Source.permission.has(
        Permission.collection_allowed
        & Permission.storage_allowed
        & (Permission.expires_on.is_(None) | (Permission.expires_on >= now().date()))
    )


def documented():
    return Source.permission.has(
        Permission.collection_allowed
        & Permission.reuse_allowed
        & Permission.storage_allowed
        & Permission.republication_allowed
        & (Permission.expires_on.is_(None) | (Permission.expires_on >= now().date()))
    )


def approved_source():
    # A removed grant must withdraw visibility even for official sources.
    return (Source.enabled & Source.status.not_in(("restricted", "blocked"))
            & (Source.permitted_method != "external_search_link") & unblocked(Source.host)
            & documented())


def eligible():
    return (
        unblocked(Job.apply_host)
        & Job.source.has(approved_source())
        & (Job.deadline.is_(None) | (Job.deadline >= now().date()))
    )


def visible():
    return (Job.state == "published") & eligible()


def review_target(db, site_id: int) -> str:
    """Return a permitted, configured URL for preflight. Never perform I/O."""
    from .models import CareerSite

    site = db.scalar(
        select(CareerSite)
        .join(Source)
        .where(
            CareerSite.id == site_id,
            CareerSite.enabled,
            Source.enabled,
            CareerSite.host == Source.host,
            documented(),
            unblocked(Source.host),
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
            Source.enabled,
            Source.status == "approved",
            Source.permitted_method.not_in(("manual_only", "external_search_link")),
            unblocked(Source.host),
            collection_permitted(),
        )
    )
    if source is None:
        raise PermissionError("Source is disabled, restricted, blocked, or lacks unexpired collection rights")
    return source

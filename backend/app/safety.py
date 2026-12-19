"""Validation only. No HTTP client or automated scanning in this release."""
import ipaddress
import re
import socket
from urllib.parse import urlsplit, urlunsplit

from sqlalchemy import select, or_, literal

from .database import now
from .models import Block, Source, Permission, Job


def domain(value: str) -> str:
    host = value.lower().rstrip(".")
    parts = host.split(".")
    if (len(host) > 253 or len(parts) < 2 or not re.fullmatch("[a-z]{2,63}", parts[-1])
            or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", p) for p in parts)
            or parts[-1] in {"internal", "local", "localhost", "home", "lan", "arpa", "onion", "invalid"}):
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


def resolve_public(url: str) -> set[str]:
    """Future transport must pin one returned address and verify TLS for hostname."""
    host = urlsplit(website(url)).hostname
    answers = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    addresses = {ipaddress.ip_address(info[4][0]) for info in answers}
    if not addresses or any(not a.is_global or a.is_multicast or
                            (a.version == 6 and (a.ipv4_mapped or a.sixtofour or a.teredo
                             or a in ipaddress.ip_network("64:ff9b::/96"))) for a in addresses):
        raise ValueError("Non-public DNS answer")
    return {str(a) for a in addresses}


def unblocked(host):
    return ~select(Block.id).where(or_(host == Block.host, host.like(literal("%.") + Block.host))).exists()


def documented():
    return Source.permission.has(
        Permission.collection_allowed & Permission.reuse_allowed &
        (Permission.expires_on.is_(None) | (Permission.expires_on >= now().date()))
    )


def approved_source():
    # Manual official postings are reviewed directly. Automation always requires evidence.
    return Source.enabled & unblocked(Source.host) & ((Source.kind == "official") | documented())


def eligible():
    return (unblocked(Job.apply_host) & Job.source.has(approved_source()) &
            (Job.deadline.is_(None) | (Job.deadline >= now().date())))


def visible():
    return (Job.state == "published") & eligible()


def review_target(db, site_id: int) -> str:
    """Return a permitted, configured URL for future preflight. Never perform I/O."""
    from .models import CareerSite

    site = db.scalar(
        select(CareerSite).join(Source).where(
            CareerSite.id == site_id, CareerSite.enabled, Source.enabled,
            CareerSite.host == Source.host, documented(), unblocked(Source.host),
        )
    )
    if site is None or urlsplit(website(site.url)).hostname != site.host:
        raise PermissionError("Site is disabled, blocked or lacks documented collection and reuse rights")
    return site.url

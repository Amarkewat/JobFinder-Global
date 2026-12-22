"""Reviewed, exact JSON feeds. An API grant and a private schedule are independent."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import re
from urllib.parse import unquote, urlsplit

from sqlalchemy import select

from ..ats.adapters import USAJOBS_URL, usajobs_credentials
from ..database import now
from ..government.registry import GOV_FEEDS, ROBOTS_HANDOFFS
from .catalog import GLOBAL, GRANTS, INDIA, JOBICY, REGIONAL, SWEDEN
from ..models import LocalSchedule, Source
from ..safety import is_host_blocked, authorized_feed_or_api_source, local_display_permitted, website

REMOTIVE = "https://remotive.com/api/remote-jobs"
REMOTE_OK = "https://remoteok.com/api"
HIMALAYAS = "https://himalayas.app/jobs/api"
ARBEITNOW = "https://www.arbeitnow.com/api/job-board-api"
REGIONS = {
    f"{HIMALAYAS}/search?country={country}&exclude_worldwide=true&sort=recent": country
    for country in ("IN", "AE", "SA")
}
REGIONS.update(REGIONAL)
# Local polling floors in minutes. Unknown upstream limits are never treated as unlimited.
FLOORS = {**dict.fromkeys(GOV_FEEDS, 1440), REMOTIVE: 360, REMOTE_OK: 60, HIMALAYAS: 120, ARBEITNOW: 60, USAJOBS_URL: 360,
          **dict.fromkeys(REGIONS, 360), **{u: g.minutes for u, g in GRANTS.items()}}


def day_start(day=None):
    """The operator's calendar day, expressed as naive UTC like SQLite timestamps."""
    local = day or datetime.now().date()
    return datetime.combine(local, datetime.min.time()).astimezone(timezone.utc).replace(tzinfo=None)


def digest(permission):
    values = {c.name: getattr(permission, c.name) for c in permission.__table__.columns}
    return sha256(json.dumps(values, sort_keys=True, default=str).encode()).hexdigest()


def enroll(db, source):
    if source.url not in FLOORS or db.get(LocalSchedule, source.id):
        raise ValueError("Unknown or already enrolled endpoint")
    minutes = FLOORS[source.url]
    item = LocalSchedule(source_id=source.id, permission_id=source.permission.id,
                         endpoint=source.url, grant_digest=digest(source.permission),
                         interval_minutes=minutes, next_run_at=now())
    db.add(item)
    db.flush()
    require_feed(db, item)
    item.next_run_at = max(now(), earliest(item, source))
    return item


def require_feed(db, item):
    if item.suspended or item.endpoint not in FLOORS:
        raise PermissionError("Schedule requires review")
    if item.endpoint == SWEDEN and is_host_blocked(db, "arbetsformedlingen.se"):
        raise PermissionError("Platsbanken application host is blocked")
    if item.endpoint in GOV_FEEDS and is_host_blocked(db, urlsplit(ROBOTS_HANDOFFS[item.endpoint][1]).hostname):
        raise PermissionError("Government destination is blocked")
    kind = "rss" if item.endpoint in GOV_FEEDS else "api"
    source = db.scalar(select(Source).where(
        Source.id == item.source_id, Source.url == item.endpoint,
        Source.host == urlsplit(item.endpoint).hostname, Source.enabled, Source.status == "approved",
        Source.kind == kind, Source.permitted_method == kind,
        authorized_feed_or_api_source(), local_display_permitted()))
    if not source or not (source.permission.rss_available if kind == "rss" else source.permission.api_available):
        raise PermissionError("Source disabled or missing current local API rights")
    p = source.permission
    if (p.id != item.permission_id or digest(p) != item.grant_digest
            or p.robots_status not in ("allowed", "partial") or not p.attribution_requirements):
        raise PermissionError("Source grant changed. Review before rescheduling")
    if item.endpoint in GOV_FEEDS:
        if p.evidence_url != GOV_FEEDS[item.endpoint]:
            raise PermissionError("Unreviewed recruitment terms")
    if source.url == USAJOBS_URL and not usajobs_credentials():
        raise PermissionError("USAJOBS credentials missing")
    return source


def earliest(item, source):
    last = source.last_scanned_at
    prior = last + timedelta(minutes=FLOORS[item.endpoint]) if last else datetime.min
    return max(prior, item.blocked_until or datetime.min)


def valid_destination(endpoint, apply_url):
    """Verify feed-owned canonical job routes without following third-party links."""
    try:
        url = urlsplit(website(apply_url))
    except ValueError:
        return False
    path = unquote(url.path)
    if (len(apply_url) > 2048 or '\\' in path or '//' in path or '..' in path
            or re.search(r'(?i)(?:https?:|%2f|%5c|[\x00-\x1f])', path)
            or re.search(r'(?i)(?:https?:|//|(?:^|&)(?:redirect|next|return|url|target|dest)\w*=)', unquote(url.query))):
        return False
    if endpoint in (INDIA, GLOBAL, SWEDEN, JOBICY):
        host, pattern = {
            INDIA: ("devglobaljobs.com", r"/jobs/detail/[a-zA-Z0-9_-]+/?"),
            GLOBAL: ("devglobaljobs.com", r"/jobs/detail/[a-zA-Z0-9_-]+/?"),
            JOBICY: ("jobicy.com", r"/jobs/\d+-[^/]+/?"),
            SWEDEN: ("arbetsformedlingen.se", r"/platsbanken/annonser/\d+/?"),
        }[endpoint]
        return url.hostname == host and not url.query and bool(re.fullmatch(pattern, path))
    if endpoint in (REMOTIVE, REMOTE_OK):
        return url.hostname == urlsplit(endpoint).hostname and bool(re.fullmatch(r'/remote-jobs/[^?#]+-\d+/?', path))
    if endpoint == HIMALAYAS or endpoint in REGIONS:
        return url.hostname == "himalayas.app" and bool(re.fullmatch(r'/companies/[^/]+/jobs/[^/]+/?', path))
    if endpoint == ARBEITNOW:
        return url.hostname in {"www.arbeitnow.com", "www.arbeitnow.ch", "www.arbeitnow.fr", "www.arbeitnow.co.uk"} and bool(
            re.fullmatch(r'/jobs/companies/[^/]+/[^/]+/?', path))
    if endpoint == USAJOBS_URL:
        return url.hostname == "www.usajobs.gov" and bool(re.fullmatch(r'/job/\d+/?', path, re.I))
    return False

"""Single bounded private collector. A queue claim precedes I/O. Ingestion is atomic."""
import asyncio
from datetime import timedelta, timezone
from email.utils import parsedate_to_datetime
import json
from urllib.parse import urlsplit

from sqlalchemy import func, or_, select

from ..ats.adapters import USAJOBSAdapter, USAJOBS_URL, usajobs_credentials
from ..ats.feeds import extract_public_api_jobs
from ..database import now, open_session
from ..discovery.job_importer import try_activate_local_job
from ..extraction.dedup import save_candidate_to_drafts
from ..extraction.normalizer import parse_datetime_safe
from ..models import AppSettings, Job, LocalSchedule, Scan, ScanJob, Source
from ..government.engine import classify_municipal
from ..government.registry import GOV_FEEDS, ROBOTS_HANDOFFS
from ..government.feeds import ingest_rss, read_rss
from ..net import DNSLookupUnavailable, SafeHttpClient
from ..review import CLOSED, SCAM, log
from ..safety import is_host_blocked, local_visible, visible
from .catalog import GLOBAL, GRANTS, INDIA, JOBICY, STATUS, SWEDEN, extract, next_page
from .feeds import (ARBEITNOW, FLOORS, HIMALAYAS, REGIONS, REMOTE_OK, day_start,
                    earliest, require_feed, valid_destination)


def status(db):
    settings = db.get(AppSettings, 1)
    items = []
    for item in db.scalars(select(LocalSchedule).order_by(LocalSchedule.source_id)):
        src = db.get(Source, item.source_id)
        error = None
        try:
            require_feed(db, item)
        except PermissionError as exc:
            error = str(exc)
        scan = db.get(ScanJob, item.scan_id) if item.scan_id else None
        due = None if error else max(earliest(item, src), item.next_run_at)
        items.append(dict(source_id=src.id, name=src.name, interval=item.interval_minutes,
                          minimum=FLOORS.get(item.endpoint), blocked=error,
                          state=scan.status if scan else "waiting", retries=item.retry_count,
                          last_attempt=item.last_attempt_at, last_success=src.last_scanned_at,
                          next_run=due if settings.local_automation == "running" else None,
                          error=item.last_error, successes=item.successes, failures=item.failures,
                          duplicates=item.duplicates, last_saved=scan.jobs_saved if scan else 0))
    active = or_(local_visible(), visible())
    def count(*criteria):
        return db.scalar(select(func.count(Job.id)).where(*criteria))
    return dict(state=settings.local_automation, sources=items,
                usajobs_configured=bool(usajobs_credentials()),
                active=count(active), collected_today=count(Job.visibility_scope == "private_local",
                                                          Job.created_at >= day_start()),
                posted_today=count(active, Job.posted_at >= day_start(), Job.posted_at <= now()),
                expired=count(Job.state == "expired", Job.visibility_scope == "private_local"),
                **{field: sum(x[field] for x in items) for field in ("successes", "failures", "duplicates")})


def expire(db):
    current = now()
    cutoff = current - timedelta(days=db.get(AppSettings, 1).freshness_days)
    for job in db.scalars(select(Job).where(
            Job.visibility_scope == "private_local", Job.state == "verified",
            or_(Job.deadline < current.date(), Job.expires_at <= current,
                func.coalesce(Job.posted_at, Job.created_at) < cutoff))):
        job.state = "expired"
        log(db, "job", job.id, "local_expiry", "verified", "expired")


def recover(db):
    for item in db.scalars(select(LocalSchedule).where(LocalSchedule.scan_id.is_not(None))):
        scan = db.get(ScanJob, item.scan_id)
        if scan and scan.status in ("running", "queued"):
            scan.status = "cancelled"
            scan.notes = "Interrupted. One catch-up scan after cooldown."
            item.next_run_at = max(now(), item.blocked_until or now())


def claim(db):
    cfg = db.get(AppSettings, 1)
    if cfg.local_automation != "running" or cfg.emergency_stop:
        return None
    current = now()
    for item in db.scalars(select(LocalSchedule).where(
            LocalSchedule.next_run_at <= current, ~LocalSchedule.suspended
    ).order_by(LocalSchedule.next_run_at, LocalSchedule.source_id)):
        try:
            src = require_feed(db, item)
        except PermissionError:
            continue
        if current < earliest(item, src):
            continue
        if db.scalar(select(ScanJob.id).where(ScanJob.source_id == src.id,
                                              ScanJob.status.in_(("queued", "running")))):
            continue
        scan = ScanJob(source_id=src.id, mode="source", status="running", total_urls=1,
                       target_urls_json=json.dumps([src.url]), notes="Scheduled private API scan")
        db.add(scan)
        db.flush()
        item.last_attempt_at = current
        item.blocked_until = current + timedelta(minutes=FLOORS[src.url])
        item.next_run_at = item.blocked_until
        item.scan_id = scan.id
        db.commit()
        return src.id, scan.id
    return None


def checked(db, source_id, scan_id):
    item = db.get(LocalSchedule, source_id)
    cfg = db.get(AppSettings, 1)
    scan = db.get(ScanJob, scan_id)
    if (cfg.emergency_stop or cfg.local_automation != "running" or not item or item.scan_id != scan_id
            or not scan or scan.status != "running"):
        raise PermissionError("Schedule inactive")
    return item, require_feed(db, item), scan


async def fetch_page(url, rpm, client, allowed):
    allowed.clear()
    allowed.update((url, f"https://{urlsplit(url).hostname}/robots.txt"))
    if url in GOV_FEEDS:
        # The observed redirect has a double slash. Never let it override a
        # refusal at the destination's canonical robots URL.
        _, target, canonical_url = ROBOTS_HANDOFFS[url]
        allowed.update((canonical_url, target))
        canonical = await client.check_robots(url.replace("//"+urlsplit(url).hostname+"/",
            "//"+urlsplit(canonical_url).hostname+"/",1), rpm=rpm)
        if not canonical.allowed:
            raise PermissionError("Destination robots unavailable or denied")
    robots = await client.check_robots(url, rpm=rpm)
    if not robots.allowed:
        if robots.status == "unreachable":
            raise RuntimeError("Robots unavailable")
        raise PermissionError("Blocked by robots")
    response = await client.fetch(url, rpm=rpm)
    if response.final_url != url:
        raise PermissionError("Unexpected endpoint")
    return response


async def read_feed(endpoint, rpm, client, allowed, known, outcome):
    if endpoint == USAJOBS_URL:
        return await USAJOBSAdapter().collect(endpoint, client, rpm=rpm, limit=100)
    if endpoint in (INDIA, GLOBAL, JOBICY, SWEDEN):
        results, url = [], endpoint
        while url:
            response = await fetch_page(url, rpm, client, allowed)
            payload = json.loads(response.text)
            rows = payload["hits" if endpoint == SWEDEN else "jobs"]
            if not isinstance(rows, list) or len(rows) > 100:
                raise ValueError("Invalid jobs page")
            page = list(extract(endpoint, rows))
            if rows and not page:
                raise ValueError("Unrecognized provider schema")
            results.extend(page)
            outcome["pages"] += 1
            outcome["rejected"] += len(rows) - len(page)
            # Newest-first. Recheck the head and stop on a fully known page.
            if page and all(x.requisition_id in known for x in page):
                break
            url = next_page(endpoint, outcome["pages"], payload)
        return results
    response = await fetch_page(endpoint, rpm, client, allowed)
    payload = json.loads(response.text)
    if endpoint == REMOTE_OK:
        if not isinstance(payload, list) or not payload or not payload[0].get("legal"):
            raise PermissionError("Missing feed notice")
    elif not isinstance(payload, dict) or not isinstance(payload.get("data" if endpoint == ARBEITNOW else "jobs"), list):
        raise ValueError("Unexpected feed schema")
    return extract_public_api_jobs(response.text, endpoint, limit=300)


def ingest(db, source, scan, jobs):
    current = now()
    cutoff = current - timedelta(days=db.get(AppSettings, 1).freshness_days)
    seen = set()
    for data in jobs:
        scan.jobs_extracted += 1
        raw = data.raw_data
        link = data.apply_url
        expiry = None
        if source.url == HIMALAYAS or source.url in REGIONS:
            expiry = parse_datetime_safe(raw.get("expiryDate"))
            if link != raw.get("applicationLink") or (raw.get("expiryDate") and not expiry):
                scan.jobs_rejected += 1
                continue
        if source.url in (JOBICY, SWEDEN, GLOBAL, INDIA) and raw["expiryDate"]:
            expiry = parse_datetime_safe(raw["expiryDate"])
            if not expiry:
                scan.jobs_rejected += 1
                continue
            if len(str(raw["expiryDate"])) == 10:
                expiry += timedelta(days=1)
        signals = f"{data.title} {data.description}"
        if (SCAM.search(signals) or CLOSED.search(signals)
                or data.source_url != source.url or not valid_destination(source.url, link)
                or is_host_blocked(db, urlsplit(link).hostname)
                or not data.requisition_id or not data.posted_at or data.posted_at > current
                or not any(raw.get(k) for k in ("companyName", "company_name", "company", "MatchedObjectDescriptor"))):
            scan.jobs_rejected += 1
            continue
        if data.canonical_apply_url in seen:
            scan.jobs_duplicates += 1
            continue
        seen.add(data.canonical_apply_url)
        prior = db.scalar(select(Job).where(Job.canonical_apply_url == data.canonical_apply_url))
        if prior:
            scan.jobs_duplicates += 1
            if (prior.source_id == source.id and prior.visibility_scope == "private_local"
                    and prior.state == "verified" and prior.requisition_id == data.requisition_id):
                prior.last_checked_at = current
                classify_municipal(db, prior)
                # Honor earlier closures. A re-listing never reactivates a manual hold.
                if expiry and (not prior.expires_at or expiry < prior.expires_at):
                    prior.expires_at = expiry
                if data.deadline and (not prior.deadline or data.deadline < prior.deadline):
                    prior.deadline = data.deadline
            continue
        if (data.posted_at < cutoff or (expiry and expiry <= current)
                or (data.deadline and data.deadline < current.date())):
            scan.jobs_rejected += 1
            continue
        try:
            with db.begin_nested():
                job, created = save_candidate_to_drafts(
                    db, data=data, source_id=source.id, extraction_method="scheduled_api",
                    source_evidence=source.permission.evidence_url, commit=False)
                if not created:
                    scan.jobs_duplicates += 1
                    continue
                job.expires_at = expiry
                if not try_activate_local_job(db, job, actor="scheduled_local_verify"):
                    raise ValueError("Not eligible")
                classify_municipal(db, job)
                scan.jobs_saved += 1
        except ValueError:
            scan.jobs_rejected += 1
    expire(db)


def retry_time(value):
    try:
        if value and value.isdigit():
            return now() + timedelta(seconds=int(value))
        if value:
            dt = parsedate_to_datetime(value)
            return dt.astimezone(timezone.utc).replace(tzinfo=None)
    except (ValueError, TypeError, OverflowError):
        return now() + timedelta(days=1)
    return now()


async def run(source_id, scan_id, *, client_factory=None, robots_cache=None):
    client = None
    try:
        with open_session() as db:
            _, src, _ = checked(db, source_id, scan_id)
            endpoint = src.url
            grant = GRANTS.get(endpoint)
            rpm = min(src.permission.rate_limit_rpm, grant.rpm if grant else 2)
            known = list(db.scalars(select(Job.requisition_id).where(
                Job.source_id == source_id, Job.state == "verified", Job.visibility_scope == "private_local"
            ).order_by(Job.last_checked_at, Job.id).limit(1500))) if grant else []
            allowed = {endpoint + "?ResultsPerPage=100", f"https://{src.host}/robots.txt"}

            def guard(url):
                # Recheck revocation and stop state after any per-host rate wait.
                with open_session() as fresh:
                    checked(fresh, source_id, scan_id)
                    if endpoint in GOV_FEEDS and is_host_blocked(fresh, urlsplit(url).hostname):
                        raise PermissionError("Blocked government host")
                if url not in allowed:
                    raise PermissionError("Unexpected feed redirect")

            client = client_factory() if client_factory else SafeHttpClient(
                db=db, max_requests=7 if grant else 4 if endpoint in GOV_FEEDS else 2,
                redirect_edges=frozenset({ROBOTS_HANDOFFS[endpoint][:2]}) if endpoint in GOV_FEEDS else frozenset(),
                before_request=guard, robots_cache=robots_cache)
        outcome = {"rejected": 0, "pages": 0}
        closed = set()
        if endpoint == JOBICY:
            ids = [i for i in known if i and i.isascii() and i.isdigit()][:400]
            for start in range(0, len(ids), 100):
                batch = ids[start:start+100]
                res = await fetch_page(STATUS + ",".join(batch), rpm, client, allowed)
                for row in json.loads(res.text)["jobs"]:
                    if str(row["id"]) in batch and row["status"] == "closed":
                        closed.add(str(row["id"]))
            with open_session() as db:
                checked(db, source_id, scan_id)
                for job in db.scalars(select(Job).where(Job.source_id == source_id,
                        Job.requisition_id.in_(ids), Job.visibility_scope == "private_local",
                        Job.state == "verified")):
                    job.last_checked_at = now()
                    if job.requisition_id in closed:
                        job.state = "expired"
                        log(db, "job", job.id, "provider_closed", "verified", "expired")
                db.commit()
        if endpoint in GOV_FEEDS:
            result = await fetch_page(endpoint, rpm, client, allowed)
            jobs = read_rss(result.body, endpoint)
        else:
            jobs = await read_feed(endpoint, rpm, client, allowed, set(known), outcome)
        with open_session() as db:
            item, src, scan = checked(db, source_id, scan_id)
            scan.jobs_rejected += outcome["rejected"]
            if endpoint in GOV_FEEDS:
                ingest_rss(db, src, scan, jobs)
            else:
                ingest(db, src, scan, jobs)
            pages = outcome["pages"] or 1
            if endpoint not in GOV_FEEDS and jobs and scan.jobs_saved == scan.jobs_duplicates == 0:
                raise ValueError("No recognized vacancies")
            src.last_scanned_at = now()
            src.availability_status = "reachable"
            db.add(Scan(source_id=source_id, scan_job_id=scan_id, result="success",
                        found=scan.jobs_extracted, extracted_count=scan.jobs_extracted,
                        duplicates_count=scan.jobs_duplicates, saved_count=scan.jobs_saved,
                        notes="Private scheduled API scan"))
            scan.status = "completed"
            scan.total_urls = scan.processed_urls = scan.cursor_index = pages
            scan.notes = f"Private scheduled API scan · {pages} pages · {len(closed)} closed"
            item.successes += 1
            item.duplicates += scan.jobs_duplicates
            item.retry_count, item.last_error = 0, None
            item.blocked_until = now() + timedelta(minutes=FLOORS[endpoint])
            item.next_run_at = now() + timedelta(minutes=item.interval_minutes)
            db.commit()
    except (asyncio.CancelledError, Exception) as exc:
        with open_session() as db:
            item, scan = db.get(LocalSchedule, source_id), db.get(ScanJob, scan_id)
            if item and scan and item.scan_id == scan_id and scan.status == "running":
                if isinstance(exc, asyncio.CancelledError):
                    scan.status = "cancelled"
                else:
                    # Never persist an exception message, payload, or request headers.
                    scan.status, scan.error_count = "failed", 1
                    source = db.get(Source, source_id)
                    # An unavailable resolver yields no destination. An unsafe answer, revoked
                    # grant, unexpected redirect or access denial always requires review.
                    hold = isinstance(exc, PermissionError) and not isinstance(exc, DNSLookupUnavailable)
                    source.availability_status = "restricted" if hold else "error"
                    item.failures += 1
                    item.retry_count += 1
                    limited = any(x["status_code"] == 429 for x in getattr(client, "request_log", []))
                    item.last_error = "Rate limited" if limited else type(exc).__name__
                    scan.notes = item.last_error
                    db.add(Scan(source_id=source_id, scan_job_id=scan_id, result="failed", found=0,
                                notes="Private scheduled API scan", error_message=item.last_error))
                    item.suspended = hold and not limited
                    minutes = FLOORS.get(item.endpoint, 360) * 2 ** min(item.retry_count - 1, 3)
                    item.blocked_until = max(now() + timedelta(minutes=minutes),
                                             retry_time(getattr(client, "retry_after", None)))
                    item.next_run_at = item.blocked_until
                    if limited or getattr(client, "retry_after", None):
                        for peer in db.scalars(select(LocalSchedule)):
                            if urlsplit(peer.endpoint).hostname == urlsplit(item.endpoint).hostname:
                                peer.blocked_until = max(peer.blocked_until or now(), item.blocked_until)
                db.commit()
        if isinstance(exc, asyncio.CancelledError):
            raise

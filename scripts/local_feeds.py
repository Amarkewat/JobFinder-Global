"""Opt-in setup for reviewed APIs. No vacancy requests, network, or public grants."""
import argparse
from collections import Counter
import json
from urllib.parse import urlsplit

from sqlalchemy import select

from backend.app.ats.adapters import USAJOBS_URL, usajobs_credentials
from backend.app.automation.feeds import FLOORS, REGIONS, HIMALAYAS, enroll, valid_destination
from backend.app.automation.local import expire
from backend.app.automation.catalog import GRANTS
from backend.app.database import now, open_session
from backend.app.discovery.job_importer import try_activate_local_job
from backend.app.extraction.normalizer import classify_location, extract_qualifications_structured, parse_datetime_safe
from backend.app.models import AppSettings, Job, LocalSchedule, Permission, ScanExtractedJob, Source
from backend.app.review import log


def add_region(db, endpoint):
    country = REGIONS[endpoint]
    src = Source(name=f"Himalayas remote · {country}", kind="api", host="himalayas.app",
                 url=endpoint, country=country, status="approved", permitted_method="api",
                 enabled=True, scan_frequency_minutes=FLOORS[endpoint])
    db.add(src)
    db.flush()
    src.permission = Permission(
        collection_allowed=True, storage_allowed=True, reuse_allowed=True, local_display_allowed=True,
        republication_allowed=False, commercial_reuse_allowed=False, api_available=True,
        evidence_quality="terms_documented", evidence_url="https://himalayas.app/api",
        notes="Phase 3.1G reviewed GET country search for a private local dashboard.",
        terms_summary="Public API and automation under clause 30A. No redistribution. Remove expired listings.",
        attribution_requirements="Credit Himalayas visibly and use applicationLink unchanged.",
        rate_limit_rpm=2, robots_status="partial")
    db.flush()
    return src


def repair(db):
    counts = Counter()
    expire(db)
    for job in db.scalars(select(Job).where(
            Job.ingestion_method == "public_api", Job.visibility_scope == "private_local",
            Job.source_url.in_(FLOORS), Job.state.in_(("verified", "pending")))):
        counts["audited"] += 1
        before = job.state
        if not valid_destination(job.source_url, job.apply_url) or job.apply_host != urlsplit(job.apply_url).hostname:
            job.state = "quarantined"
            job.quarantine_reason = "Provider application destination needs review"
            counts["held"] += 1
            log(db, "job", job.id, "local_link_hold", before, job.state)
            continue
        if job.source_url == HIMALAYAS:
            raw = db.scalar(select(ScanExtractedJob.raw_json).where(
                ScanExtractedJob.saved_job_id == job.id, ScanExtractedJob.apply_url == job.apply_url))
            if raw:
                payload = json.loads(raw)
                if payload.get("applicationLink") != job.apply_url:
                    raise ValueError("Review Himalayas attribution before applying")
                job.expires_at = parse_datetime_safe(payload.get("expiryDate"))
        if before != "verified":
            continue
        changed = False
        if job.country == "ZZ":
            info = classify_location(location_text=job.location, title=job.title, work_mode=job.work_mode)
            if info["country"] != "ZZ":
                for key in ("country", "location_city", "eligibility_countries", "remote_scope"):
                    setattr(job, key, info[key])
                counts["country"] += 1
                changed = True
        quals = extract_qualifications_structured(f"{job.title}\n{job.description}")
        if quals != (job.qualification, job.required_qualification, job.preferred_qualification):
            job.qualification, job.required_qualification, job.preferred_qualification = quals
            counts["qualifications"] += 1
            changed = True
        if job.is_fresher and (job.experience_min_years or 0) > 0:
            job.is_fresher = False
            counts["overlap"] += 1
            changed = True
        if changed and not try_activate_local_job(db, job, actor="local_quality_audit"):
            raise ValueError("Review local visibility before applying")
    expire(db)
    return counts


def setup(db, usa=False):
    if db.get(AppSettings, 1).local_automation != "stopped":
        raise ValueError("Stop the private queue before enrollment")
    for endpoint in ([USAJOBS_URL] if usa else [url for url in FLOORS if url != USAJOBS_URL and url not in GRANTS]):
        src = db.scalar(select(Source).where(Source.url == endpoint))
        if not src and endpoint in REGIONS:
            src = add_region(db, endpoint)
        if not src:
            raise ValueError("Missing registered endpoint. Review the source registry first.")
        if db.get(LocalSchedule, src.id):
            continue
        if usa:
            p = src.permission
            if (not usajobs_credentials() or src.status != "validated" or src.enabled or not p
                    or p.revoked_at or p.republication_allowed or p.commercial_reuse_allowed
                    or p.evidence_url != "https://developer.usajobs.gov/API-Reference/GET-api-Search"):
                raise ValueError("Review disabled USAJOBS source and credentials first")
            p.evidence_url = "https://developer.usajobs.gov/guides/terms-of-service"
            p.terms_summary = "OPM open public data. Registered Search API. Private local use only here."
            p.attribution_requirements = "Credit USAJOBS and link directly to the announcement."
            p.notes = "Search registration configured locally. Check robots before every request."
            p.collection_allowed = True
            src.enabled, src.status = True, "approved"
            db.flush()
        item = enroll(db, src)
        log(db, "source", src.id, "private_schedule_grant", None, "enrolled",
            minutes=item.interval_minutes, endpoint=endpoint, reviewed=now().date())
        print("Enrolled", src.id, src.name, item.interval_minutes, "minutes")
    if not usa:
        print("Local quality audit", dict(repair(db)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--usajobs", action="store_true", help="Only enroll the configured USAJOBS source")
    args = parser.parse_args()
    with open_session() as db:
        setup(db, args.usajobs)
        if args.apply:
            db.commit()
        else:
            print("Preview only. No changes saved.")

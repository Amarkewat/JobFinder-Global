"""Local founder dashboard and review actions."""
from typing import Literal
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import Field
from sqlalchemy import func, select

from ..automation.scheduler import automation_manager
from ..common import DB, Pages, paginate, require
from .. import database
from ..database import now
from ..models import (AppSettings, CareerSite, Company, Job, ReviewEvent, Scan, ScanJob, ScheduledTask,
                      Source, TaskExecution)
from ..net import SafeHttpClient
from ..review import log, review
from ..safety import documented, is_host_blocked, local_visible, visible
from ..schemas import Input, RecordId
from urllib.parse import urlsplit

router = APIRouter(prefix="/api/v1/admin", tags=["Control center"])


@router.get("/control")
def control(db: DB):
    def total(model, *where):
        return db.scalar(select(func.count()).select_from(model).where(*where))

    files = list((database.db_path.parent / "backups").glob("jobfinder-*.sqlite3"))
    last = max((p.stat().st_mtime for p in files if p.is_file()), default=None)
    next_due = db.scalar(select(func.min(ScheduledTask.next_run_at)).where(
        ScheduledTask.enabled, ScheduledTask.status.in_(("idle", "queued"))))
    errors = list(db.scalars(select(TaskExecution.error_message).where(
        TaskExecution.error_message.is_not(None)).order_by(TaskExecution.id.desc()).limit(5)))
    errors.extend(db.scalars(select(Scan.error_message).where(
        Scan.error_message.is_not(None)).order_by(Scan.id.desc()).limit(5)))
    worker = automation_manager.status_snapshot(db)
    due = [row["next_run"] for row in worker["local"]["sources"] if row["next_run"]]
    if next_due:
        due.append(next_due)
    return {
        "private_scanning": worker["local"]["state"],
        "total_companies": total(Company),
        "verified_websites": total(Company, Company.website_status == "verified"),
        "candidate_websites": total(Company, Company.website_status.in_(("candidate", "under_review"))),
        "rejected_websites": total(Company, Company.website_status.in_(("rejected", "invalid", "inactive", "suspicious"))),
        "verified_career_pages": total(CareerSite, CareerSite.verification_status == "verified", CareerSite.discovery_method != "rejected"),
        "detected_ats_boards": total(CareerSite, CareerSite.ats_provider.is_not(None), CareerSite.discovery_method != "rejected"),
        "actively_hiring": db.scalar(select(func.count(func.distinct(Job.company_id))).where(visible())),
        "career_sites": total(CareerSite, CareerSite.discovery_method != "rejected"),
        "working_sources": total(Source, Source.enabled, Source.status == "approved", documented(),
                                 Source.availability_status == "reachable",
                                 Source.id.in_(select(Scan.source_id).where(Scan.result == "success", Scan.found > 0))),
        "reachable_sources": total(Source, Source.availability_status == "reachable"),
        "restricted_sources": total(Source, (Source.availability_status == "restricted") | (Source.status == "restricted")),
        "failed_sources": total(Source, Source.availability_status.in_(("unreachable", "error"))),
        "collected_today_utc": total(Job, Job.created_at >= now().date()),
        "pending": total(Job, Job.state == "pending"),
        "verified": total(Job, Job.state == "verified"),
        "quarantined": total(Job, Job.state == "quarantined"),
        "rejected": total(Job, Job.state == "rejected"),
        "published": total(Job, visible()),
        "local_searchable": total(Job, local_visible()),
        "expired": total(Job, Job.state == "expired"),
        "quarantined_companies": total(Company, Company.company_status == "quarantined"),
        "duplicates_prevented": db.scalar(select(func.sum(ScanJob.jobs_duplicates))) or 0,
        "automatic_publishing": require(db, AppSettings, 1).auto_publish,
        "automation_enabled": worker["automation_enabled"],
        "emergency_stop": worker["emergency_stop"],
        "active_http": worker["active_http_workers"],
        "active_browsers": worker["active_browser_workers"],
        "running_tasks": total(ScheduledTask, ScheduledTask.status == "running"),
        "peak_memory_mb": worker["memory_mb"],
        "database_mb": round(db.connection().exec_driver_sql("PRAGMA page_count").scalar() *
                             db.connection().exec_driver_sql("PRAGMA page_size").scalar() / 1048576, 2),
        "last_backup_utc": datetime.fromtimestamp(last, timezone.utc) if last else None,
        "next_due_utc": min(due, default=None),
        "errors": errors,
        "health": [{"host": s.host, "result": s.availability_status, "notes": s.validation_notes}
                   for s in db.scalars(select(Source).where(Source.availability_status.in_(
                       ("unreachable", "error"))).order_by(Source.id).limit(50))],
    }


@router.get("/history/{subject}/{key}")
def history(subject: Literal["job", "company", "source"], key: RecordId, db: DB, pages: Pages):
    return paginate(db, select(ReviewEvent).where(ReviewEvent.subject == subject,
                    ReviewEvent.record_id == key).order_by(ReviewEvent.id.desc()), pages)


@router.get("/website-review")
def website_queue(db: DB, pages: Pages):
    return paginate(
        db,
        select(Company)
        .where(Company.website_status.in_(("candidate", "under_review", "rejected", "inactive", "suspicious", "invalid", "unreachable")))
        .order_by(Company.last_verified_at.desc(), Company.id),
        pages,
    )


class Decision(Input):
    approve: bool
    evidence: str = Field(min_length=12, max_length=1000)


@router.post("/website-review/{key}")
def decide(key: RecordId, data: Decision, db: DB):
    company = require(db, Company, key)
    host = urlsplit(company.website or "").hostname
    if data.approve and (
        not host
        or is_host_blocked(db, host)
        or company.website_status not in ("candidate", "under_review")
        or not company.last_verified_at
        or "HTTP 200 at" not in (company.verification_evidence or "")
        or "conflict" in (company.verification_evidence or "").lower()
        or not data.evidence.strip()
    ):
        raise HTTPException(409, "Check the candidate website and resolve identity conflicts first")
    before = company.website_status
    company.website_status = "verified" if data.approve else "rejected"
    company.official_domain = host if data.approve else None
    company.verification_evidence = data.evidence
    company.last_verified_at = now()
    if company.company_status != "actively_hiring":
        company.company_status = "verified" if data.approve else "discovered"
    log(db, "company", key, "manual_website", before, company.website_status, evidence=data.evidence)
    db.commit()
    return company


@router.post("/review/{key}")
async def assess(key: RecordId, data: Input, db: DB):
    job = require(db, Job, key)
    if job.state not in ("pending", "verified", "queued", "published"):
        raise HTTPException(409, "Reopen the job first")
    return await review(db, job, SafeHttpClient(db=db), monitor=job.state != "pending")

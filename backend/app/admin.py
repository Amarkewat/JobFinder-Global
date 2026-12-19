from typing import Literal
from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, select, literal
from sqlalchemy.orm import joinedload

from .common import DB, Pages, Search, count, paginate, require
from .database import now
from .models import AppSettings, Block, CareerSite, Company, Job, Message, Permission, QueueItem, Scan, Source
from .safety import documented, eligible, unblocked, visible
from .schemas import (BlockIn, CareerIn, CompanyIn, JobIn, PermissionIn, ScanIn,
                      Input, RecordId, SettingsIn, SourceIn, State)

router = APIRouter(prefix="/api/v1/admin", tags=["Local administration"])


def reset_review(db, job):
    db.execute(delete(QueueItem).where(QueueItem.job_id == job.id))
    job.state = "pending"
    job.verified_at = job.published_at = None


def save(db, model, data, key=None):
    values = data.model_dump()
    if "company_id" in values:
        require(db, Company, values["company_id"])
    if "source_id" in values:
        source = require(db, Source, values["source_id"])
    if "url" in values:
        values["host"] = urlsplit(values["url"]).hostname
    if model is CareerSite and values["host"] != source.host:
        raise HTTPException(422, "Career site must match its source host")
    if model is Job:
        values["apply_host"] = urlsplit(values["apply_url"]).hostname
    if key is None:
        row = model(**values)
        db.add(row)
    else:
        row = require(db, model, key)
        if model is Permission and row.source_id != data.source_id:
            raise HTTPException(409, "Permissions cannot be transferred to another source")
        if model is Source and (row.url != data.url or row.kind != data.kind):
            if (row.permission or db.scalar(select(Job.id).filter_by(source_id=key))
                    or db.scalar(select(CareerSite.id).filter_by(source_id=key))
                    or db.scalar(select(Scan.id).filter_by(source_id=key))):
                raise HTTPException(409, "Create a new source for a different URL or kind once linked")
        if model is Job:
            reset_review(db, row)
        for field, value in values.items():
            setattr(row, field, value)
    db.commit()
    return row


def resource(path, model, schema, search_field=None, *, editable=True):
    """Register typed list/detail/create endpoints and optional replacement/removal."""
    route = "/" + path

    @router.get(route, name="List " + path)
    def index(db: DB, pages: Pages, q: Search = ""):
        query = select(model).order_by(model.id.desc())
        if q.strip() and search_field is not None:
            query = query.where(search_field.icontains(q.strip(), autoescape=True))
        return paginate(db, query, pages)

    @router.get(route + "/{key}", name="Get " + path)
    def detail(key: RecordId, db: DB):
        return require(db, model, key)

    if schema is not None:
        @router.post(route, status_code=201, name="Create " + path)
        def create(data: schema, db: DB):
            return save(db, model, data)

    if editable:
        @router.put(route + "/{key}", name="Replace " + path)
        def replace(key: RecordId, data: schema, db: DB):
            return save(db, model, data, key)

    if editable or model is Message:
        @router.delete(route + "/{key}", status_code=204, name="Remove " + path)
        def remove(key: RecordId, db: DB):
            row = require(db, model, key)
            if model is Source and row.permission:
                raise HTTPException(409, "Remove the linked permission first")
            db.delete(row)
            db.commit()


resource("companies", Company, CompanyIn, Company.name)
resource("sources", Source, SourceIn, Source.name)
resource("permissions", Permission, PermissionIn, Permission.notes)
resource("career-sites", CareerSite, CareerIn, CareerSite.url)
resource("blocks", Block, BlockIn, Block.host)
resource("scans", Scan, ScanIn, editable=False)
resource("messages", Message, None, Message.email, editable=False)


@router.get("/jobs")
def jobs(db: DB, pages: Pages, state: State | None = None, q: Search = ""):
    query = select(Job).order_by(Job.id.desc())
    if state:
        query = query.where(Job.state == state)
    if q.strip():
        query = query.where(Job.title.icontains(q.strip(), autoescape=True))
    return paginate(db, query, pages)


@router.get("/jobs/{key}")
def get_job(key: RecordId, db: DB):
    return require(db, Job, key)


@router.post("/jobs", status_code=201)
def add_job(data: JobIn, db: DB):
    return save(db, Job, data)


@router.put("/jobs/{key}")
def edit_job(key: RecordId, data: JobIn, db: DB):
    return save(db, Job, data, key)


TRANSITIONS = {
    "verify": ({"pending"}, "verified"),
    "reject": ({"pending", "verified", "queued"}, "rejected"),
    "enqueue": ({"verified"}, "queued"),
    "publish": ({"queued"}, "published"),
    "archive": ({"published", "queued", "pending", "verified", "rejected"}, "archived"),
    "reopen": ({"archived", "rejected", "published", "queued", "verified"}, "pending"),
}


@router.post("/jobs/{key}/{action}")
def transition(key: RecordId, action: Literal["verify", "reject", "enqueue", "publish", "archive", "reopen"],
               db: DB, payload: Input):
    """Submit an empty JSON object to request a manual state transition."""
    job = require(db, Job, key)
    allowed, target = TRANSITIONS[action]
    if job.state not in allowed:
        raise HTTPException(409, f"Cannot {action} a {job.state} job")
    if action in ("verify", "enqueue", "publish"):
        if not db.scalar(select(Job.id).where(Job.id == key, eligible())):
            raise HTTPException(409, "Check source activation, collection and reuse evidence, blocks and deadline")
    if action == "verify":
        job.verified_at = now()
    if action == "enqueue":
        db.add(QueueItem(job_id=key))
    if action == "publish":
        if not require(db, AppSettings, 1).publishing_enabled:
            raise HTTPException(409, "Publishing is paused in settings")
        job.published_at = now()
    if job.state == "queued":
        db.execute(delete(QueueItem).where(QueueItem.job_id == key))
    if action == "reopen":
        job.verified_at = job.published_at = None
    job.state = target
    db.commit()
    return job


@router.get("/publishing-queue")
def queue(db: DB, pages: Pages):
    query = select(QueueItem).options(joinedload(QueueItem.job)).order_by(QueueItem.created_at)
    return paginate(db, query, pages, lambda item: {"job": item.job, "queued_at": item.created_at})


@router.get("/sources/{key}/policy")
def policy(key: RecordId, db: DB):
    source = require(db, Source, key)
    clear = db.scalar(select(unblocked(literal(source.host))))
    has_evidence = db.scalar(select(documented()).select_from(Source).where(Source.id == key))
    return {"enabled": source.enabled, "blocked": not clear, "documented": has_evidence,
            "automation_enabled": False}


@router.get("/stats")
def stats(db: DB):
    queries = {"companies": select(Company), "jobs": select(Job), "sources": select(Source),
               "career_sites": select(CareerSite), "blocked": select(Block), "scans": select(Scan),
               "pending": select(Job).where(Job.state == "pending"), "queued": select(QueueItem),
               "published": select(Job).where(visible()), "messages": select(Message)}
    return {key: count(db, query) for key, query in queries.items()}


@router.get("/settings")
def settings(db: DB):
    return require(db, AppSettings, 1)


@router.put("/settings")
def update(data: SettingsIn, db: DB):
    return save(db, AppSettings, data, 1)

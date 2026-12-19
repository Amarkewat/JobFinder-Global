from typing import Literal
from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, func, literal, select
from sqlalchemy.orm import joinedload

from .review import SCAM, duplicate, log, summarize
from .common import DB, Pages, Search, count, paginate, require
from .database import now
from .discovery.india_geo import infer_indian_location, normalize_indian_state
from .extraction.normalizer import canonicalize_url, compute_content_hash, compute_dedup_fingerprint
from .extraction.summary import generate_job_summary
from .models import (
    AppSettings,
    Block,
    CareerSite,
    Company,
    Job,
    JobSourceReference,
    Message,
    Permission,
    QueueItem,
    Scan,
    ScanExtractedJob,
    ScanJob,
    ScheduledTask,
    Source,
)
from .safety import documented, eligible, unblocked, visible
from .schemas import (
    BlockIn,
    CareerIn,
    CompanyIn,
    Input,
    JobIn,
    PermissionIn,
    RecordId,
    ScanIn,
    SettingsIn,
    SourceIn,
    State,
)

router = APIRouter(prefix="/api/v1/admin", tags=["Local administration"])


def reset_review(db, job):
    db.execute(delete(QueueItem).where(QueueItem.job_id == job.id))
    log(db, "job", job.id, "edit", job.state, "pending", previous_title=job.title)
    job.last_checked_at = None
    job.state = "pending"
    job.verified_at = job.published_at = None


def save(db, model, data, key=None):
    values = data.model_dump()
    company = None
    source = None
    if "company_id" in values:
        company = require(db, Company, values["company_id"])
    if "source_id" in values:
        source = require(db, Source, values["source_id"])
    if "url" in values:
        values["host"] = urlsplit(values["url"]).hostname

    if model is Company:
        if values.get("country") == "IN" and values.get("state"):
            values["state"] = normalize_indian_state(values["state"])
        if values.get("website"):
            values["official_domain"] = urlsplit(values["website"]).hostname
            if values.get("website_status") is None:
                values["website_status"] = "candidate"
        else:
            values["official_domain"] = None
            if values.get("website_status") is None:
                values["website_status"] = "unknown"
        if values.get("verification_confidence") is None:
            values.pop("verification_confidence", None)

    if model is Source:
        for opt in ("status", "permitted_method", "priority", "scan_frequency_minutes"):
            if values.get(opt) is None:
                values.pop(opt, None)

    if model is CareerSite and values["host"] != source.host:
        raise HTTPException(422, "Career site must match its source host")

    if model is Job:
        values["apply_host"] = urlsplit(values["apply_url"]).hostname
        values["canonical_apply_url"] = canonicalize_url(values["apply_url"])
        if values.get("country") == "IN" and (not values.get("location_city") or not values.get("location_state")):
            inf_city, inf_state = infer_indian_location(values.get("location"))
            values["location_city"] = values.get("location_city") or inf_city
            values["location_state"] = normalize_indian_state(values.get("location_state")) or inf_state
        values["dedup_fingerprint"] = compute_dedup_fingerprint(
            company.name if company else "", values["title"], values["location"]
        )
        values["content_hash"] = compute_content_hash(values["title"], values["description"])
        values["generated_summary"] = generate_job_summary(
            title=values["title"],
            company_name=company.name if company else "",
            location=values["location"],
            country=values["country"],
            work_mode=values["work_mode"],
            employment_type=values["employment_type"],
            apply_url=values["apply_url"],
            source_name=source.name if source else "",
            source_url=values.get("source_url") or (source.url if source else None),
            location_city=values.get("location_city"),
            location_state=values.get("location_state"),
            is_fresher=bool(values.get("is_fresher")),
            qualification=values.get("qualification"),
            graduation_batch=values.get("graduation_batch"),
            skills=values.get("skills"),
            experience_text=values.get("experience_text"),
            salary_text=values.get("salary_text"),
            salary_min=values.get("salary_min"),
            salary_max=values.get("salary_max"),
            salary_currency=values.get("salary_currency"),
            vacancy_count=values.get("vacancy_count"),
            deadline=values.get("deadline"),
        )

    if model is AppSettings:
        for opt in ("auto_publish", "freshness_days", "automation_enabled", "emergency_stop", "http_worker_limit", "browser_worker_limit"):
            if values.get(opt) is None:
                values.pop(opt, None)

    if key is None:
        row = model(**values)
        db.add(row)
    else:
        row = require(db, model, key)
        if model is Permission and row.source_id != data.source_id:
            raise HTTPException(409, "Permissions cannot be transferred to another source")
        if model is Source and (row.url != data.url or row.kind != data.kind):
            if (
                row.permission
                or db.scalar(select(Job.id).filter_by(source_id=key))
                or db.scalar(select(CareerSite.id).filter_by(source_id=key))
                or db.scalar(select(Scan.id).filter_by(source_id=key))
            ):
                raise HTTPException(409, "Create a new source for a different URL or kind once linked")
        if model is Company:
            if row.name != data.name or row.website != data.website:
                values.update(website_status="candidate" if data.website else "unknown", last_verified_at=None,
                              verification_evidence=None, verification_confidence=0, company_status="discovered")
            else:
                for k in ("website_status","verification_confidence","verification_evidence","company_status","discovery_source"):
                    if k not in data.model_fields_set:
                        values.pop(k, None)
        if model is Job:
            reset_review(db, row)
        for field, value in values.items():
            setattr(row, field, value)
    db.commit()
    return row


def resource(path, model, schema, search_field=None, *, editable=True, register_list=True):
    """Register typed list/detail/create endpoints and optional replacement/removal."""
    route = "/" + path

    if register_list:
        @router.get(route, name="List " + path)
        def index(db: DB, pages: Pages, q: Search = ""):
            query = select(model).order_by(model.id.desc())
            if model is CareerSite:
                query = query.where(CareerSite.discovery_method != "rejected")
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


resource("companies", Company, CompanyIn, Company.name, register_list=False)
resource("sources", Source, SourceIn, Source.name, register_list=False)
resource("permissions", Permission, PermissionIn, Permission.notes)
resource("career-sites", CareerSite, CareerIn, CareerSite.url)
resource("blocks", Block, BlockIn, Block.host)
resource("scans", Scan, ScanIn, editable=False, register_list=False)
resource("messages", Message, None, Message.email, editable=False)


@router.get("/companies", name="List companies")
def list_companies(
    db: DB,
    pages: Pages,
    q: Search = "",
    country: str = "",
    state: Search = "",
    industry: str = "",
    company_status: str = "",
    website_status: str = "",
):
    query = select(Company).order_by(Company.id.desc())
    if q.strip():
        query = query.where(Company.name.icontains(q.strip(), autoescape=True))
    if country.strip():
        query = query.where(Company.country == country.strip().upper())
    if state.strip():
        query = query.where(Company.state.icontains(state.strip(), autoescape=True))
    if industry.strip():
        query = query.where(Company.industry == industry.strip())
    if company_status.strip():
        query = query.where(Company.company_status == company_status.strip())
    if website_status.strip():
        query = query.where(Company.website_status == website_status.strip())
    return paginate(db, query, pages)


@router.get("/sources", name="List sources")
def list_sources(
    db: DB,
    pages: Pages,
    q: Search = "",
    category_group: str = "",
    status: str = "",
    enabled: bool | None = None,
):
    query = select(Source).order_by(Source.id.desc())
    if q.strip():
        query = query.where(Source.name.icontains(q.strip(), autoescape=True))
    if category_group.strip():
        query = query.where(Source.category_group == category_group.strip())
    if status.strip():
        query = query.where(Source.status == status.strip())
    if enabled is not None:
        query = query.where(Source.enabled == enabled)
    return paginate(db, query, pages)


@router.get("/scans", name="List scans")
def list_scans(db: DB, pages: Pages, result: str = ""):
    query = select(Scan).order_by(Scan.id.desc())
    if result.strip():
        query = query.where(Scan.result == result.strip())
    return paginate(db, query, pages)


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
    "unpublish": ({"published"}, "verified"),
    "rollback": ({"published"}, "queued"),
    "verify": ({"pending"}, "verified"),
    "reject": ({"pending", "verified", "queued"}, "rejected"),
    "enqueue": ({"verified"}, "queued"),
    "publish": ({"queued"}, "published"),
    "archive": ({"published", "queued", "pending", "verified", "rejected"}, "archived"),
    "reopen": ({"archived", "expired", "rejected", "published", "queued", "verified"}, "pending"),
}


@router.post("/jobs/{key}/{action}")
def transition(
    key: RecordId,
    action: Literal["verify", "reject", "enqueue", "publish", "archive", "reopen", "unpublish", "rollback"],
    db: DB,
    payload: Input,
):
    """Submit an empty JSON object to request a manual state transition."""
    job = require(db, Job, key)
    allowed, target = TRANSITIONS[action]
    if job.state not in allowed:
        raise HTTPException(409, f"Cannot {action} a {job.state} job")
    if action == "unpublish":
        job.published_at = None
    if action in ("verify", "enqueue", "publish"):
        if SCAM.search(job.title + " " + job.description) or duplicate(db, job):
            raise HTTPException(409, "Resolve the scam warning or duplicate before approval")
        if action == "publish" and require(db, AppSettings, 1).emergency_stop:
            raise HTTPException(409, "Emergency stop is active")
        if not db.scalar(select(Job.id).where(Job.id == key, eligible())):
            raise HTTPException(409, "Check source activation, collection and reuse evidence, blocks and deadline")
    if action == "verify":
        job.verified_at = now()
        job.generated_summary = summarize(job)
    if action in ("enqueue", "rollback"):
        job.published_at = None
        db.add(QueueItem(job_id=key))
    if action == "publish":
        if not require(db, AppSettings, 1).publishing_enabled:
            raise HTTPException(409, "Publishing is paused in settings")
        job.published_at = now()
        if job.company.company_status != "actively_hiring":
            job.company.company_status = "actively_hiring"
    if job.state == "queued":
        db.execute(delete(QueueItem).where(QueueItem.job_id == key))
    if action == "reopen":
        job.verified_at = job.published_at = None
    log(db, "job", job.id, action, job.state, target, source_id=job.source_id)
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
    app_settings = require(db, AppSettings, 1)
    clear = db.scalar(select(unblocked(literal(source.host))))
    has_evidence = db.scalar(select(documented()).select_from(Source).where(Source.id == key))
    perm = source.permission
    return {
        "enabled": source.enabled,
        "blocked": not clear,
        "documented": has_evidence,
        "automation_enabled": bool(
            app_settings.automation_enabled
            and not app_settings.emergency_stop
            and source.enabled
            and clear
            and perm is not None
            and perm.collection_allowed
        ),
        "storage_allowed": bool(perm.storage_allowed) if perm else False,
        "republication_allowed": bool(perm.republication_allowed) if perm else False,
        "commercial_reuse_allowed": bool(perm.commercial_reuse_allowed) if perm else False,
        "robots_status": perm.robots_status if perm else "unchecked",
        "rate_limit_rpm": perm.rate_limit_rpm if perm else 10,
        "status": source.status,
        "permitted_method": source.permitted_method,
    }


@router.get("/stats")
def stats(db: DB):
    settings_row = require(db, AppSettings, 1)
    queries = {
        "companies": select(Company),
        "jobs": select(Job),
        "sources": select(Source),
        "career_sites": select(CareerSite).where(CareerSite.discovery_method != "rejected"),
        "blocked": select(Block),
        "scans": select(Scan),
        "pending": select(Job).where(Job.state == "pending"),
        "queued": select(QueueItem),
        "published": select(Job).where(visible()),
        "messages": select(Message),
        "discovered_companies": select(Company).where(Company.company_status == "discovered"),
        "verified_companies": select(Company).where(Company.company_status == "verified"),
        "actively_hiring_companies": select(Company).where(Company.company_status == "actively_hiring"),
        "candidate_sources": select(Source).where(Source.status == "candidate"),
        "approved_sources": select(Source).where(Source.enabled),
        "scan_jobs": select(ScanJob),
        "extracted_jobs": select(ScanExtractedJob),
        "scheduled_tasks": select(ScheduledTask),
    }
    result = {key: count(db, query) for key, query in queries.items()}
    dup_jobs = db.scalar(
        select(func.count()).select_from(
            select(JobSourceReference.job_id)
            .group_by(JobSourceReference.job_id)
            .having(func.count(JobSourceReference.id) > 1)
            .subquery()
        )
    ) or 0
    result["duplicates_tracked"] = dup_jobs
    result["automation_enabled"] = bool(settings_row.automation_enabled)
    result["emergency_stop"] = bool(settings_row.emergency_stop)
    return result


@router.get("/settings")
def settings(db: DB):
    return require(db, AppSettings, 1)


@router.put("/settings")
def update(data: SettingsIn, db: DB):
    return save(db, AppSettings, data, 1)

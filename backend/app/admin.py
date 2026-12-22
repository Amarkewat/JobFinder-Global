from typing import Literal
from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException
from pydantic import Field
from sqlalchemy import delete, func, literal, or_, select
from sqlalchemy.orm import joinedload

from .review import (
    checks,
    log,
    official_target,
    summarize,
    sync_company_hiring_status,
)
from .common import DB, Pages, Search, count, paginate, require
from .database import now
from .discovery.india_geo import infer_indian_location, normalize_indian_state
from .extraction.normalizer import (
    UNKNOWN_COUNTRY,
    canonicalize_url,
    compute_content_hash,
    compute_dedup_fingerprint,
    has_suspicious_qualification,
)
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
from .safety import (
    approved_source,
    authorized_source,
    classify_evidence_quality,
    documented,
    is_robots_evidence_url,
    local_collection_ready,
    local_display_permitted,
    local_eligible,
    local_visible,
    source_operational,
    unblocked,
    visible,
)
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


class TransitionIn(Input):
    reason: str | None = Field(default=None, max_length=500)


class ReasonIn(Input):
    reason: str = Field(min_length=3, max_length=500)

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
        existing = require(db, Company, key) if key else None
        if values.get("website_status") == "verified" and (not existing or existing.website_status != "verified"):
            raise HTTPException(409, "Verify the website through the identity review first")
        if values.get("company_status") in ("verified", "actively_hiring") and (
            not existing or existing.company_status != values["company_status"]
        ):
            raise HTTPException(409, "Employer status must come from identity or vacancy review")
        if existing and existing.last_verified_at and data.verification_evidence != existing.verification_evidence:
            values.pop("verification_evidence", None)
        if existing and existing.company_status == "quarantined" and data.company_status != "quarantined":
            raise HTTPException(409, "Restore the quarantined employer through review first")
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
        previous = require(db, Source, key) if key else None
        if values["enabled"] and (not previous or not previous.enabled):
            raise HTTPException(409, "Save disabled, then enable through the audited permission check")
        if data.status == "approved" and (not previous or previous.status != "approved"):
            raise HTTPException(409, "Approval requires the audited permission check")
        if previous and previous.status in ("restricted", "blocked") and data.status not in (None, previous.status):
            raise HTTPException(409, "Restricted sources require a new source review")
        for opt in ("status", "permitted_method", "priority", "scan_frequency_minutes"):
            if values.get(opt) is None:
                values.pop(opt, None)

    if model is Permission:
        if is_robots_evidence_url(values.get("evidence_url")):
            if values.get("commercial_reuse_allowed") or values.get("republication_allowed"):
                raise HTTPException(
                    422,
                    "robots.txt alone never grants republication or commercial reuse rights; provide terms or explicit evidence URL",
                )
            values["evidence_quality"] = "robots_only"
        else:
            values["evidence_quality"] = data.evidence_quality or classify_evidence_quality(
                values.get("evidence_url"),
                source_kind=source.kind if source else "third_party",
                terms_summary=values.get("terms_summary"),
                explicit=values.get("evidence_quality"),
            )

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
            required_qualification=values.get("required_qualification"),
            preferred_qualification=values.get("preferred_qualification"),
            remote_scope=values.get("remote_scope"),
            eligibility_countries=values.get("eligibility_countries"),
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
        if model is Permission and row.revoked_at and not data.revoked_at:
            values.update(revoked_at=row.revoked_at, revocation_reason=row.revocation_reason)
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
        if model is CareerSite and any(getattr(row, field) != values[field] for field in
                                       ("company_id", "source_id", "url", "page_type", "ats_provider")):
            values.update(verification_status="candidate", last_verified_at=None, employer_relationship=None,
                          board_identifier=None, evidence=None, enabled=False)
        if model is Job:
            reset_review(db, row)
        for field, value in values.items():
            setattr(row, field, value)
    if model is Permission and source.enabled and not db.scalar(
        select(Source.id).where(Source.id == source.id, source_operational())
    ):
        source.enabled = False
        log(db, "source", source.id, "disable", "enabled", "disabled", reason="Permission no longer valid")
    if model is Source and row.enabled and not db.scalar(select(Source.id).where(Source.id == key, source_operational())):
        raise HTTPException(409, "Source needs a current grant and verified endpoint or local API license")
    db.commit()
    if model is Permission and source is not None:
        log(
            db,
            "source",
            source.id,
            "permission_save",
            None,
            values.get("evidence_quality", "unverified"),
            evidence_url=values.get("evidence_url"),
            commercial=bool(values.get("commercial_reuse_allowed")),
        )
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
resource("career-sites", CareerSite, CareerIn, CareerSite.url, register_list=False)
resource("blocks", Block, BlockIn, Block.host)
resource("scans", Scan, ScanIn, editable=False, register_list=False)
resource("messages", Message, None, Message.email, editable=False)


@router.get("/career-sites", name="List career sites")
def list_career_sites(
    db: DB,
    pages: Pages,
    q: Search = "",
    ats_provider: str = "",
    verification_status: str = "",
    company_id: RecordId | None = None,
):
    query = select(CareerSite).order_by(CareerSite.id.desc())
    if q.strip():
        query = query.where(CareerSite.url.icontains(q.strip(), autoescape=True))
    if ats_provider.strip():
        query = query.where(CareerSite.ats_provider == ats_provider.strip())
    if verification_status.strip():
        query = query.where(CareerSite.verification_status == verification_status.strip())
    if company_id is not None:
        query = query.where(CareerSite.company_id == company_id)
    return paginate(db, query, pages)


@router.get("/companies", name="List companies")
def list_companies(
    db: DB,
    pages: Pages,
    q: Search = "",
    country: str = "",
    state: Search = "",
    city: Search = "",
    industry: str = "",
    company_status: str = "",
    website_status: str = "",
    priority_tier: str = "",
    min_priority: float | None = None,
    failed_only: bool | None = None,
    sort: Literal["id_desc", "priority_desc"] = "id_desc",
):
    query = select(Company)
    query = query.order_by(
        Company.priority_score.desc(), Company.id.desc()
    ) if sort == "priority_desc" else query.order_by(Company.id.desc())
    if q.strip():
        term = q.strip()
        query = query.where(
            or_(
                Company.name.icontains(term, autoescape=True),
                Company.official_domain.icontains(term, autoescape=True),
                Company.registration_id.icontains(term, autoescape=True),
            )
        )
    if country.strip():
        query = query.where(Company.country == country.strip().upper())
    if state.strip():
        query = query.where(Company.state.icontains(state.strip(), autoescape=True))
    if city.strip():
        query = query.where(Company.city.icontains(city.strip(), autoescape=True))
    if industry.strip():
        query = query.where(Company.industry == industry.strip())
    if company_status.strip():
        query = query.where(Company.company_status == company_status.strip())
    if website_status.strip():
        query = query.where(Company.website_status == website_status.strip())
    if priority_tier.strip():
        query = query.where(Company.priority_tier == priority_tier.strip().upper())
    if min_priority is not None:
        query = query.where(Company.priority_score >= min_priority)
    if failed_only is True:
        query = query.where(
            or_(
                Company.last_discovery_error.is_not(None),
                Company.website_status.in_(("unreachable", "invalid", "rejected", "suspicious", "inactive")),
            )
        )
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


def _job_quality_summary(db, job: Job) -> dict:
    findings = checks(db, job)
    perm = job.source.permission if job.source else None
    missing_emp = not official_target(db, job)
    missing_perm = not db.scalar(select(Source.id).where(Source.id == job.source_id, approved_source()))
    settings = require(db, AppSettings, 1)
    unknown_loc = job.country == UNKNOWN_COUNTRY or job.location.strip().lower() in ("", "unknown", "not specified", "n/a")
    invalid_qual = has_suspicious_qualification(job.qualification)
    perm_warning = None
    if perm is None:
        perm_warning = "No permission record exists for this source"
    elif perm.revoked_at is not None:
        perm_warning = f"Permission revoked ({perm.revocation_reason or 'revoked'})"
    elif perm.expires_on and perm.expires_on < now().date():
        perm_warning = f"Permission expired on {perm.expires_on}"
    elif perm.evidence_quality == "robots_only" or is_robots_evidence_url(perm.evidence_url):
        perm_warning = "robots.txt alone does not grant republication or commercial reuse rights"
    elif not perm.commercial_reuse_allowed:
        perm_warning = "Commercial reuse is not authorized"
    local_ok = bool(db.scalar(select(Job.id).where(Job.id == job.id, local_eligible())))
    return {
        "publication_eligible": bool(not findings and job.verified_at and job.state in ("verified", "queued")
                                     and settings.publishing_enabled and not settings.emergency_stop),
        "local_eligible": local_ok,
        "visibility_scope": job.visibility_scope,
        "local_searchable": bool(db.scalar(select(Job.id).where(Job.id == job.id, local_visible()))),
        "manual_gates_clear": not findings and not settings.emergency_stop
                              and job.state in ("pending", "verified", "queued"),
        "blockers": findings,
        "missing_employer_evidence": missing_emp,
        "missing_permission": missing_perm,
        "unknown_location": unknown_loc,
        "invalid_qualification": invalid_qual,
        "source_permission_warning": perm_warning,
        "local_display_allowed": bool(perm.local_display_allowed) if perm else False,
        "commercial_reuse_allowed": bool(perm.commercial_reuse_allowed) if perm else False,
        "source_evidence_quality": perm.evidence_quality if perm else "none",
        "source_name": job.source.name if job.source else None,
        "company_name": job.company.name if job.company else None,
        "company_website_status": job.company.website_status if job.company else "unknown",
        "company_status": job.company.company_status if job.company else "discovered",
    }


def _serialize_admin_job(db, job: Job) -> dict:
    data = {col.name: getattr(job, col.name) for col in Job.__table__.columns}
    data["quality"] = _job_quality_summary(db, job)
    return data


@router.get("/jobs")
def jobs(
    db: DB,
    pages: Pages,
    state: State | None = None,
    q: Search = "",
    missing_employer: bool | None = None,
    missing_permission: bool | None = None,
    unknown_location: bool | None = None,
    invalid_qualification: bool | None = None,
):
    query = select(Job).join(Company).join(Source).options(
        joinedload(Job.company), joinedload(Job.source).joinedload(Source.permission)
    ).order_by(Job.id.desc())
    if state:
        query = query.where(Job.state == state)
    if q.strip():
        query = query.where(Job.title.icontains(q.strip(), autoescape=True))
    if missing_employer is True:
        query = query.where(
            or_(
                Company.website_status != "verified",
                Company.official_domain.is_(None),
                Job.apply_host != Company.official_domain,
            )
        )
    if missing_permission is True:
        query = query.where(~Job.source.has(approved_source()))
    if unknown_location is True:
        query = query.where(
            or_(
                Job.country == UNKNOWN_COUNTRY,
                func.lower(Job.location).in_(("", "unknown", "not specified", "n/a")),
            )
        )
    if invalid_qualification is True:
        query = query.where(
            Job.qualification.is_not(None),
            or_(
                func.lower(Job.qualification).in_(("be", "be.", "iti", "be, iti", "iti, be", "be., iti, be", "me", "me.", "n/a", "unknown", "not specified")),
                func.lower(Job.qualification).like("%, iti%"),
                func.lower(Job.qualification).like("iti, %"),
                func.lower(Job.qualification).like("be, %"),
                func.lower(Job.qualification).like("%, be%"),
                func.lower(Job.qualification).like("%, me%"),
                func.lower(Job.qualification).like("me, %"),
            ),
        )
    return paginate(db, query, pages, lambda row: _serialize_admin_job(db, row))


@router.get("/jobs/{key}")
def get_job(key: RecordId, db: DB):
    row = db.scalar(
        select(Job)
        .options(joinedload(Job.company), joinedload(Job.source).joinedload(Source.permission))
        .where(Job.id == key)
    )
    if row is None:
        raise HTTPException(404, "Record not found")
    return _serialize_admin_job(db, row)


@router.post("/jobs", status_code=201)
def add_job(data: JobIn, db: DB):
    return save(db, Job, data)


@router.put("/jobs/{key}")
def edit_job(key: RecordId, data: JobIn, db: DB):
    if require(db, Job, key).notice:
        raise HTTPException(409, "Submit a verified recruitment amendment instead")
    return save(db, Job, data, key)


TRANSITIONS = {
    "unpublish": ({"published"}, "verified"),
    "rollback": ({"published"}, "queued"),
    "verify": ({"pending"}, "verified"),
    "quarantine": ({"pending", "verified", "queued", "published", "expired"}, "quarantined"),
    "reject": ({"pending", "verified", "queued", "quarantined"}, "rejected"),
    "enqueue": ({"verified"}, "queued"),
    "publish": ({"queued"}, "published"),
    "archive": ({"published", "queued", "pending", "verified", "quarantined", "rejected", "expired"}, "archived"),
    "reopen": ({"archived", "expired", "rejected", "published", "queued", "verified", "quarantined"}, "pending"),
}


def enforce_manual_gates(db, job: Job, action: str) -> None:
    """Prevent manual admin actions from bypassing mandatory safety, integrity, and permission gates."""
    app_settings = require(db, AppSettings, 1)
    if app_settings.emergency_stop:
        raise HTTPException(409, "Emergency stop is active")
    findings = checks(db, job)
    if findings:
        raise HTTPException(409, "Resolve review findings before approval: " + ", ".join(findings))
    if action in ("enqueue", "publish") and not job.verified_at:
        raise HTTPException(409, "A verified vacancy is required")
    if action == "publish" and not app_settings.publishing_enabled:
        raise HTTPException(409, "Publishing is paused in settings")


@router.post("/jobs/{key}/{action}")
def transition(
    key: RecordId,
    action: Literal["verify", "quarantine", "reject", "enqueue", "publish", "archive", "reopen", "unpublish", "rollback"],
    db: DB,
    payload: TransitionIn,
):
    """Submit an optional reason in JSON body to request a manual state transition."""
    job = require(db, Job, key)
    if job.notice and action in ("enqueue", "publish", "verify", "reopen"):
        raise HTTPException(409, "Use the private recruitment review queue")
    allowed, target = TRANSITIONS[action]
    if job.state not in allowed:
        raise HTTPException(409, f"Cannot {action} a {job.state} job")
    if action == "unpublish":
        job.published_at = None
    if action in ("verify", "enqueue", "publish"):
        enforce_manual_gates(db, job, action)
    if action == "quarantine":
        job.published_at = job.verified_at = job.local_published_at = None
        job.quarantine_reason = payload.reason or "Manual quarantine by operator"
    if action == "reject":
        job.published_at = job.verified_at = job.local_published_at = None
        job.rejection_code = job.rejection_code or "OPERATOR_REJECTED"
        job.rejection_reason = payload.reason or "Rejected by operator review"
    if action == "verify":
        job.verified_at = now()
        job.generated_summary = summarize(job)
    if action in ("enqueue", "rollback"):
        job.published_at = None
        db.add(QueueItem(job_id=key))
    if action == "publish":
        job.published_at = now()
        job.visibility_scope = "public_export"
        if job.company.company_status != "actively_hiring":
            job.company.company_status = "actively_hiring"
    if job.state == "queued":
        db.execute(delete(QueueItem).where(QueueItem.job_id == key))
    if action == "reopen":
        job.verified_at = job.published_at = job.local_published_at = None
        job.quarantine_reason = None
        job.rejection_code = None
        job.rejection_reason = None
    prev_state = job.state
    job.state = target
    log(db, "job", job.id, action, prev_state, target, source_id=job.source_id, reason=payload.reason)
    if job.company and target != "published":
        sync_company_hiring_status(db, job.company)
    db.commit()
    return _serialize_admin_job(db, job)


@router.post("/companies/{key}/quarantine")
def quarantine_company(key: RecordId, data: ReasonIn, db: DB):
    company = require(db, Company, key)
    before = company.company_status
    company.company_status = "quarantined"
    company.quarantine_reason = data.reason
    log(db, "company", key, "quarantine", before, "quarantined", reason=data.reason)
    db.commit()
    return company


@router.post("/companies/{key}/restore")
def restore_company(key: RecordId, data: ReasonIn, db: DB):
    company = require(db, Company, key)
    if company.company_status != "quarantined":
        raise HTTPException(409, "Company is not quarantined")
    before = company.company_status
    target = "verified" if company.website_status == "verified" else "discovered"
    company.company_status = target
    company.quarantine_reason = None
    log(db, "company", key, "restore", before, target, reason=data.reason)
    db.commit()
    return company


@router.post("/permissions/{key}/revoke")
def revoke_permission(key: RecordId, data: ReasonIn, db: DB):
    perm = require(db, Permission, key)
    perm.revoked_at = now()
    perm.revocation_reason = data.reason
    perm.collection_allowed = False
    perm.storage_allowed = False
    perm.reuse_allowed = False
    perm.republication_allowed = False
    perm.commercial_reuse_allowed = False
    if perm.source and perm.source.enabled:
        perm.source.enabled = False
    log(db, "source", perm.source_id, "revoke_permission", "active", "revoked", reason=data.reason, permission_id=perm.id)
    db.commit()
    return perm


@router.post("/permissions/{key}/restore")
def restore_permission(key: RecordId, data: TransitionIn, db: DB):
    perm = require(db, Permission, key)
    if is_robots_evidence_url(perm.evidence_url) or perm.evidence_quality in ("robots_only", "unverified"):
        raise HTTPException(409, "Update non-robots permission evidence URL and quality before restoring")
    perm.revoked_at = None
    perm.revocation_reason = None
    log(db, "source", perm.source_id, "restore_permission", "revoked", "active", reason=data.reason, permission_id=perm.id)
    db.commit()
    return perm


@router.post("/jobs/{key}/activate-local")
def activate_local_job(key: RecordId, db: DB, payload: TransitionIn | None = None):
    """Activate an eligible vacancy exclusively for localhost search under private local display rights."""
    from .discovery.job_importer import try_activate_local_job

    app_settings = require(db, AppSettings, 1)
    if app_settings.emergency_stop:
        raise HTTPException(409, "Emergency stop is active")
    job = require(db, Job, key)
    if job.state in ("quarantined", "rejected", "archived"):
        raise HTTPException(409, f"Cannot locally activate a {job.state} job")
    if not try_activate_local_job(db, job, actor="activate_local"):
        raise HTTPException(409, "Job does not satisfy source local display rights, freshness, or safety requirements")
    db.commit()
    return _serialize_admin_job(db, job)


@router.post("/jobs/{key}/deactivate-local")
def deactivate_local_job(key: RecordId, db: DB, payload: TransitionIn | None = None):
    """Remove a vacancy from local private search and return it to pending."""
    job = require(db, Job, key)
    before = job.state
    job.local_published_at = None
    job.verified_at = None
    job.state = "pending"
    log(db, "job", job.id, "deactivate_local", before, "pending", reason=payload.reason if payload else None)
    db.commit()
    return _serialize_admin_job(db, job)


@router.get("/publishing-queue")
def queue(db: DB, pages: Pages):
    query = select(QueueItem).options(joinedload(QueueItem.job)).order_by(QueueItem.created_at)
    return paginate(db, query, pages, lambda item: {"job": item.job, "queued_at": item.created_at})


@router.get("/sources/{key}/policy")
def policy(key: RecordId, db: DB):
    source = require(db, Source, key)
    app_settings = require(db, AppSettings, 1)
    clear = db.scalar(select(unblocked(literal(source.host))))
    has_evidence = bool(db.scalar(select(documented()).select_from(Source).where(Source.id == key)))
    perm = source.permission
    return {
        "enabled": source.enabled,
        "blocked": not clear,
        "documented": has_evidence,
        "automation_enabled": bool(
            app_settings.automation_enabled
            and not app_settings.emergency_stop
            and db.scalar(select(Source.id).where(Source.id == key, authorized_source()))
        ),
        "collection_allowed": bool(perm.collection_allowed) if perm else False,
        "storage_allowed": bool(perm.storage_allowed) if perm else False,
        "local_display_allowed": bool(perm.local_display_allowed) if perm else False,
        "reuse_allowed": bool(perm.reuse_allowed) if perm else False,
        "republication_allowed": bool(perm.republication_allowed) if perm else False,
        "commercial_reuse_allowed": bool(perm.commercial_reuse_allowed) if perm else False,
        "local_collection_ready": bool(db.scalar(select(Source.id).where(Source.id == key, local_collection_ready()))),
        "local_display_ready": bool(db.scalar(select(Source.id).where(Source.id == key, local_display_permitted()))),
        "expires_on": perm.expires_on if perm else None,
        "evidence_quality": perm.evidence_quality if perm else "unverified",
        "revoked_at": perm.revoked_at if perm else None,
        "revocation_reason": perm.revocation_reason if perm else None,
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
        "quarantined": select(Job).where(Job.state == "quarantined"),
        "rejected": select(Job).where(Job.state == "rejected"),
        "queued": select(QueueItem),
        "local_searchable": select(Job).where(local_visible()),
        "published": select(Job).where(visible()),
        "messages": select(Message),
        "discovered_companies": select(Company).where(Company.company_status == "discovered"),
        "verified_companies": select(Company).where(Company.company_status == "verified"),
        "actively_hiring_companies": select(Company).where(Company.company_status == "actively_hiring"),
        "quarantined_companies": select(Company).where(Company.company_status == "quarantined"),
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

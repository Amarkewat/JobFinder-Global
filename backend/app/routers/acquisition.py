"""Admin Data Acquisition Center endpoints: dataset registry, seed imports, queues, onboarding & permission drafts."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request, Response
from sqlalchemy import exists, func, select

from ..ats.registry import supported_platform_catalog
from ..common import DB, Pages, paginate, require
from ..database import now
from ..discovery.datasets import ensure_datasets_seeded, probe_dataset_source, seed_dataset_registry
from ..discovery.importer import MAX_UPLOAD_BYTES, detect_format, safe_import_path
from ..discovery.onboarding import (
    EMPLOYER_REQUEST_TEMPLATES,
    build_permission_request_draft,
    evaluate_source_onboarding,
    update_permission_request_status,
)
from ..discovery.seed_importer import (
    SEED_TARGET_FIELDS,
    decide_seed_match,
    execute_seed_import,
    export_seed_report,
    get_website_input_queue_summary,
    preview_seed_import,
    rollback_seed_import_batch,
    submit_manual_website_seed,
)
from ..models import (
    CareerSite,
    Company,
    CompanyImportJob,
    CompanySeedMatch,
    CompanyWebsiteCandidate,
    DatasetSource,
    EmployerPermissionRequest,
    Permission,
    Source,
)
from ..schemas import (
    DatasetSourceIn,
    ImportMappingIn,
    Input,
    ManualSeedSubmitIn,
    PermissionRequestDraftIn,
    PermissionRequestStatusIn,
    RecordId,
    SeedImportExecuteIn,
    SeedMatchDecisionIn,
)
from .discovery import _stream_request_to_file

router = APIRouter(prefix="/api/v1/admin/acquisition", tags=["Data acquisition & onboarding"])


def _ensure_datasets_seeded(db: DB) -> None:
    ensure_datasets_seeded(db)


@router.get("/overview")
def acquisition_overview(db: DB):
    _ensure_datasets_seeded(db)
    queue_counts = get_website_input_queue_summary(db)
    ds_rows = db.scalars(select(DatasetSource)).all()
    elig_counts: dict[str, int] = {}
    for d in ds_rows:
        elig_counts[d.import_eligibility] = elig_counts.get(d.import_eligibility, 0) + 1
    seed_jobs_total = int(db.scalar(select(func.count(CompanyImportJob.id)).where(CompanyImportJob.import_kind == "website_seed")) or 0)
    pending_matches = int(
        db.scalar(
            select(func.count(CompanySeedMatch.id)).where(
                CompanySeedMatch.review_status == "pending",
                CompanySeedMatch.match_category.in_(("possible_match", "conflicting_match")),
            )
        )
        or 0
    )
    perm_reqs = int(db.scalar(select(func.count(EmployerPermissionRequest.id))) or 0)
    return {
        "datasets_total": len(ds_rows),
        "datasets_with_websites": sum(1 for d in ds_rows if d.includes_websites),
        "datasets_eligibility": elig_counts,
        "queue_counts": queue_counts,
        "seed_jobs_total": seed_jobs_total,
        "pending_seed_matches": pending_matches,
        "permission_requests_total": perm_reqs,
        "ats_catalog": supported_platform_catalog(db),
        "seed_target_fields": list(SEED_TARGET_FIELDS),
    }


@router.get("/datasets")
def list_dataset_sources(
    db: DB,
    pages: Pages,
    eligibility: str = "",
    verification_status: str = "",
    includes_websites: bool | None = None,
    q: str = "",
):
    _ensure_datasets_seeded(db)
    stmt = select(DatasetSource).order_by(DatasetSource.id)
    if eligibility.strip():
        stmt = stmt.where(DatasetSource.import_eligibility == eligibility.strip())
    if verification_status.strip():
        stmt = stmt.where(DatasetSource.verification_status == verification_status.strip())
    if includes_websites is not None:
        stmt = stmt.where(DatasetSource.includes_websites.is_(includes_websites))
    if q.strip():
        stmt = stmt.where(DatasetSource.name.icontains(q.strip(), autoescape=True))
    return paginate(db, stmt, (pages[0], pages[1] or 30))


@router.post("/datasets/seed-registry")
def refresh_dataset_registry(db: DB, _: Input | None = None):
    return seed_dataset_registry(db)


@router.post("/datasets", status_code=201)
def create_dataset_source(data: DatasetSourceIn, db: DB):
    row = DatasetSource(
        name=data.name,
        official_url=data.official_url,
        download_url=data.download_url,
        dataset_format=data.dataset_format,
        country=data.country,
        geographic_coverage=data.geographic_coverage,
        industry_coverage=data.industry_coverage,
        estimated_record_count=data.estimated_record_count,
        available_fields_json=json.dumps(data.available_fields),
        includes_websites=data.includes_websites,
        dataset_role=data.dataset_role,
        license_name=data.license_name,
        commercial_reuse_conditions=data.commercial_reuse_conditions,
        attribution_requirements=data.attribution_requirements,
        access_restrictions=data.access_restrictions,
        last_updated_source=data.last_updated_source,
        verification_status=data.verification_status,
        import_eligibility=data.import_eligibility,
        evidence_url=data.evidence_url,
        manual_instructions=data.manual_instructions,
        notes=data.notes,
        last_researched_at=now(),
    )
    db.add(row)
    db.commit()
    return row


@router.post("/datasets/{dataset_id}/probe")
async def probe_dataset(dataset_id: RecordId, db: DB, _: Input | None = None):
    try:
        return await probe_dataset_source(db, dataset_id)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/queue")
def website_input_queue(
    db: DB,
    pages: Pages,
    bucket: Literal[
        "missing_website_seed",
        "ready_for_verification",
        "awaiting_identity_review",
        "awaiting_permission_review",
        "website_verified",
        "website_rejected",
        "website_inactive",
        "temporarily_unavailable",
    ] = "ready_for_verification",
    state: str = "",
    industry: str = "",
    q: str = "",
):
    counts = get_website_input_queue_summary(db)
    ts = now()
    has_cand = exists(
        select(CompanyWebsiteCandidate.id).where(
            CompanyWebsiteCandidate.company_id == Company.id,
            CompanyWebsiteCandidate.verification_status.in_(("candidate", "under_review")),
        )
    )
    awaiting_perm_sub = exists(
        select(CareerSite.id)
        .join(Source, Source.id == CareerSite.source_id)
        .outerjoin(Permission, Permission.source_id == Source.id)
        .where(
            CareerSite.company_id == Company.id,
            CareerSite.discovery_method != "rejected",
            (Source.enabled.is_(False)) | (Permission.id.is_(None)) | (Permission.republication_allowed.is_(False)),
        )
    )
    stmt = select(Company)
    if bucket == "ready_for_verification":
        stmt = stmt.where(
            Company.company_status != "quarantined",
            (Company.website_status == "candidate") | ((Company.website_status == "unknown") & has_cand),
        )
    elif bucket == "missing_website_seed":
        stmt = stmt.where(
            Company.company_status != "quarantined",
            Company.website_status == "unknown",
            Company.website.is_(None),
            ~has_cand,
        )
    elif bucket == "awaiting_identity_review":
        stmt = stmt.where(Company.company_status != "quarantined", Company.website_status == "under_review")
    elif bucket == "awaiting_permission_review":
        stmt = stmt.where(
            Company.company_status != "quarantined",
            Company.website_status == "verified",
            awaiting_perm_sub,
        )
    elif bucket == "website_verified":
        stmt = stmt.where(Company.website_status == "verified")
    elif bucket == "website_rejected":
        stmt = stmt.where(Company.website_status.in_(("rejected", "suspicious", "invalid")))
    elif bucket == "website_inactive":
        stmt = stmt.where(Company.website_status == "inactive")
    elif bucket == "temporarily_unavailable":
        stmt = stmt.where(
            (Company.website_status == "unreachable")
            | (Company.discovery_cooldown_until.is_not(None) & (Company.discovery_cooldown_until > ts))
        )

    if state.strip():
        stmt = stmt.where(Company.state.icontains(state.strip(), autoescape=True))
    if industry.strip():
        stmt = stmt.where(Company.industry == industry.strip())
    if q.strip():
        stmt = stmt.where(Company.name.icontains(q.strip(), autoescape=True))
    stmt = stmt.order_by(Company.priority_score.desc(), Company.id.asc())
    page = paginate(db, stmt, pages)
    page["counts"] = counts
    page["bucket"] = bucket
    return page


@router.post("/companies/{company_id}/manual-seed")
def add_manual_company_seed(company_id: RecordId, data: ManualSeedSubmitIn, db: DB):
    try:
        return submit_manual_website_seed(
            db,
            company_id,
            candidate_url=data.candidate_url,
            evidence_source=data.evidence_source,
            career_url=data.career_url,
            notes=data.notes,
        )
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.post("/seeds/upload", status_code=201)
async def upload_seed_dataset(
    request: Request,
    db: DB,
    filename: str = Query("website_seeds.csv", min_length=1, max_length=180),
):
    dest = safe_import_path(filename)
    size, final_name = await _stream_request_to_file(request, dest, filename)
    if size == 0:
        dest.unlink(missing_ok=True)
        raise HTTPException(422, "Uploaded seed file is empty")
    try:
        fmt = detect_format(final_name)
    except ValueError as exc:
        dest.unlink(missing_ok=True)
        raise HTTPException(422, str(exc)) from exc

    preview = preview_seed_import(db, dest, fmt, limit=100)
    job = CompanyImportJob(
        filename=Path(final_name).name[:255],
        file_format=fmt,
        file_path=str(dest),
        file_size_bytes=min(size, MAX_UPLOAD_BYTES),
        column_mapping_json=json.dumps(preview["suggested_mapping"]),
        status="uploaded",
        import_kind="website_seed",
        total_rows=preview["estimated_total_rows"],
    )
    db.add(job)
    db.commit()
    return {"job": job, "preview": preview, "available_target_fields": list(SEED_TARGET_FIELDS)}


@router.get("/seeds/jobs")
def list_seed_jobs(db: DB, pages: Pages):
    return paginate(
        db,
        select(CompanyImportJob).where(CompanyImportJob.import_kind == "website_seed").order_by(CompanyImportJob.id.desc()),
        pages,
    )


@router.get("/seeds/jobs/{job_id}/preview")
def preview_existing_seed_job(job_id: RecordId, db: DB, limit: int = Query(100, ge=1, le=100)):
    job = require(db, CompanyImportJob, job_id)
    path = Path(job.file_path)
    if not path.is_file():
        raise HTTPException(404, "Seed file no longer exists on disk")
    mapping = json.loads(job.column_mapping_json) if job.column_mapping_json else None
    return {
        "job": job,
        "preview": preview_seed_import(db, path, job.file_format, mapping=mapping, limit=limit),
        "available_target_fields": list(SEED_TARGET_FIELDS),
    }


@router.put("/seeds/jobs/{job_id}/mapping")
def update_seed_mapping(job_id: RecordId, data: ImportMappingIn, db: DB):
    job = require(db, CompanyImportJob, job_id)
    invalid = set(data.mapping.keys()) - set(SEED_TARGET_FIELDS)
    if invalid:
        raise HTTPException(422, f"Unsupported seed target fields: {', '.join(sorted(invalid))}")
    job.column_mapping_json = json.dumps(data.mapping)
    job.status = "mapped" if job.status == "uploaded" else job.status
    db.commit()
    return job


@router.post("/seeds/jobs/{job_id}/execute")
def execute_seed_job(job_id: RecordId, data: SeedImportExecuteIn, db: DB):
    try:
        return execute_seed_import(
            db,
            job_id,
            dataset_source_id=data.dataset_source_id,
            license_name=data.license_name,
            license_verified=data.license_verified,
            dry_run=data.dry_run,
            max_rows=data.max_rows,
        )
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.post("/seeds/jobs/{job_id}/rollback")
def rollback_seed_job(job_id: RecordId, db: DB, _: Input | None = None):
    try:
        return rollback_seed_import_batch(db, job_id)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/seeds/jobs/{job_id}/export")
def export_seed_job(job_id: RecordId, db: DB, fmt: Literal["csv", "json"] = "csv"):
    require(db, CompanyImportJob, job_id)
    mime, content = export_seed_report(db, job_id, fmt=fmt)
    return Response(
        content=content,
        media_type=mime,
        headers={"Content-Disposition": f'attachment; filename="seed-report-{job_id}.{fmt}"'},
    )


@router.get("/seed-matches")
def list_seed_matches(
    db: DB,
    pages: Pages,
    import_job_id: int | None = None,
    match_category: str = "",
    review_status: str = "",
):
    stmt = select(CompanySeedMatch).order_by(CompanySeedMatch.id.desc())
    if import_job_id:
        stmt = stmt.where(CompanySeedMatch.import_job_id == import_job_id)
    if match_category.strip():
        stmt = stmt.where(CompanySeedMatch.match_category == match_category.strip())
    if review_status.strip():
        stmt = stmt.where(CompanySeedMatch.review_status == review_status.strip())
    return paginate(db, stmt, pages)


@router.post("/seed-matches/{match_id}/decision")
def resolve_seed_match(match_id: RecordId, data: SeedMatchDecisionIn, db: DB):
    try:
        return decide_seed_match(
            db,
            match_id,
            action=data.action,
            canonical_company_id=data.canonical_company_id,
            note=data.note,
        )
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/ats/catalog")
def ats_platform_matrix(db: DB):
    return {"platforms": supported_platform_catalog(db)}


@router.get("/onboarding/sources")
def onboarding_sources_overview(db: DB, pages: Pages):
    srcs = paginate(
        db,
        select(Source).where(Source.kind.in_(("official", "ats", "rss", "api"))).order_by(Source.id.desc()),
        pages,
    )
    srcs["items"] = [evaluate_source_onboarding(db, s.id) for s in srcs["items"]]
    return srcs


@router.get("/onboarding/sources/{source_id}")
def onboarding_single_source(source_id: RecordId, db: DB):
    try:
        return evaluate_source_onboarding(db, source_id)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/permission-requests/templates")
def get_permission_templates():
    return {
        "auto_send_enabled": False,
        "templates": [{"key": k, **v} for k, v in EMPLOYER_REQUEST_TEMPLATES.items()],
    }


@router.get("/permission-requests")
def list_permission_requests(db: DB, pages: Pages, status: str = ""):
    stmt = select(EmployerPermissionRequest).order_by(EmployerPermissionRequest.id.desc())
    if status.strip():
        stmt = stmt.where(EmployerPermissionRequest.status == status.strip())
    return paginate(db, stmt, pages)


@router.post("/permission-requests", status_code=201)
def create_permission_request_draft(data: PermissionRequestDraftIn, db: DB):
    try:
        return build_permission_request_draft(
            db,
            company_id=data.company_id,
            source_id=data.source_id,
            template_key=data.template_key,
            recipient_label=data.recipient_label,
            recipient_contact=data.recipient_contact,
            channel=data.channel,
            proposed_rpm=data.proposed_rpm,
            proposed_attribution=data.proposed_attribution,
        )
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/permission-requests/{request_id}/status")
def set_permission_request_status(request_id: RecordId, data: PermissionRequestStatusIn, db: DB):
    try:
        return update_permission_request_status(
            db,
            request_id,
            status=data.status,
            response_notes=data.response_notes,
            evidence_url=data.evidence_url,
        )
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc

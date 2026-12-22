"""Manual job entry, URL reference imports, and streaming CSV/XLSX/JSON job imports."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException, Query, Request
from sqlalchemy import select

from ..common import DB, Pages, paginate, require
from ..database import now
from ..extraction.dedup import find_duplicate_job, infer_company_sector, resolve_or_create_company, save_candidate_to_drafts
from ..extraction.normalizer import classify_non_vacancy_candidate, normalize_extracted_job, parse_date_safe
from ..models import Company, Job, JobImportBatch, Source
from ..net import SafeHttpClient
from ..review import log
from ..safety import can_collect_locally, is_host_blocked, website
from ..scanner.service import run_scan_job
from ..schemas import (
    ImportMappingIn,
    JobImportExecuteIn,
    JobUrlImportIn,
    ManualJobImportIn,
    RecordId,
)
from .discovery import _stream_request_to_file
from ..discovery.importer import MAX_UPLOAD_BYTES, detect_format, safe_import_path
from ..discovery.job_importer import (
    JOB_IMPORT_FIELDS,
    execute_job_file_import,
    preview_job_file,
    try_activate_local_job,
    validate_and_prepare_job_row,
)
from ..models import ScanJob

router = APIRouter(prefix="/api/v1/admin/job-imports", tags=["Manual job imports"])


@router.get("/batches")
def list_job_import_batches(db: DB, pages: Pages):
    return paginate(db, select(JobImportBatch).order_by(JobImportBatch.id.desc()), pages)


@router.post("/manual", status_code=201)
def create_manual_job_entry(data: ManualJobImportIn, db: DB):
    """Create a manually entered factual job reference without scraping restricted sites."""
    if data.deadline and data.deadline < now().date():
        raise HTTPException(422, f"Application deadline {data.deadline.isoformat()} has already expired")

    row = {
        "title": data.title,
        "company_name": data.company_name,
        "apply_url": data.apply_url,
        "source_url": data.source_url or data.apply_url,
        "location": data.location,
        "country": data.country,
        "location_state": data.location_state,
        "location_city": data.location_city,
        "work_mode": data.work_mode,
        "employment_type": data.employment_type,
        "job_category": data.job_category,
        "is_fresher": "true" if data.is_fresher else "false",
        "qualification": data.qualification,
        "required_qualification": data.required_qualification,
        "preferred_qualification": data.preferred_qualification,
        "experience_text": data.experience_text,
        "experience_min_years": str(data.experience_min_years) if data.experience_min_years is not None else None,
        "experience_max_years": str(data.experience_max_years) if data.experience_max_years is not None else None,
        "skills": data.skills,
        "graduation_batch": data.graduation_batch,
        "salary_min": str(data.salary_min) if data.salary_min is not None else None,
        "salary_max": str(data.salary_max) if data.salary_max is not None else None,
        "salary_currency": data.salary_currency,
        "salary_text": data.salary_text,
        "requisition_id": data.requisition_id,
        "posted_at": data.posted_at.isoformat() if data.posted_at else None,
        "deadline": data.deadline.isoformat() if data.deadline else None,
        "description": data.description,
        "source_evidence": data.source_evidence,
    }
    if data.company_id and not data.company_name:
        comp_obj = require(db, Company, data.company_id)
        row["company_name"] = comp_obj.name

    try:
        prep, err = validate_and_prepare_job_row(
            db,
            row,
            default_source_id=data.source_id,
            default_evidence=data.source_evidence,
        )
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    if err:
        raise HTTPException(422, err)

    src_obj = db.get(Source, prep["source_id"])
    comp = (
        require(db, Company, data.company_id)
        if data.company_id
        else resolve_or_create_company(
            db,
            prep["company_name"],
            sector=infer_company_sector(src_obj, employer_name=prep["company_name"], country=prep["extracted"].country, apply_url=prep["extracted"].apply_url, source_url=prep["extracted"].source_url),
        )
    )
    job, created = save_candidate_to_drafts(
        db,
        data=prep["extracted"],
        source_id=prep["source_id"],
        company_id=comp.id,
        extraction_method="manual_entry",
        visibility_scope="private_local",
        source_evidence=prep["evidence"],
    )
    activated = False
    if created and data.activate_local:
        activated = try_activate_local_job(db, job, actor="manual_entry_activate_local")
        db.commit()

    batch = JobImportBatch(
        import_kind="manual_entry",
        filename="manual-entry",
        source_id=prep["source_id"],
        total_rows=1,
        valid_rows=1,
        inserted_rows=1 if created else 0,
        duplicate_rows=0 if created else 1,
        status="completed",
    )
    db.add(batch)
    log(db, "job", job.id, "manual_entry", None, job.state, source_id=prep["source_id"], created=created)
    db.commit()
    return {
        "job": job,
        "created": created,
        "duplicate": not created,
        "activated_local": activated,
        "visibility_scope": job.visibility_scope,
        "batch_id": batch.id,
    }


@router.post("/urls", status_code=201)
async def import_job_urls(data: JobUrlImportIn, db: DB):
    """Import single/multiple job URLs either as permitted collection scans OR offline manual factual references."""
    if not data.manual_reference_only:
        if not data.source_id:
            raise HTTPException(409, "Select an authorized source ID before fetching external job URLs")
        try:
            source = can_collect_locally(db, data.source_id)
        except PermissionError as exc:
            raise HTTPException(409, str(exc)) from exc
        sj = ScanJob(
            source_id=source.id,
            company_id=data.company_id,
            mode="single" if len(data.urls) == 1 else "multi",
            target_urls_json=json.dumps(data.urls),
            status="queued",
            total_urls=len(data.urls),
            operator_confirmed_permission=True,
            notes=f"Job URL import ({len(data.urls)} URLs): {data.source_evidence[:200]}",
        )
        db.add(sj)
        db.commit()
        res = await run_scan_job(sj.id, auto_stage_drafts=True)
        return {"mode": "permitted_fetch", "scan_job": res}

    # Manual factual reference mode: NO external network requests, respects restricted pages without scraping
    if not data.source_id:
        raise HTTPException(409, "Select a source ID recording provenance for manual URL references")
    source = require(db, Source, data.source_id)
    if source.status == "blocked" or is_host_blocked(db, source.host):
        raise HTTPException(409, f"Source host {source.host} is blocked")
    inserted = dups = rejected = activated = 0
    errors: list[dict] = []
    for idx, url in enumerate(data.urls, start=1):
        host = (urlsplit(url).hostname or "").lower()
        if is_host_blocked(db, host):
            rejected += 1
            errors.append({"row": idx, "url": url, "error": f"Blocked host {host}"})
            continue
        slug_part = [p for p in urlsplit(url).path.strip("/").split("/") if p]
        guess_title = (
            f"{data.default_title_prefix} — {slug_part[-1].replace('-', ' ').title()}"
            if data.default_title_prefix and slug_part
            else (slug_part[-1].replace("-", " ").title() if slug_part else "")
        )[:160]
        comp_name = data.default_company_name or (host.split(".")[0].title())
        bad = classify_non_vacancy_candidate(
            title=guess_title,
            apply_url=url,
            company_name=comp_name,
            location=data.default_location,
            page_type="manual_url",
            has_job_signals=True,
        )
        if bad:
            rejected += 1
            errors.append({"row": idx, "url": url, "error": f"{bad[0]}: {bad[1]}"})
            continue
        ext = normalize_extracted_job(
            company_name=comp_name,
            title=guess_title,
            apply_url=url,
            source_url=source.url,
            location=data.default_location,
            country=data.default_country,
            work_mode=data.default_work_mode,
            employment_type=data.default_employment_type,
            description=f"{guess_title} at {comp_name}. Manual reference saved from {url}. {data.source_evidence}",
            posted_at=now(),
            page_type="manual_url",
            raw_data={"manual_url": url, "evidence": data.source_evidence},
        )
        comp = (
            require(db, Company, data.company_id)
            if data.company_id
            else resolve_or_create_company(
                db,
                comp_name,
                sector=infer_company_sector(source, apply_url=url, source_url=source.url),
            )
        )
        job, created = save_candidate_to_drafts(
            db,
            data=ext,
            source_id=source.id,
            company_id=comp.id,
            extraction_method="manual_url",
            visibility_scope="private_local",
            source_evidence=data.source_evidence,
        )
        if created:
            inserted += 1
            if data.activate_local and try_activate_local_job(db, job, actor="manual_url_activate_local"):
                activated += 1
                db.commit()
        else:
            dups += 1

    batch = JobImportBatch(
        import_kind="url_list",
        filename=f"manual-urls-{len(data.urls)}",
        source_id=source.id,
        total_rows=len(data.urls),
        valid_rows=inserted + dups,
        inserted_rows=inserted,
        duplicate_rows=dups,
        rejected_rows=rejected,
        errors_json=json.dumps(errors[:100]),
        status="completed",
    )
    db.add(batch)
    db.commit()
    return {
        "mode": "manual_reference_only",
        "batch_id": batch.id,
        "inserted_rows": inserted,
        "duplicate_rows": dups,
        "rejected_rows": rejected,
        "activated_local": activated,
        "errors": errors,
    }


@router.post("/upload", status_code=201)
async def upload_job_import_file(
    request: Request,
    db: DB,
    filename: str = Query("jobs_import.csv", min_length=1, max_length=180),
):
    dest = safe_import_path(filename)
    size, final_name = await _stream_request_to_file(request, dest, filename)
    if size == 0:
        dest.unlink(missing_ok=True)
        raise HTTPException(422, "Uploaded job file is empty")
    try:
        fmt = detect_format(final_name)
    except ValueError as exc:
        dest.unlink(missing_ok=True)
        raise HTTPException(422, str(exc)) from exc

    preview = preview_job_file(db, dest, fmt, limit=100)
    batch = JobImportBatch(
        import_kind=fmt,
        filename=Path(final_name).name[:255],
        file_path=str(dest),
        column_mapping_json=json.dumps(preview["suggested_mapping"]),
        total_rows=preview["estimated_total_rows"],
        status="uploaded",
    )
    db.add(batch)
    db.commit()
    return {"batch": batch, "preview": preview, "available_fields": list(JOB_IMPORT_FIELDS)}


@router.get("/batches/{batch_id}/preview")
def preview_job_batch(batch_id: RecordId, db: DB, limit: int = Query(100, ge=1, le=100)):
    batch = require(db, JobImportBatch, batch_id)
    if not batch.file_path or not Path(batch.file_path).is_file():
        raise HTTPException(404, "Import file not found on disk")
    fmt = detect_format(batch.filename)
    mapping = json.loads(batch.column_mapping_json or "{}") if batch.column_mapping_json else None
    return {
        "batch": batch,
        "preview": preview_job_file(db, Path(batch.file_path), fmt, mapping=mapping, limit=limit),
        "available_fields": list(JOB_IMPORT_FIELDS),
    }


@router.put("/batches/{batch_id}/mapping")
def update_job_batch_mapping(batch_id: RecordId, data: ImportMappingIn, db: DB):
    batch = require(db, JobImportBatch, batch_id)
    invalid = set(data.mapping.keys()) - set(JOB_IMPORT_FIELDS)
    if invalid:
        raise HTTPException(422, f"Unsupported job import fields: {', '.join(sorted(invalid))}")
    batch.column_mapping_json = json.dumps(data.mapping)
    db.commit()
    return batch


@router.post("/batches/{batch_id}/execute")
def execute_job_batch(batch_id: RecordId, data: JobImportExecuteIn, db: DB):
    try:
        return execute_job_file_import(
            db,
            batch_id,
            source_id=data.source_id,
            source_evidence=data.source_evidence,
            dry_run=data.dry_run,
            activate_local=data.activate_local,
            max_rows=data.max_rows,
        )
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc

"""Source registry (55 candidates), Smart Website Scanner, ATS adapters, duplicates and reports APIs."""
from __future__ import annotations

import asyncio
import csv
from datetime import datetime
import io
import json
from pathlib import Path
from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import func, literal, select

from ..ats.registry import supported_adapter_names
from ..common import DB, Pages, paginate, require
from ..data.candidate_sources import import_candidate_sources, validate_candidate_source
from ..database import now
from ..discovery.importer import MAX_UPLOAD_BYTES
from ..models import Company, Job, JobSourceReference, Permission, Scan, ScanExtractedJob, ScanJob, Source
from ..net import SafeHttpClient
from ..review import log
from ..safety import can_collect_locally, local_toggle_ready, unblocked, website
from ..scanner.service import _ensure_url_allowed, approve_and_save_extracted_jobs, collection_target, run_scan_job
from ..schemas import (
    BulkSourceScanIn,
    Input,
    RecordId,
    ScanApproveIn,
    ScanCreateIn,
)

router = APIRouter(prefix="/api/v1/admin", tags=["Scanner and sources"])

_ACTIVE_SCANS: dict[int, asyncio.Task] = {}


@router.get("/ats/adapters")
def list_ats_adapters():
    return {"adapters": supported_adapter_names()}


@router.post("/sources/import-candidates")
def seed_candidate_sources(db: DB, _: Input | None = None):
    return import_candidate_sources(db)


@router.post("/sources/validate-candidates")
async def validate_all_candidates(
    limit: int = Query(15, ge=1, le=55),
    only_unchecked: bool = Query(True),
):
    from ..database import open_session

    with open_session() as db:
        query = select(Source.id).order_by(Source.id)
        if only_unchecked:
            query = query.where(Source.availability_status == "unchecked")
        source_ids = list(db.scalars(query.limit(limit)).all())

    results = []
    for sid in source_ids:
        with open_session() as db:
            src = db.get(Source, sid)
            if src is None:
                continue
            client = SafeHttpClient(db=db)
            results.append(await validate_candidate_source(db, src, client))
    return {"validated": len(results), "results": results}


@router.post("/sources/{key}/validate")
async def validate_one_source(key: RecordId, db: DB):
    source = require(db, Source, key)
    client = SafeHttpClient(db=db)
    return await validate_candidate_source(db, source, client)


class _ToggleBody(Input):
    enabled: bool


@router.post("/sources/{key}/toggle")
def toggle_source(key: RecordId, data: _ToggleBody, db: DB):
    source = require(db, Source, key)
    if data.enabled and (source.status in ("restricted", "blocked") or source.permitted_method == "external_search_link"):
        raise HTTPException(409, "Restricted platforms cannot be enabled for automated scraping")
    if data.enabled and not db.scalar(select(unblocked(literal(source.host)))):
        raise HTTPException(409, "Unblock this source's domain before enabling")
    if data.enabled and not db.scalar(select(Source.id).where(Source.id == key, local_toggle_ready())):
        raise HTTPException(
            409,
            "Verify the source endpoint or documented API license and grant collection/storage/local display permissions first",
        )
    prev_enabled = source.enabled
    prev_status = source.status
    source.enabled = data.enabled
    if data.enabled and source.status in ("candidate", "validated"):
        source.status = "approved"
    log(db, "source", source.id, "toggle", f"{prev_status}:{prev_enabled}", f"{source.status}:{source.enabled}")
    db.commit()
    return source


class _QuarantineBody(Input):
    reason: str = "Quarantined for permission or quality review"


@router.post("/sources/{key}/quarantine")
def quarantine_source(key: RecordId, data: _QuarantineBody, db: DB):
    source = require(db, Source, key)
    prev = f"{source.status}:{source.enabled}"
    source.enabled = False
    if source.status == "approved":
        source.status = "validated"
    if source.permission:
        source.permission.revoked_at = now()
        source.permission.revocation_reason = data.reason[:500]
        source.permission.collection_allowed = False
        source.permission.storage_allowed = False
        source.permission.reuse_allowed = False
        source.permission.republication_allowed = False
        source.permission.commercial_reuse_allowed = False
    log(db, "source", source.id, "quarantine", prev, f"{source.status}:False", reason=data.reason)
    db.commit()
    return source


@router.get("/sources/scan-summary")
def source_scan_summary(db: DB):
    """Return live permission & scan diagnostics for the Admin Scan Now workflow."""
    sources = db.scalars(select(Source).order_by(Source.enabled.desc(), Source.priority.desc(), Source.id)).all()
    items: list[dict] = []
    failed_sources: list[dict] = []
    for src in sources:
        perm = src.permission
        last_scan = db.scalar(select(Scan).where(Scan.source_id == src.id).order_by(Scan.id.desc()).limit(1))
        can_local = bool(db.scalar(select(Source.id).where(Source.id == src.id, local_toggle_ready()))) and src.enabled
        entry = {
            "id": src.id,
            "name": src.name,
            "kind": src.kind,
            "url": src.url,
            "host": src.host,
            "enabled": src.enabled,
            "status": src.status,
            "permitted_method": src.permitted_method,
            "availability_status": src.availability_status,
            "last_scanned_at": src.last_scanned_at,
            "collection_allowed": bool(perm.collection_allowed) if perm else False,
            "storage_allowed": bool(perm.storage_allowed) if perm else False,
            "local_display_allowed": bool(perm.local_display_allowed) if perm else False,
            "republication_allowed": bool(perm.republication_allowed) if perm else False,
            "commercial_reuse_allowed": bool(perm.commercial_reuse_allowed) if perm else False,
            "evidence_quality": perm.evidence_quality if perm else "unverified",
            "can_scan_locally": can_local and src.permitted_method not in ("manual_only", "external_search_link"),
            "last_scan_result": last_scan.result if last_scan else None,
            "last_scan_found": last_scan.found if last_scan else 0,
            "last_scan_error": last_scan.error_message if last_scan else None,
        }
        if last_scan and last_scan.result in ("failed", "skipped") or src.availability_status in ("error", "unreachable"):
            failed_sources.append(entry)
        items.append(entry)
    return {
        "sources": items,
        "failed_sources": failed_sources[:30],
        "active_scans": [sj for sj in db.scalars(select(ScanJob).order_by(ScanJob.id.desc()).limit(8)).all()],
    }


@router.post("/sources/{key}/scan-now", status_code=201)
async def scan_source_now(
    key: RecordId,
    db: DB,
    background: bool = Query(False),
    auto_activate_local: bool = Query(False),
):
    try:
        source = can_collect_locally(db, key)
    except PermissionError as exc:
        raise HTTPException(409, str(exc)) from exc

    if source.permitted_method == "external_search_link":
        raise HTTPException(409, "Source uses external search links only")

    sj = ScanJob(
        source_id=source.id,
        mode="source",
        target_urls_json=json.dumps([collection_target(source)]),
        status="queued",
        total_urls=1,
        operator_confirmed_permission=True,
        use_playwright=bool(source.permission and source.permission.playwright_allowed),
        notes=f"Operator triggered Scan Now for {source.name}",
    )
    db.add(sj)
    db.commit()
    if background:
        task = asyncio.create_task(run_scan_job(sj.id, auto_stage_drafts=True, auto_activate_local=auto_activate_local))
        _ACTIVE_SCANS[sj.id] = task
        task.add_done_callback(lambda _t, jid=sj.id: _ACTIVE_SCANS.pop(jid, None))
        return sj
    return await run_scan_job(sj.id, auto_stage_drafts=True, auto_activate_local=auto_activate_local)


@router.post("/sources/bulk-scan", status_code=201)
async def bulk_scan_sources(
    data: BulkSourceScanIn,
    db: DB,
    background: bool = Query(True),
    auto_activate_local: bool = Query(False),
):
    created: list[dict] = []
    skipped: list[dict] = []
    for sid in data.source_ids:
        try:
            source = can_collect_locally(db, sid)
            if source.permitted_method == "external_search_link":
                raise PermissionError("External search link only")
        except PermissionError as exc:
            skipped.append({"source_id": sid, "reason": str(exc)})
            continue

        sj = ScanJob(
            source_id=source.id,
            mode="source",
            target_urls_json=json.dumps([collection_target(source)]),
            status="queued",
            total_urls=1,
            operator_confirmed_permission=True,
            use_playwright=bool(source.permission and source.permission.playwright_allowed),
            notes=f"Bulk scan for {source.name}",
        )
        db.add(sj)
        db.commit()
        if background:
            task = asyncio.create_task(run_scan_job(sj.id, auto_stage_drafts=True, auto_activate_local=auto_activate_local))
            _ACTIVE_SCANS[sj.id] = task
            task.add_done_callback(lambda _t, jid=sj.id: _ACTIVE_SCANS.pop(jid, None))
        else:
            await run_scan_job(sj.id, auto_stage_drafts=True, auto_activate_local=auto_activate_local)
        created.append({"source_id": source.id, "scan_job_id": sj.id})
    return {"started": len(created), "skipped": len(skipped), "jobs": created, "skipped_details": skipped}


@router.post("/scanner/bulk-upload")
async def parse_bulk_url_upload(request: Request, filename: str = Query("urls.txt", max_length=255)):
    """Stream-parse an uploaded TXT, CSV, or JSON file of URLs for the Smart Website Scanner."""
    raw_chunks: list[bytes] = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > min(MAX_UPLOAD_BYTES, 10 * 1024 * 1024):
            raise HTTPException(413, "URL list file exceeds 10 MB limit")
        raw_chunks.append(chunk)
    text = b"".join(raw_chunks).decode("utf-8-sig", errors="replace")
    name = unquote(filename).lower()
    urls: list[str] = []
    invalid: list[str] = []

    def add_candidate(raw: str) -> None:
        s = raw.strip().strip('"').strip("'")
        if not s or s.startswith("#"):
            return
        try:
            u = website(s)
            if u not in urls:
                urls.append(u)
        except ValueError:
            invalid.append(s[:200])

    if name.endswith(".json"):
        try:
            loaded = json.loads(text)
            if isinstance(loaded, list):
                for item in loaded:
                    if isinstance(item, str):
                        add_candidate(item)
                    elif isinstance(item, dict) and item.get("url"):
                        add_candidate(str(item["url"]))
        except json.JSONDecodeError as exc:
            raise HTTPException(422, f"Invalid JSON URL list: {exc}") from exc
    elif name.endswith(".csv"):
        reader = csv.reader(io.StringIO(text))
        for row in reader:
            for cell in row:
                if "http" in cell.lower():
                    add_candidate(cell)
    else:
        for line in text.splitlines():
            add_candidate(line)

    return {"valid_urls": urls[:200], "total_valid": len(urls), "invalid_entries": invalid[:50]}


@router.post("/scanner/scan", status_code=201)
async def create_scan_job(data: ScanCreateIn, db: DB):
    if data.source_id is not None:
        require(db, Source, data.source_id)
    if data.company_id is not None:
        require(db, Company, data.company_id)

    try:
        for url in data.urls:
            _ensure_url_allowed(db, url, source_id=data.source_id, operator_confirmed=data.operator_confirmed_permission)
    except PermissionError as exc:
        raise HTTPException(409, str(exc)) from exc

    sj = ScanJob(
        source_id=data.source_id,
        company_id=data.company_id,
        mode=data.mode,
        target_urls_json=json.dumps(data.urls),
        status="queued",
        total_urls=len(data.urls),
        operator_confirmed_permission=data.operator_confirmed_permission,
        use_playwright=data.use_playwright,
    )
    db.add(sj)
    db.commit()

    if data.run_immediately:
        return await run_scan_job(sj.id, auto_stage_drafts=False)

    task = asyncio.create_task(run_scan_job(sj.id, auto_stage_drafts=False))
    _ACTIVE_SCANS[sj.id] = task
    task.add_done_callback(lambda _t, jid=sj.id: _ACTIVE_SCANS.pop(jid, None))
    return sj


@router.get("/scanner/jobs")
def list_scan_jobs(db: DB, pages: Pages):
    query = select(ScanJob).order_by(ScanJob.id.desc())
    return paginate(db, query, pages)


@router.get("/scanner/jobs/{key}")
def get_scan_job(key: RecordId, db: DB):
    return require(db, ScanJob, key)


@router.post("/scanner/jobs/{key}/pause")
def pause_scan_job(key: RecordId, db: DB, _: Input | None = None):
    sj = require(db, ScanJob, key)
    if sj.status in ("completed", "cancelled"):
        raise HTTPException(409, f"Cannot pause a {sj.status} scan job")
    sj.status = "paused"
    sj.updated_at = now()
    db.commit()
    return sj


@router.post("/scanner/jobs/{key}/resume")
async def resume_scan_job(key: RecordId, db: DB, background: bool = Query(False)):
    sj = require(db, ScanJob, key)
    if sj.status == "completed":
        return sj
    if sj.status not in ("paused", "failed", "queued"):
        raise HTTPException(409, f"Cannot resume scan job in {sj.status} state")
    if background:
        task = asyncio.create_task(run_scan_job(sj.id, auto_stage_drafts=False))
        _ACTIVE_SCANS[sj.id] = task
        task.add_done_callback(lambda _t, jid=sj.id: _ACTIVE_SCANS.pop(jid, None))
        sj.status = "running"
        db.commit()
        return sj
    return await run_scan_job(sj.id, auto_stage_drafts=False)


@router.post("/scanner/jobs/{key}/cancel")
def cancel_scan_job(key: RecordId, db: DB, _: Input | None = None):
    sj = require(db, ScanJob, key)
    if sj.status == "completed":
        raise HTTPException(409, "Scan job already completed")
    sj.status = "cancelled"
    sj.updated_at = now()
    db.commit()
    t = _ACTIVE_SCANS.get(sj.id)
    if t and not t.done():
        t.cancel()
    return sj


@router.post("/scanner/jobs/{key}/rescan", status_code=201)
async def rescan_job(key: RecordId, db: DB, background: bool = Query(False)):
    prev = require(db, ScanJob, key)
    new_sj = ScanJob(
        source_id=prev.source_id,
        company_id=prev.company_id,
        mode=prev.mode,
        target_urls_json=prev.target_urls_json,
        status="queued",
        total_urls=prev.total_urls,
        operator_confirmed_permission=prev.operator_confirmed_permission,
        use_playwright=prev.use_playwright,
        notes=f"Rescan of ScanJob #{prev.id}",
    )
    db.add(new_sj)
    db.commit()
    if background:
        task = asyncio.create_task(run_scan_job(new_sj.id, auto_stage_drafts=False))
        _ACTIVE_SCANS[new_sj.id] = task
        task.add_done_callback(lambda _t, jid=new_sj.id: _ACTIVE_SCANS.pop(jid, None))
        return new_sj
    return await run_scan_job(new_sj.id, auto_stage_drafts=False)


@router.get("/scanner/jobs/{key}/extracted")
def list_extracted_jobs(key: RecordId, db: DB, pages: Pages, status: str | None = None):
    require(db, ScanJob, key)
    query = select(ScanExtractedJob).where(ScanExtractedJob.scan_job_id == key).order_by(ScanExtractedJob.id)
    if status:
        query = query.where(ScanExtractedJob.review_status == status)
    return paginate(db, query, pages)


@router.post("/scanner/jobs/{key}/save")
def approve_and_save_scan(key: RecordId, data: ScanApproveIn, db: DB):
    require(db, ScanJob, key)
    try:
        return approve_and_save_extracted_jobs(
            db, key, extracted_ids=data.extracted_ids, source_id=data.source_id, company_id=data.company_id,
        )
    except PermissionError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.post("/scanner/extracted/{item_id}/reject")
def reject_extracted_item(item_id: RecordId, db: DB, _: Input | None = None):
    item = require(db, ScanExtractedJob, item_id)
    item.review_status = "rejected"
    db.commit()
    return item


@router.get("/duplicates")
def list_duplicate_records(db: DB, pages: Pages):
    """List canonical jobs with source reference counts and detected duplicate items."""
    ref_counts = (
        select(JobSourceReference.job_id, func.count(JobSourceReference.id).label("ref_count"))
        .group_by(JobSourceReference.job_id)
        .subquery()
    )
    query = (
        select(Job, ref_counts.c.ref_count)
        .join(ref_counts, Job.id == ref_counts.c.job_id)
        .order_by(ref_counts.c.ref_count.desc(), Job.id.desc())
    )
    page, size = pages
    from ..models import AppSettings

    size = size or require(db, AppSettings, 1).page_size
    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    rows = db.execute(query.limit(size).offset((page - 1) * size)).all()
    items = []
    for job, rc in rows:
        refs = db.scalars(select(JobSourceReference).where(JobSourceReference.job_id == job.id)).all()
        items.append(
            {
                "job_id": job.id,
                "title": job.title,
                "company_id": job.company_id,
                "state": job.state,
                "apply_url": job.apply_url,
                "canonical_apply_url": job.canonical_apply_url,
                "requisition_id": job.requisition_id,
                "reference_count": rc,
                "references": [
                    {
                        "id": r.id,
                        "source_id": r.source_id,
                        "source_url": r.source_url,
                        "extraction_method": r.extraction_method,
                        "last_seen_at": r.last_seen_at,
                    }
                    for r in refs
                ],
            }
        )
    return {"items": items, "page": page, "size": size, "total": total}


@router.get("/jobs/{key}/references")
def get_job_references(key: RecordId, db: DB):
    require(db, Job, key)
    refs = db.scalars(select(JobSourceReference).where(JobSourceReference.job_id == key).order_by(JobSourceReference.id)).all()
    return {"job_id": key, "references": refs}


@router.get("/scans/failed")
def list_failed_scans(db: DB, pages: Pages):
    query = select(Scan).where(Scan.result.in_(("failed", "skipped"))).order_by(Scan.id.desc())
    return paginate(db, query, pages)


@router.post("/scans/{key}/retry", status_code=201)
async def retry_failed_scan(key: RecordId, db: DB):
    scan = require(db, Scan, key)
    try:
        source = can_collect_locally(db, scan.source_id)
    except PermissionError as exc:
        raise HTTPException(409, str(exc)) from exc
    sj = ScanJob(
        source_id=source.id,
        mode="source",
        target_urls_json=json.dumps([collection_target(source)]),
        status="queued",
        total_urls=1,
        operator_confirmed_permission=True,
        notes=f"Retry of failed Scan #{scan.id}",
    )
    db.add(sj)
    db.commit()
    return await run_scan_job(sj.id, auto_stage_drafts=True)


@router.get("/reports/export")
def export_report(
    db: DB,
    kind: str = Query("scans", pattern="^(scans|sources|jobs)$"),
    fmt: str = Query("csv", pattern="^(csv|json)$"),
    scope: str = Query("public", pattern="^(public|all)$"),
):
    if kind == "scans":
        rows = [
            {
                "id": s.id,
                "source_id": s.source_id,
                "result": s.result,
                "found": s.found,
                "extracted_count": s.extracted_count,
                "duplicates_count": s.duplicates_count,
                "saved_count": s.saved_count,
                "notes": s.notes,
                "error_message": s.error_message or "",
                "created_at": s.created_at.isoformat(),
            }
            for s in db.scalars(select(Scan).order_by(Scan.id.desc())).all()
        ]
    elif kind == "sources":
        rows = [
            {
                "id": s.id,
                "name": s.name,
                "kind": s.kind,
                "category_group": s.category_group or "",
                "url": s.url,
                "host": s.host,
                "enabled": s.enabled,
                "status": s.status,
                "permitted_method": s.permitted_method,
                "availability_status": s.availability_status,
                "priority": s.priority,
                "scan_frequency_minutes": s.scan_frequency_minutes,
                "validation_notes": s.validation_notes or "",
            }
            for s in db.scalars(select(Source).order_by(Source.id)).all()
        ]
    else:
        from ..safety import visible

        stmt = select(Job).where(visible()) if scope == "public" else select(Job)
        stmt = stmt.order_by(Job.id.desc())
        rows = [
            {
                "id": j.id,
                "title": j.title,
                "company_id": j.company_id,
                "source_id": j.source_id,
                "state": j.state,
                "visibility_scope": j.visibility_scope,
                "location": j.location,
                "country": j.country,
                "work_mode": j.work_mode,
                "apply_url": j.apply_url,
                "requisition_id": j.requisition_id or "",
                "verified_at": j.verified_at.isoformat() if j.verified_at else "",
                "local_published_at": j.local_published_at.isoformat() if j.local_published_at else "",
                "published_at": j.published_at.isoformat() if j.published_at else "",
            }
            for j in db.scalars(stmt).all()
        ]

    stamp = now().strftime("%Y%m%d-%H%M%S")
    if fmt == "json":
        payload = json.dumps(rows, indent=2).encode("utf-8")
        return StreamingResponse(
            iter([payload]),
            media_type="application/json; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{kind}-report-{stamp}.json"'},
        )

    buf = io.StringIO()
    if rows:
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    else:
        buf.write("empty\n")
    return StreamingResponse(
        iter([buf.getvalue().encode("utf-8")]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{kind}-report-{stamp}.csv"'},
    )

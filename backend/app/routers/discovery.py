"""Company discovery, streaming CSV/XLSX/JSON bulk import/export, website & career discovery APIs."""
from __future__ import annotations

import asyncio
from datetime import datetime
import json
from pathlib import Path
import re
from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy import select

from ..common import DB, Pages, Search, paginate, require
from ..database import ROOT, now, open_session
from ..discovery.career_finder import discover_career_pages
from ..discovery.engine import (
    run_authorized_dataset_discovery,
    run_job_employer_discovery,
    run_permitted_directory_discovery,
)
from ..discovery.importer import (
    MAX_UPLOAD_BYTES,
    detect_format,
    preview_import,
    run_import_job_sync,
    safe_import_path,
    stream_company_export,
)
from ..discovery.india_geo import INDIAN_STATES_AND_UTS, INDUSTRIES
from ..discovery.website_finder import verify_company_website
from ..models import Company, CompanyDiscoveryRun, CompanyImportJob
from ..net import SafeHttpClient
from ..safety import website
from ..schemas import (
    BulkWebsiteVerifyIn,
    CareerDiscoverIn,
    DatasetDiscoveryIn,
    ImportMappingIn,
    Input,
    RecordId,
    WebsiteVerifyIn,
)

router = APIRouter(prefix="/api/v1/admin", tags=["Discovery and import"])

_ACTIVE_IMPORTS: dict[int, asyncio.Task] = {}


def _parse_multipart_stream_filename(content_type: str) -> bytes | None:
    m = re.search(r'boundary=(?:"([^"]+)"|([^;\s]+))', content_type, re.IGNORECASE)
    if not m:
        return None
    boundary = m.group(1) or m.group(2)
    return boundary.encode("latin-1")


async def _stream_request_to_file(request: Request, dest: Path, filename_hint: str) -> tuple[int, str]:
    """Stream uploaded file bytes to disk without loading the entire upload into RAM."""
    content_type = request.headers.get("content-type", "")
    boundary = _parse_multipart_stream_filename(content_type) if "multipart/form-data" in content_type.lower() else None
    total = 0
    detected_name = filename_hint

    if boundary is None:
        with dest.open("wb") as out:
            async for chunk in request.stream():
                if not chunk:
                    continue
                total += len(chunk)
                if total > MAX_UPLOAD_BYTES:
                    out.close()
                    dest.unlink(missing_ok=True)
                    raise HTTPException(413, f"Upload exceeds {MAX_UPLOAD_BYTES // (1024 * 1024)} MB limit")
                out.write(chunk)
        return total, detected_name

    # Lightweight streaming parser for single-file multipart/form-data without python-multipart
    delimiter = b"--" + boundary
    tail_marker = b"\r\n" + delimiter
    buf = b""
    in_body = False
    with dest.open("wb") as out:
        async for chunk in request.stream():
            if not chunk:
                continue
            total += len(chunk)
            if total > MAX_UPLOAD_BYTES + 65536:
                out.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(413, f"Upload exceeds {MAX_UPLOAD_BYTES // (1024 * 1024)} MB limit")
            buf += chunk
            if not in_body:
                hdr_end = buf.find(b"\r\n\r\n")
                if hdr_end == -1:
                    continue
                hdr_text = buf[:hdr_end].decode("utf-8", errors="replace")
                fn_match = re.search(r'filename="([^"]+)"', hdr_text)
                if fn_match:
                    detected_name = Path(fn_match.group(1)).name
                buf = buf[hdr_end + 4 :]
                in_body = True

            # Check if closing boundary arrived
            end_pos = buf.find(tail_marker)
            if end_pos != -1:
                out.write(buf[:end_pos])
                return dest.stat().st_size, detected_name

            # Keep overlap window for boundary split across chunks
            keep = len(tail_marker) + 4
            if len(buf) > keep:
                out.write(buf[:-keep])
                buf = buf[-keep:]

        if in_body and buf:
            end_pos = buf.find(tail_marker)
            out.write(buf[:end_pos] if end_pos != -1 else buf)
    return dest.stat().st_size, detected_name


@router.get("/discovery/taxonomy")
def taxonomy():
    return {
        "indian_states_and_uts": list(INDIAN_STATES_AND_UTS),
        "industries": list(INDUSTRIES),
        "company_statuses": ["discovered", "verified", "actively_hiring"],
        "website_statuses": ["unknown", "candidate", "verified", "unreachable", "invalid"],
    }


@router.post("/companies/imports/upload", status_code=201)
async def upload_company_import(request: Request, db: DB, filename: str = Query("companies.csv", max_length=255)):
    clean_hint = unquote(filename).strip() or "companies.csv"
    dest = safe_import_path(clean_hint)
    try:
        size_bytes, actual_name = await _stream_request_to_file(request, dest, clean_hint)
        if size_bytes == 0:
            dest.unlink(missing_ok=True)
            raise HTTPException(422, "Uploaded file is empty")
        fmt = detect_format(actual_name)
        if dest.suffix.lower() != Path(actual_name).suffix.lower():
            final_dest = safe_import_path(actual_name)
            dest.rename(final_dest)
            dest = final_dest
        prev = preview_import(dest, fmt, limit=20)
    except HTTPException:
        raise
    except ValueError as exc:
        dest.unlink(missing_ok=True)
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        dest.unlink(missing_ok=True)
        raise HTTPException(422, f"Could not parse uploaded file: {exc}") from exc

    job = CompanyImportJob(
        filename=Path(actual_name).name[:255],
        file_format=fmt,
        file_path=str(dest),
        file_size_bytes=size_bytes,
        column_mapping_json=json.dumps(prev["suggested_mapping"]),
        status="uploaded",
        total_rows=prev["estimated_total_rows"],
    )
    db.add(job)
    db.commit()
    return {
        "import_job": {
            "id": job.id,
            "filename": job.filename,
            "file_format": job.file_format,
            "file_size_bytes": job.file_size_bytes,
            "status": job.status,
            "total_rows": job.total_rows,
            "created_at": job.created_at,
        },
        **prev,
    }


@router.get("/companies/imports")
def list_imports(db: DB, pages: Pages):
    query = select(CompanyImportJob).order_by(CompanyImportJob.id.desc())
    return paginate(db, query, pages)


@router.get("/companies/imports/{key}")
def get_import(key: RecordId, db: DB):
    return require(db, CompanyImportJob, key)


@router.get("/companies/imports/{key}/preview")
def get_import_preview(key: RecordId, db: DB, limit: int = Query(25, ge=1, le=100)):
    job = require(db, CompanyImportJob, key)
    path = Path(job.file_path)
    if not path.is_file():
        raise HTTPException(404, "Uploaded source file is no longer available")
    mapping = json.loads(job.column_mapping_json) if job.column_mapping_json else None
    return preview_import(path, job.file_format, mapping=mapping, limit=limit)


@router.put("/companies/imports/{key}/mapping")
def update_import_mapping(key: RecordId, data: ImportMappingIn, db: DB):
    job = require(db, CompanyImportJob, key)
    if job.status == "running":
        raise HTTPException(409, "Pause or wait for the running import before changing mapping")
    job.column_mapping_json = json.dumps(data.mapping)
    if job.status == "uploaded":
        job.status = "mapped"
    job.updated_at = now()
    db.commit()
    return job


@router.post("/companies/imports/{key}/start")
async def start_import(key: RecordId, db: DB, background: bool = Query(False)):
    job = require(db, CompanyImportJob, key)
    if job.status in ("running", "completed"):
        return job
    if background:
        task = asyncio.create_task(asyncio.to_thread(run_import_job_sync, key))
        _ACTIVE_IMPORTS[key] = task
        task.add_done_callback(lambda _t: _ACTIVE_IMPORTS.pop(key, None))
        job.status = "running"
        db.commit()
        return job
    return await asyncio.to_thread(run_import_job_sync, key)


@router.post("/companies/imports/{key}/pause")
def pause_import(key: RecordId, db: DB, _: Input | None = None):
    job = require(db, CompanyImportJob, key)
    if job.status in ("completed", "cancelled"):
        raise HTTPException(409, f"Cannot pause a {job.status} import")
    job.status = "paused"
    job.updated_at = now()
    db.commit()
    return job


@router.post("/companies/imports/{key}/cancel")
def cancel_import(key: RecordId, db: DB, _: Input | None = None):
    job = require(db, CompanyImportJob, key)
    if job.status == "completed":
        raise HTTPException(409, "Import already completed")
    job.status = "cancelled"
    job.updated_at = now()
    db.commit()
    return job


@router.post("/companies/imports/{key}/resume")
async def resume_import(key: RecordId, db: DB, background: bool = Query(False)):
    job = require(db, CompanyImportJob, key)
    if job.status == "completed":
        return job
    if job.status not in ("paused", "cancelled", "failed", "uploaded", "mapped"):
        raise HTTPException(409, f"Cannot resume import in {job.status} state")
    if background:
        task = asyncio.create_task(asyncio.to_thread(run_import_job_sync, key))
        _ACTIVE_IMPORTS[key] = task
        task.add_done_callback(lambda _t: _ACTIVE_IMPORTS.pop(key, None))
        job.status = "running"
        db.commit()
        return job
    return await asyncio.to_thread(run_import_job_sync, key)


@router.get("/companies/imports/{key}/errors")
def import_errors(key: RecordId, db: DB):
    job = require(db, CompanyImportJob, key)
    errors = json.loads(job.error_report_json) if job.error_report_json else []
    return {"import_id": job.id, "filename": job.filename, "error_rows": job.error_rows, "errors": errors}


@router.get("/companies/export")
def export_companies(
    fmt: str = Query("csv", pattern="^(csv|json|xlsx)$"),
    country: str = Query("", max_length=2),
    state: str = Query("", max_length=120),
    industry: str = Query("", max_length=64),
    company_status: str = Query("", max_length=32),
    q: Search = "",
):
    query = select(Company).order_by(Company.id)
    if country.strip():
        query = query.where(Company.country == country.strip().upper())
    if state.strip():
        query = query.where(Company.state.icontains(state.strip(), autoescape=True))
    if industry.strip():
        query = query.where(Company.industry == industry.strip())
    if company_status.strip():
        query = query.where(Company.company_status == company_status.strip())
    if q.strip():
        query = query.where(Company.name.icontains(q.strip(), autoescape=True))

    media_types = {
        "csv": "text/csv; charset=utf-8",
        "json": "application/json; charset=utf-8",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }
    stamp = now().strftime("%Y%m%d-%H%M%S")
    headers = {"Content-Disposition": f'attachment; filename="companies-{stamp}.{fmt}"'}
    return StreamingResponse(stream_company_export(query, fmt), media_type=media_types[fmt], headers=headers)


@router.post("/companies/{key}/verify-website")
async def verify_website(key: RecordId, data: WebsiteVerifyIn, db: DB):
    company = require(db, Company, key)
    client = SafeHttpClient(db=db)
    return await verify_company_website(
        db,
        company,
        client,
        candidate_url=data.candidate_url,
        use_wikidata=data.use_wikidata,
    )


@router.post("/companies/verify-websites")
async def batch_verify_websites(data: BulkWebsiteVerifyIn, db: DB):
    companies = db.scalars(
        select(Company)
        .where(Company.website_status.in_(("unknown", "candidate", "unreachable")),
               Company.website.is_not(None) | data.use_wikidata)
        .order_by(Company.website.is_(None), Company.last_verified_at, Company.id)
        .limit(data.limit)
    ).all()
    client = SafeHttpClient(db=db)
    results = []
    for comp in companies:
        if comp.website or data.use_wikidata:
            results.append(await verify_company_website(db, comp, client, use_wikidata=data.use_wikidata))
    return {"checked": len(results), "results": results}


@router.post("/companies/{key}/discover-careers")
async def discover_company_careers(key: RecordId, data: CareerDiscoverIn, db: DB):
    company = require(db, Company, key)
    target = data.base_url or company.website
    if not target or company.website_status != "verified" or target != company.website:
        raise HTTPException(409, "Verify the company domain before discovering careers")
    client = SafeHttpClient(db=db)
    pages = await discover_career_pages(
        db,
        website(target),
        client,
        company=company,
        save=data.save,
        max_candidates=data.max_candidates,
    )
    return {"company_id": company.id, "discovered": len(pages), "saved": data.save, "pages": pages}


@router.get("/discovery/runs")
def list_discovery_runs(db: DB, pages: Pages):
    query = select(CompanyDiscoveryRun).order_by(CompanyDiscoveryRun.id.desc())
    return paginate(db, query, pages)


@router.post("/discovery/dataset", status_code=201)
def run_dataset_discovery(data: DatasetDiscoveryIn, db: DB):
    raw_path = Path(data.dataset_path)
    resolved = (ROOT / raw_path).resolve() if not raw_path.is_absolute() else raw_path.resolve()
    allowed_roots = ((ROOT / "data").resolve(),)
    if not any(resolved == root or root in resolved.parents for root in allowed_roots):
        raise HTTPException(403, "Dataset files must live inside the workspace data/ directory")
    if not resolved.is_file():
        raise HTTPException(404, "Dataset file not found")
    return run_authorized_dataset_discovery(
        db,
        dataset_path=resolved,
        adapter_name=data.adapter_name,
        country=data.country,
        state_filter=data.state_filter,
        industry_filter=data.industry_filter,
        cursor=data.cursor,
        limit=data.limit,
        mapping=data.mapping,
    )


@router.post("/discovery/employers", status_code=201)
def discover_from_jobs(db: DB, country: str = Query("IN", min_length=2, max_length=2)):
    return run_job_employer_discovery(db, country=country.upper())


@router.post("/discovery/directory/{source_id}", status_code=201)
async def discover_from_directory(source_id: RecordId, db: DB, country: str = Query("IN"), cursor: str | None = None):
    client = SafeHttpClient(db=db)
    try:
        return await run_permitted_directory_discovery(db, source_id=source_id, client=client, country=country, cursor=cursor)
    except PermissionError as exc:
        raise HTTPException(409, str(exc)) from exc

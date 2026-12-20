"""Company discovery, streaming CSV/XLSX/JSON bulk import/export, website & career discovery APIs."""
from __future__ import annotations

import asyncio
from collections import defaultdict
from datetime import datetime
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from fastapi import APIRouter, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy import func, select

from ..ats.registry import supported_platform_catalog
from ..common import DB, Pages, Search, paginate, require
from ..database import ROOT, now, open_session
from ..discovery.batch import (
    create_discovery_batch,
    execute_discovery_batch,
    export_batch_report,
    retry_failed_batch_items,
)
from ..discovery.career_finder import discover_career_pages
from ..discovery.engine import (
    run_authorized_dataset_discovery,
    run_job_employer_discovery,
    run_permitted_directory_discovery,
)
from ..discovery.enrichment import clean_display_name, run_offline_enrichment
from ..discovery.importer import (
    MAX_UPLOAD_BYTES,
    detect_format,
    preview_import,
    run_import_job_sync,
    safe_import_path,
    stream_company_export,
)
from ..discovery.india_geo import INDIAN_STATES_AND_UTS, INDUSTRIES
from ..discovery.permissions_finder import discover_source_permission_evidence
from ..discovery.priority import get_priority_weights, recompute_all_company_priorities, save_priority_weights
from ..discovery.website_finder import upsert_website_candidate, verify_company_website
from ..models import (
    CareerSite,
    Company,
    CompanyDiscoveryRun,
    CompanyImportJob,
    CompanyWebsiteCandidate,
    DiscoveryBatch,
    DiscoveryBatchItem,
    Permission,
    Source,
)
from ..net import SafeHttpClient
from ..review import log
from ..safety import is_host_blocked, website
from ..schemas import (
    BatchItemReviewIn,
    BulkWebsiteVerifyIn,
    CareerDiscoverIn,
    CompanyMergeIn,
    DatasetDiscoveryIn,
    DiscoveryBatchIn,
    ImportMappingIn,
    Input,
    PriorityWeightsIn,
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
        "company_statuses": ["discovered", "verified", "actively_hiring", "quarantined"],
        "website_statuses": [
            "unknown",
            "candidate",
            "under_review",
            "verified",
            "rejected",
            "inactive",
            "suspicious",
            "unreachable",
            "invalid",
        ],
        "priority_tiers": ["P0", "P1", "P2", "P3", "P4"],
    }


@router.get("/discovery/overview")
def discovery_overview(db: DB):
    def count_where(model, *cond):
        return int(db.scalar(select(func.count()).select_from(model).where(*cond)) or 0)

    ws_rows = db.execute(select(Company.website_status, func.count()).group_by(Company.website_status)).all()
    ws_counts = {str(k): int(v) for k, v in ws_rows}
    tier_rows = db.execute(select(Company.priority_tier, func.count()).group_by(Company.priority_tier)).all()
    tier_counts = {str(k): int(v) for k, v in tier_rows}
    ats_rows = db.execute(
        select(CareerSite.ats_provider, func.count())
        .where(CareerSite.ats_provider.is_not(None), CareerSite.discovery_method != "rejected")
        .group_by(CareerSite.ats_provider)
    ).all()
    perm_queue = db.execute(
        select(Source.id, Source.name, Source.host, Source.status, Source.enabled, Permission.evidence_quality, Permission.robots_status, Permission.discovered_policy_url, Permission.terms_summary, Permission.revoked_at)
        .outerjoin(Permission, Permission.source_id == Source.id)
        .where((Permission.evidence_quality.in_(("robots_only", "terms_documented", "unverified"))) | (Permission.id.is_(None)))
        .order_by(Source.id.desc())
        .limit(40)
    ).all()
    return {
        "total_companies": count_where(Company),
        "verified_websites": ws_counts.get("verified", 0),
        "candidate_websites": ws_counts.get("candidate", 0),
        "under_review_websites": ws_counts.get("under_review", 0),
        "unknown_websites": ws_counts.get("unknown", 0),
        "rejected_websites": ws_counts.get("rejected", 0) + ws_counts.get("invalid", 0) + ws_counts.get("inactive", 0) + ws_counts.get("suspicious", 0),
        "unreachable_websites": ws_counts.get("unreachable", 0),
        "website_status_breakdown": ws_counts,
        "verified_career_pages": count_where(
            CareerSite, CareerSite.verification_status == "verified", CareerSite.discovery_method != "rejected"
        ),
        "total_career_pages": count_where(CareerSite, CareerSite.discovery_method != "rejected"),
        "detected_ats_counts": {str(k): int(v) for k, v in ats_rows},
        "ats_platform_catalog": supported_platform_catalog(db),
        "tier_distribution": {t: tier_counts.get(t, 0) for t in ("P0", "P1", "P2", "P3", "P4")},
        "missing_indian_states": count_where(Company, Company.country == "IN", (Company.state.is_(None)) | (Company.state == "")),
        "failed_discovery_count": count_where(
            Company,
            (Company.last_discovery_error.is_not(None))
            | (Company.website_status.in_(("unreachable", "invalid", "rejected", "suspicious", "inactive"))),
        ),
        "permission_review_queue_count": count_where(
            Source, Source.enabled.is_(False), Source.status.in_(("candidate", "validated"))
        ),
        "permission_review_queue": [
            {
                "source_id": sid,
                "name": name,
                "host": host,
                "status": st,
                "enabled": en,
                "evidence_quality": eq or "none",
                "robots_status": rob or "unchecked",
                "discovered_policy_url": pol,
                "terms_summary": tsum,
                "revoked": rev is not None,
            }
            for sid, name, host, st, en, eq, rob, pol, tsum, rev in perm_queue
        ],
    }


@router.post("/companies/enrich-offline")
def enrich_companies_offline(db: DB, limit: int | None = Query(None, ge=1, le=50000)):
    return run_offline_enrichment(db, limit=limit)


@router.post("/priority/recompute")
def recompute_priorities(db: DB, limit: int | None = Query(None, ge=1, le=50000)):
    return recompute_all_company_priorities(db, limit=limit)


@router.get("/priority/weights")
def get_weights(db: DB):
    return get_priority_weights(db)


@router.put("/priority/weights")
def update_weights(data: PriorityWeightsIn, db: DB):
    return save_priority_weights(db, data.model_dump())


@router.get("/companies/duplicates")
def list_duplicate_companies(db: DB, limit: int = Query(50, ge=1, le=200)):
    by_name: dict[str, list[Company]] = defaultdict(list)
    by_domain: dict[str, list[Company]] = defaultdict(list)
    by_reg: dict[str, list[Company]] = defaultdict(list)
    for comp in db.scalars(select(Company).where(Company.duplicate_of_company_id.is_(None)).order_by(Company.id)).yield_per(500):
        norm = clean_display_name(comp.display_name or comp.name).lower().strip()
        if norm:
            by_name[norm].append(comp)
        if comp.official_domain:
            by_domain[comp.official_domain.lower()].append(comp)
        if comp.registration_id:
            by_reg[comp.registration_id.upper()].append(comp)

    groups: list[dict] = []
    seen_keys: set[tuple[int, ...]] = set()
    for reason, buckets in (("same_domain", by_domain), ("same_registration_id", by_reg), ("same_display_name", by_name)):
        for match_val, items in buckets.items():
            if len(items) < 2:
                continue
            sig = tuple(sorted(c.id for c in items))
            if sig in seen_keys:
                continue
            seen_keys.add(sig)
            groups.append(
                {
                    "reason": reason,
                    "match_key": match_val,
                    "companies": [
                        {
                            "id": c.id,
                            "name": c.name,
                            "country": c.country,
                            "state": c.state,
                            "city": c.city,
                            "website_status": c.website_status,
                            "official_domain": c.official_domain,
                            "registration_id": c.registration_id,
                            "priority_score": c.priority_score,
                        }
                        for c in items
                    ],
                }
            )
            if len(groups) >= limit:
                return {"groups": groups, "total": len(groups)}
    return {"groups": groups, "total": len(groups)}


@router.post("/companies/{key}/merge")
def merge_duplicate_company(key: RecordId, data: CompanyMergeIn, db: DB):
    dup = require(db, Company, key)
    canon = require(db, Company, data.canonical_company_id)
    if dup.id == canon.id:
        raise HTTPException(422, "Cannot merge a company into itself")
    dup.duplicate_of_company_id = canon.id
    dup.company_status = "quarantined"
    dup.quarantine_reason = f"Merged duplicate into company #{canon.id}: {data.reason}"[:500]
    log(db, "company", dup.id, "merge_duplicate", str(dup.id), str(canon.id), reason=data.reason)
    db.commit()
    return {"duplicate_id": dup.id, "canonical_company_id": canon.id, "company_status": dup.company_status}


@router.get("/companies/{key}/candidates")
def get_company_candidates(key: RecordId, db: DB):
    comp = require(db, Company, key)
    cands = db.scalars(
        select(CompanyWebsiteCandidate)
        .where(CompanyWebsiteCandidate.company_id == comp.id)
        .order_by(CompanyWebsiteCandidate.confidence_score.desc(), CompanyWebsiteCandidate.id.desc())
    ).all()
    return {
        "company_id": comp.id,
        "company_name": comp.name,
        "website_status": comp.website_status,
        "priority_score": comp.priority_score,
        "priority_tier": comp.priority_tier,
        "priority_reasons": json.loads(comp.priority_reasons_json) if comp.priority_reasons_json else [],
        "candidates": [
            {
                "id": c.id,
                "candidate_url": c.candidate_url,
                "normalized_domain": c.normalized_domain,
                "discovery_method": c.discovery_method,
                "evidence_source": c.evidence_source,
                "evidence_details": json.loads(c.evidence_details_json) if c.evidence_details_json else None,
                "confidence_score": c.confidence_score,
                "verification_status": c.verification_status,
                "rejection_reason": c.rejection_reason,
                "discovered_at": c.discovered_at,
                "last_verified_at": c.last_verified_at,
            }
            for c in cands
        ],
    }


@router.post("/companies/{key}/candidates")
async def add_and_check_company_candidate(key: RecordId, data: WebsiteVerifyIn, db: DB):
    comp = require(db, Company, key)
    client = SafeHttpClient(db=db)
    return await verify_company_website(
        db,
        comp,
        client,
        candidate_url=data.candidate_url,
        use_wikidata=data.use_wikidata,
        discovery_method="manual_candidate",
        evidence_source="operator_input",
    )


@router.post("/companies/{key}/candidates/{cand_id}/decide")
def decide_company_candidate(key: RecordId, cand_id: RecordId, db: DB, data: Input, approve: bool = Query(...), reason: str = Query(..., min_length=6)):
    comp = require(db, Company, key)
    cand = require(db, CompanyWebsiteCandidate, cand_id)
    if cand.company_id != comp.id:
        raise HTTPException(404, "Candidate does not belong to this company")
    host = urlsplit(cand.candidate_url).hostname
    if approve and (not host or is_host_blocked(db, host)):
        raise HTTPException(409, "Candidate domain is invalid or blocked")
    if approve and (
        not cand.last_verified_at or comp.website != cand.candidate_url or not comp.last_verified_at
        or not comp.verification_evidence or "HTTP 200 at" not in comp.verification_evidence
        or "conflict" in comp.verification_evidence.lower()
        or comp.company_status == "quarantined" or cand.verification_status not in ("candidate", "under_review")
    ):
        raise HTTPException(409, "Check this website and resolve identity conflicts before approval")
    if approve:
        collision = db.scalar(
            select(Company.id).where(
                Company.id != comp.id,
                Company.duplicate_of_company_id.is_(None),
                (Company.website == cand.candidate_url) | (Company.official_domain == host),
            )
        )
        if collision:
            raise HTTPException(409, f"Domain already claimed by company #{collision}")
        cand.verification_status = "verified"
        cand.rejection_reason = None
        comp.website = cand.candidate_url
        comp.official_domain = host
        comp.website_status = "verified"
        if comp.company_status == "discovered":
            comp.company_status = "verified"
        comp.verification_evidence = f"Operator confirmed candidate #{cand.id}: {reason}"
        comp.last_verified_at = now()
    else:
        cand.verification_status = "rejected"
        cand.rejection_reason = reason[:500]
    cand.last_verified_at = now()
    log(db, "company", comp.id, "candidate_decision", cand.candidate_url, cand.verification_status, reason=reason)
    db.commit()
    return {"company_id": comp.id, "candidate_id": cand.id, "verification_status": cand.verification_status}


@router.post("/sources/{key}/discover-permission")
async def discover_source_permission(key: RecordId, db: DB):
    src = require(db, Source, key)
    client = SafeHttpClient(db=db)
    return await discover_source_permission_evidence(db, src, client)


@router.get("/discovery/batches")
def list_discovery_batches(db: DB, pages: Pages):
    return paginate(db, select(DiscoveryBatch).order_by(DiscoveryBatch.id.desc()), pages)


@router.post("/discovery/batches", status_code=201)
async def create_and_maybe_run_batch(data: DiscoveryBatchIn, db: DB):
    batch = create_discovery_batch(
        db,
        name=data.name,
        batch_size=data.batch_size,
        max_requests=data.max_requests,
        max_duration_seconds=data.max_duration_seconds,
        company_ids=data.company_ids,
        use_wikidata=data.use_wikidata,
        require_candidate=data.require_candidate,
        discover_careers=data.discover_careers,
        discover_permissions=data.discover_permissions,
    )
    if data.run_immediately:
        return await execute_discovery_batch(db, batch.id)
    return batch


@router.get("/discovery/batches/{batch_id}")
def get_discovery_batch(batch_id: RecordId, db: DB):
    batch = require(db, DiscoveryBatch, batch_id)
    rows = db.execute(
        select(DiscoveryBatchItem, Company)
        .join(Company, Company.id == DiscoveryBatchItem.company_id)
        .where(DiscoveryBatchItem.batch_id == batch.id)
        .order_by(DiscoveryBatchItem.sequence_no, DiscoveryBatchItem.id)
    ).all()
    return {
        "batch": {col.name: getattr(batch, col.name) for col in DiscoveryBatch.__table__.columns},
        "items": [
            {
                "id": it.id,
                "company_id": comp.id,
                "company_name": comp.name,
                "state": comp.state,
                "city": comp.city,
                "industry": comp.industry,
                "priority_score": comp.priority_score,
                "priority_tier": comp.priority_tier,
                "sequence_no": it.sequence_no,
                "status": it.status,
                "attempt_count": it.attempt_count,
                "requests_used": it.requests_used,
                "website_result": it.website_result,
                "career_pages_found": it.career_pages_found,
                "ats_detected": it.ats_detected,
                "permission_status": it.permission_status,
                "reviewed": it.reviewed,
                "error_message": it.error_message,
                "request_log": json.loads(it.request_log_json) if it.request_log_json else [],
            }
            for it, comp in rows
        ],
    }


@router.post("/discovery/batches/{batch_id}/start")
@router.post("/discovery/batches/{batch_id}/resume")
async def run_or_resume_batch(batch_id: RecordId, db: DB, _: Input | None = None):
    batch = require(db, DiscoveryBatch, batch_id)
    if batch.status == "paused":
        batch.status = "queued"
        db.commit()
    return await execute_discovery_batch(db, batch.id)


@router.post("/discovery/batches/{batch_id}/pause")
def pause_discovery_batch(batch_id: RecordId, db: DB, _: Input | None = None):
    batch = require(db, DiscoveryBatch, batch_id)
    if batch.status in ("completed", "cancelled"):
        raise HTTPException(409, f"Cannot pause a {batch.status} batch")
    batch.status = "paused"
    db.commit()
    return batch


@router.post("/discovery/batches/{batch_id}/cancel")
def cancel_discovery_batch(batch_id: RecordId, db: DB, _: Input | None = None):
    batch = require(db, DiscoveryBatch, batch_id)
    if batch.status == "completed":
        raise HTTPException(409, "Batch already completed")
    batch.status = "cancelled"
    batch.finished_at = now()
    db.commit()
    return batch


@router.post("/discovery/batches/{batch_id}/retry-failed")
def retry_discovery_batch(batch_id: RecordId, db: DB, _: Input | None = None):
    require(db, DiscoveryBatch, batch_id)
    return retry_failed_batch_items(db, batch_id)


@router.post("/discovery/batches/{batch_id}/items/{item_id}/skip")
def skip_batch_item(batch_id: RecordId, item_id: RecordId, db: DB, _: Input | None = None):
    batch = require(db, DiscoveryBatch, batch_id)
    item = require(db, DiscoveryBatchItem, item_id)
    if item.batch_id != batch.id:
        raise HTTPException(404, "Batch item not found")
    item.status = "skipped"
    item.error_message = "Skipped by operator"
    batch.skipped_count = (batch.skipped_count or 0) + 1
    db.commit()
    return item


@router.post("/discovery/batches/{batch_id}/items/{item_id}/review")
def review_batch_item(batch_id: RecordId, item_id: RecordId, data: BatchItemReviewIn, db: DB):
    batch = require(db, DiscoveryBatch, batch_id)
    item = require(db, DiscoveryBatchItem, item_id)
    if item.batch_id != batch.id:
        raise HTTPException(404, "Batch item not found")
    item.reviewed = data.reviewed
    if data.reviewed and item.status in ("completed", "failed", "skipped"):
        item.status = "reviewed"
    if data.note:
        item.error_message = data.note[:500]
    db.commit()
    return item


@router.get("/discovery/batches/{batch_id}/export")
def export_discovery_batch_endpoint(batch_id: RecordId, db: DB, fmt: str = Query("json", pattern="^(csv|json)$")):
    require(db, DiscoveryBatch, batch_id)
    mime, body = export_batch_report(db, batch_id, fmt=fmt)
    return Response(
        content=body,
        media_type=mime,
        headers={"Content-Disposition": f'attachment; filename="discovery-batch-{batch_id}.{fmt}"'},
    )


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

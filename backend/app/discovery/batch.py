"""Controlled, resumable, budget-bounded company discovery & verification batch runner."""
from __future__ import annotations

import csv
import io
import json
import time
from datetime import timedelta
from urllib.parse import urlsplit

from sqlalchemy import select

from ..database import now
from ..models import (
    AppSettings,
    CareerSite,
    Company,
    DiscoveryBatch,
    DiscoveryBatchItem,
    Source,
)
from ..net import AccessRestrictedError, BudgetExceededError, SafeHttpClient, SSRFBlockedError
from ..review import log
from ..safety import website, is_host_blocked
from .career_finder import discover_career_pages
from .permissions_finder import discover_source_permission_evidence
from .priority import score_single_company
from .website_finder import verify_company_website

MAX_ITEM_ATTEMPTS = 3


def supported_target(db, company):
    if (not company or not company.website or company.company_status == "quarantined"
            or company.duplicate_of_company_id or company.website_status not in ("unknown", "candidate", "verified")):
        return False
    try:
        return not is_host_blocked(db, urlsplit(website(company.website)).hostname)
    except ValueError:
        return False


def select_batch_companies(
    db, *, batch_size: int = 25, company_ids: list[int] | None = None, require_candidate: bool = True,
) -> list[Company]:
    """All entry points require a candidate, even for explicit selections and legacy clients."""
    stmt = select(Company).where(
        Company.website.is_not(None),
        Company.company_status != "quarantined",
        Company.duplicate_of_company_id.is_(None),
        Company.website_status.in_(("unknown", "candidate", "verified")),
        Company.discovery_attempts < MAX_ITEM_ATTEMPTS + 2,
    )
    if company_ids is not None:
        ordered = dict.fromkeys(company_ids)
        by_id = {c.id: c for c in db.scalars(stmt.where(Company.id.in_(ordered)))}
        rows = (by_id[i] for i in ordered if i in by_id)
    else:
        stmt = stmt.where((Company.discovery_cooldown_until.is_(None)) | (Company.discovery_cooldown_until <= now()))
        rows = db.scalars(stmt.order_by(Company.priority_score.desc(), Company.id.asc()))
    targets = []
    for c in rows:
        if supported_target(db, c):
            targets.append(c)
            if len(targets) >= min(50, batch_size):
                break
    return targets


def create_discovery_batch(
    db,
    *,
    name: str = "Phase 3.1C Pilot Batch",
    batch_size: int = 25,
    max_requests: int = 100,
    max_duration_seconds: int = 1200,
    company_ids: list[int] | None = None,
    use_wikidata: bool = False,
    require_candidate: bool = True,
    discover_careers: bool = True,
    discover_permissions: bool = True,
) -> DiscoveryBatch:
    targets = select_batch_companies(
        db, batch_size=batch_size, company_ids=company_ids, require_candidate=require_candidate
    )
    batch = DiscoveryBatch(
        name=name[:160],
        status="queued",
        batch_size=min(50, max(1, batch_size)),
        max_requests=min(200, max(1, max_requests)),
        max_duration_seconds=min(1800, max(10, max_duration_seconds)),
        use_wikidata=use_wikidata,
        discover_careers=discover_careers,
        discover_permissions=discover_permissions,
    )
    db.add(batch)
    db.flush()
    for seq, comp in enumerate(targets, start=1):
        db.add(
            DiscoveryBatchItem(
                batch_id=batch.id,
                company_id=comp.id,
                sequence_no=seq,
                status="pending",
            )
        )
    db.commit()
    return batch


async def execute_discovery_batch(
    db,
    batch_id: int,
    *,
    client: SafeHttpClient | None = None,
    linked_only: bool = False,
) -> DiscoveryBatch:
    """Execute or resume a bounded DiscoveryBatch with incremental commits and hard request/duration caps."""
    batch = db.get(DiscoveryBatch, batch_id)
    if batch is None:
        raise LookupError(f"Discovery batch #{batch_id} not found")
    if batch.status in ("completed", "cancelled"):
        return batch

    remaining_budget = max(0, batch.max_requests - (batch.requests_made or 0))
    if remaining_budget <= 0:
        batch.status = "stopped_budget"
        batch.stop_reason = f"Request budget reached ({batch.requests_made}/{batch.max_requests})"
        batch.finished_at = now()
        db.commit()
        return batch

    settings = db.get(AppSettings, 1)
    if settings and settings.emergency_stop:
        batch.status = "paused"
        batch.stop_reason = "Emergency stop is active"
        db.commit()
        return batch

    if client is None:
        client = SafeHttpClient(db=db, max_requests=remaining_budget)
    elif client._max_requests is None:
        client._max_requests = remaining_budget

    batch.status = "running"
    if batch.started_at is None:
        batch.started_at = now()
    batch.stop_reason = None
    db.commit()

    t0 = time.monotonic()
    items = list(
        db.scalars(
            select(DiscoveryBatchItem)
            .where(DiscoveryBatchItem.batch_id == batch.id, DiscoveryBatchItem.status.in_(("pending", "running")))
            .order_by(DiscoveryBatchItem.sequence_no, DiscoveryBatchItem.id)
        ).all()
    )

    host_last_seen: dict[str, float] = {}
    consecutive_restrictions = 0

    for item in items:
        db.refresh(batch)
        if batch.status in ("paused", "cancelled"):
            return batch
        settings = db.get(AppSettings, 1)
        if settings and settings.emergency_stop:
            batch.status = "paused"
            batch.stop_reason = "Stopped immediately by emergency stop"
            db.commit()
            return batch

        if (time.monotonic() - t0) >= batch.max_duration_seconds:
            batch.status = "stopped_budget"
            batch.stop_reason = f"Duration limit reached ({batch.max_duration_seconds}s)"
            batch.finished_at = now()
            db.commit()
            return batch

        if (batch.requests_made or 0) >= batch.max_requests:
            batch.status = "stopped_budget"
            batch.stop_reason = f"Request budget exhausted ({batch.requests_made}/{batch.max_requests})"
            batch.finished_at = now()
            db.commit()
            return batch

        comp = db.get(Company, item.company_id)
        if not supported_target(db, comp):
            item.status = "skipped"
            item.error_message = "No supported candidate or company unavailable"
            batch.skipped_count = (batch.skipped_count or 0) + 1
            batch.cursor_index = item.sequence_no
            db.commit()
            continue

        if comp.discovery_cooldown_until and comp.discovery_cooldown_until > now():
            item.status = "skipped"
            item.error_message = f"Domain/company cooldown until {comp.discovery_cooldown_until.isoformat()}"
            batch.skipped_count = (batch.skipped_count or 0) + 1
            batch.cursor_index = item.sequence_no
            db.commit()
            continue

        if item.attempt_count >= MAX_ITEM_ATTEMPTS:
            item.status = "failed"
            item.error_message = "Exceeded max retry attempts"
            batch.failed_count = (batch.failed_count or 0) + 1
            batch.cursor_index = item.sequence_no
            db.commit()
            continue

        # Simple intra-batch domain cooldown
        comp_host = (comp.official_domain or (urlsplit(comp.website).hostname if comp.website else "") or "").lower()
        if comp_host and comp_host in host_last_seen and (time.monotonic() - host_last_seen[comp_host]) < 1.0:
            # Skip hammering same host back-to-back within same second
            pass

        item.status = "running"
        item.attempt_count = (item.attempt_count or 0) + 1
        req_start_idx = client.request_count
        req_log_start = len(client.request_log)
        db.commit()

        try:
            ver_res = await verify_company_website(db, comp, client, use_wikidata=batch.use_wikidata)
            item.website_result = ver_res["website_status"]
            if ver_res.get("official_domain"):
                host_last_seen[str(ver_res["official_domain"]).lower()] = time.monotonic()

            if ver_res["website_status"] == "verified":
                batch.verified_count = (batch.verified_count or 0) + 1
                consecutive_restrictions = 0
                if batch.discover_careers and comp.website and client.request_count < batch.max_requests:
                    pages = await discover_career_pages(
                        db,
                        comp.website,
                        client,
                        company=comp,
                        save=True,
                        max_candidates=6,
                        linked_only=linked_only,
                    )
                    item.career_pages_found = len(pages)
                    ats_list = sorted({p["ats_provider"] for p in pages if p.get("ats_provider")})
                    item.ats_detected = ", ".join(ats_list)[:120] if ats_list else None

                if batch.discover_permissions and comp.official_domain and client.request_count < batch.max_requests:
                    src = db.scalar(select(Source).where(Source.host == comp.official_domain))
                    if src is None:
                        src_name = f"{comp.name} ({comp.official_domain})"[:155]
                        if db.scalar(select(Source.id).where(Source.name == src_name)):
                            src_name = f"{comp.name[:130]} ({comp.official_domain}) #{comp.id}"[:160]
                        src = Source(
                            name=src_name,
                            kind="official",
                            url=f"https://{comp.official_domain}/",
                            host=comp.official_domain,
                            enabled=False,
                            category_group="employer",
                            country=comp.country,
                            status="validated",
                            permitted_method="manual_only",
                            availability_status="reachable",
                            last_validated_at=now(),
                            validation_notes=f"Official company site for #{comp.id}; disabled awaiting terms review",
                        )
                        db.add(src)
                        db.flush()
                    perm_res = await discover_source_permission_evidence(
                        db,
                        src,
                        client,
                        homepage_html=ver_res.get("homepage_html"),
                        max_policy_pages=1 if linked_only else 2,
                        linked_only=linked_only,
                    )
                    item.permission_status = f"{perm_res['robots_status']}/{perm_res['evidence_quality']}"
                    score_single_company(db, comp, commit=False)
            elif ver_res["website_status"] in ("candidate", "under_review"):
                batch.candidate_count = (batch.candidate_count or 0) + 1
                consecutive_restrictions = 0
            elif ver_res["website_status"] in ("rejected", "suspicious", "inactive", "invalid"):
                batch.rejected_count = (batch.rejected_count or 0) + 1
                consecutive_restrictions = 0
            elif ver_res["website_status"] == "unknown":
                # No candidate source available (or Wikidata disallowed by robots.txt); not a crawl crash
                batch.skipped_count = (batch.skipped_count or 0) + 1
                consecutive_restrictions = 0
            else:
                batch.failed_count = (batch.failed_count or 0) + 1
                if "Access denied" in (ver_res.get("evidence") or "") or "robots.txt" in (ver_res.get("evidence") or ""):
                    consecutive_restrictions += 1

            used_now = client.request_count - req_start_idx
            item.requests_used = (item.requests_used or 0) + used_now
            existing_logs = json.loads(item.request_log_json) if item.request_log_json else []
            existing_logs.extend(client.request_log[req_log_start:])
            item.request_log_json = json.dumps(existing_logs[-50:])
            item.status = "completed"
            item.error_message = comp.last_discovery_error
            batch.requests_made = (batch.requests_made or 0) + used_now
            batch.processed_count = (batch.processed_count or 0) + 1
            batch.cursor_index = item.sequence_no
            db.commit()

            if consecutive_restrictions >= 5:
                batch.status = "stopped_security"
                batch.stop_reason = "Stopped due to repeated unexpected access restrictions across targets"
                batch.finished_at = now()
                db.commit()
                return batch
        except BudgetExceededError as exc:
            used_now = client.request_count - req_start_idx
            item.requests_used = (item.requests_used or 0) + used_now
            item.status = "pending"
            item.attempt_count = max(0, (item.attempt_count or 1) - 1)  # rewind uncharged attempt so resume retries cleanly
            batch.requests_made = (batch.requests_made or 0) + used_now
            batch.status = "stopped_budget"
            batch.stop_reason = str(exc)
            batch.finished_at = now()
            db.commit()
            return batch
        except Exception as exc:
            used_now = client.request_count - req_start_idx
            item.requests_used = (item.requests_used or 0) + used_now
            item.status = "failed"
            item.error_message = str(exc)[:500]
            comp.last_discovery_error = str(exc)[:500]
            comp.discovery_cooldown_until = now() + timedelta(hours=6)
            batch.requests_made = (batch.requests_made or 0) + used_now
            batch.failed_count = (batch.failed_count or 0) + 1
            batch.processed_count = (batch.processed_count or 0) + 1
            batch.cursor_index = item.sequence_no
            db.commit()

    db.refresh(batch)
    if batch.status == "running":
        batch.status = "completed"
        batch.finished_at = now()
        db.commit()
    return batch


def retry_failed_batch_items(db, batch_id: int) -> DiscoveryBatch:
    batch = db.get(DiscoveryBatch, batch_id)
    if batch is None:
        raise LookupError(f"Discovery batch #{batch_id} not found")
    failed = db.scalars(
        select(DiscoveryBatchItem).where(
            DiscoveryBatchItem.batch_id == batch_id,
            DiscoveryBatchItem.status == "failed",
            DiscoveryBatchItem.attempt_count < MAX_ITEM_ATTEMPTS,
        )
    ).all()
    for it in failed:
        it.status = "pending"
        it.error_message = None
        comp = db.get(Company, it.company_id)
        if comp:
            comp.discovery_cooldown_until = None
    if failed:
        batch.status = "paused"
        batch.stop_reason = None
        batch.finished_at = None
    db.commit()
    return batch


def export_batch_report(db, batch_id: int, fmt: str = "json") -> tuple[str, str]:
    batch = db.get(DiscoveryBatch, batch_id)
    if batch is None:
        raise LookupError(f"Discovery batch #{batch_id} not found")
    rows = db.execute(
        select(DiscoveryBatchItem, Company)
        .join(Company, Company.id == DiscoveryBatchItem.company_id)
        .where(DiscoveryBatchItem.batch_id == batch_id)
        .order_by(DiscoveryBatchItem.sequence_no, DiscoveryBatchItem.id)
    ).all()
    payload = [
        {
            "sequence_no": it.sequence_no,
            "company_id": comp.id,
            "company_name": comp.name,
            "country": comp.country,
            "state": comp.state,
            "city": comp.city,
            "industry": comp.industry,
            "priority_score": comp.priority_score,
            "priority_tier": comp.priority_tier,
            "item_status": it.status,
            "website_result": it.website_result or comp.website_status,
            "official_domain": comp.official_domain,
            "website": comp.website,
            "career_pages_found": it.career_pages_found,
            "ats_detected": it.ats_detected,
            "permission_status": it.permission_status,
            "requests_used": it.requests_used,
            "reviewed": it.reviewed,
            "error_message": it.error_message,
        }
        for it, comp in rows
    ]
    if fmt == "csv":
        buf = io.StringIO()
        fieldnames = list(payload[0].keys()) if payload else ["company_id", "company_name", "item_status"]
        writer = csv.DictWriter(buf, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(payload)
        return "text/csv; charset=utf-8", buf.getvalue()
    return "application/json; charset=utf-8", json.dumps(
        {
            "batch": {
                "id": batch.id,
                "name": batch.name,
                "status": batch.status,
                "requests_made": batch.requests_made,
                "max_requests": batch.max_requests,
                "processed_count": batch.processed_count,
                "verified_count": batch.verified_count,
                "candidate_count": batch.candidate_count,
                "rejected_count": batch.rejected_count,
                "failed_count": batch.failed_count,
                "skipped_count": batch.skipped_count,
                "stop_reason": batch.stop_reason,
            },
            "items": payload,
        },
        indent=2,
        default=str,
    )

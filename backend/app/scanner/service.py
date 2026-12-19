"""Smart Website Scanner execution, pause/resume/cancel and manual approval to pending drafts."""
from __future__ import annotations

import asyncio
import json
from urllib.parse import urlsplit

from sqlalchemy import select

from ..ats.registry import collect_from_url
from ..database import now, open_session
from ..discovery.career_finder import discover_career_pages
from ..extraction.dedup import find_duplicate_job, save_candidate_to_drafts
from ..extraction.normalizer import (
    ExtractedJobData,
    canonicalize_url,
    classify_non_vacancy_candidate,
    normalize_extracted_job,
)
from ..extraction.summary import generate_job_summary
from ..models import Company, Scan, ScanExtractedJob, ScanJob, Source
from ..net import AccessRestrictedError, SafeHttpClient, SSRFBlockedError
from ..safety import can_automate_source, is_host_blocked, website

# Cooperative worker pools (bounded for 8GB RAM: 4 HTTP workers, 1 browser worker)
HTTP_SEMAPHORE = asyncio.Semaphore(4)
BROWSER_SEMAPHORE = asyncio.Semaphore(1)


def collection_target(source: Source) -> str:
    # Existing pilot grants identify a root domain, but only the feed/API was piloted.
    return {
        ("https://himalayas.app/", "api"): "https://himalayas.app/jobs/api?limit=10",
        ("https://weworkremotely.com/", "rss"): "https://weworkremotely.com/remote-jobs.rss",
    }.get((source.url, source.permitted_method), source.url)


def _ensure_url_allowed(db, url: str, *, source_id: int | None, operator_confirmed: bool) -> tuple[str, int | None, int]:
    clean = website(url)
    host = (urlsplit(clean).hostname or "").lower()
    if is_host_blocked(db, host):
        raise SSRFBlockedError(f"Domain {host} is blocked")

    matched_source = db.get(Source, source_id) if source_id else db.scalar(select(Source).where(Source.host == host))
    rpm = 10
    if matched_source is not None:
        if matched_source.host != host:
            raise PermissionError("The grant does not cover this host")
        if matched_source.status in {"blocked", "restricted"} or matched_source.permitted_method == "external_search_link":
            raise PermissionError(f"Source {matched_source.name} is restricted; use external search links")
        if matched_source.permission is not None:
            rpm = matched_source.permission.rate_limit_rpm
            if source_id is not None and not matched_source.permission.collection_allowed:
                raise PermissionError(f"Source {matched_source.name} lacks collection permission")
        if source_id is not None or matched_source.permission is not None:
            can_automate_source(db, matched_source.id)
            if matched_source.permitted_method in ("api", "rss", "ats_api") and clean != collection_target(matched_source):
                raise PermissionError("Use the approved API, board or feed address")
        elif not operator_confirmed and (not matched_source.enabled or not matched_source.permission or not matched_source.permission.collection_allowed):
            raise PermissionError(f"Source {matched_source.name} is not enabled/permitted for scanning")
        return clean, matched_source.id, rpm

    if not operator_confirmed:
        raise PermissionError("Confirm collection permission or select an enabled, permitted source before scanning")
    return clean, None, rpm


def _ensure_ad_hoc_source(db, target_url: str, *, company_id: int | None = None) -> Source:
    """Create or reuse an un-enabled official/candidate source record when saving manually approved scanner items."""
    host = (urlsplit(target_url).hostname or "").lower()
    existing = db.scalar(select(Source).where(Source.host == host))
    if existing is not None:
        return existing
    comp = db.get(Company, company_id) if company_id else None
    base = (comp.name if comp else host)[:140]
    name = base
    idx = 2
    while db.scalar(select(Source.id).where(Source.name == name)):
        name = f"{base[:135]} #{idx}"
        idx += 1
    src = Source(
        name=name,
        kind="official",
        url=f"https://{host}/",
        host=host,
        enabled=False,
        category_group="employer",
        country=comp.country if comp else "IN",
        status="validated",
        permitted_method="manual_only",
        availability_status="reachable",
        validation_notes="Created during manual approval of Smart Website Scanner preview",
    )
    db.add(src)
    db.flush()
    return src


async def run_scan_job(
    scan_job_id: int,
    *,
    client_factory=None,
    auto_stage_drafts: bool = False,
) -> ScanJob:
    """Execute a ScanJob cooperatively with pause/resume/cancel and SSRF/permission rechecks per URL."""
    with open_session() as db:
        job = db.get(ScanJob, scan_job_id)
        if job is None:
            raise ValueError(f"ScanJob {scan_job_id} not found")
        if job.status in ("completed", "cancelled"):
            return job
        urls: list[str] = json.loads(job.target_urls_json or "[]")
        job.total_urls = len(urls)
        job.status = "running"
        job.updated_at = now()
        db.commit()

        start_idx = job.cursor_index
        source_id = job.source_id
        company_id = job.company_id
        operator_confirmed = job.operator_confirmed_permission
        use_playwright = job.use_playwright

    client = client_factory() if client_factory else None
    owns_client = client is None

    note_parts: list[str] = []

    try:
        for idx in range(start_idx, len(urls)):
            with open_session() as db:
                current = db.get(ScanJob, scan_job_id)
                if current is None:
                    return current
                if current.status in ("paused", "cancelled"):
                    return current
                settings_row = db.execute(select(Source).limit(1)).first()  # keep connection fresh
                from ..models import AppSettings

                app_cfg = db.get(AppSettings, 1)
                if app_cfg and app_cfg.emergency_stop:
                    current.status = "cancelled"
                    current.notes = "Stopped by emergency stop"
                    current.updated_at = now()
                    db.commit()
                    return current

            raw_url = urls[idx]
            active_client = client
            if active_client is None:
                with open_session() as db:
                    active_client = SafeHttpClient(db=db)

            try:
                with open_session() as db:
                    clean_url, resolved_source_id, rpm = _ensure_url_allowed(
                        db,
                        raw_url,
                        source_id=source_id,
                        operator_confirmed=operator_confirmed,
                    )
                    comp_obj = db.get(Company, company_id) if company_id else None
                    comp_name = comp_obj.name if comp_obj else None
                    src_obj = db.get(Source, resolved_source_id) if resolved_source_id else None
                    src_name = src_obj.name if src_obj else (urlsplit(clean_url).hostname or "Scanned website")
                    pw_allowed = bool(
                        use_playwright
                        and app_cfg.browser_worker_limit == 1 and src_obj is not None
                        and src_obj.permission and src_obj.permission.playwright_allowed
                    )

                # Discover career pages / ATS boards when scanning a root company site
                discovered_targets = [clean_url]
                career_count = 0
                if urlsplit(clean_url).path in ("", "/") and comp_obj and comp_obj.website_status == "verified" and comp_obj.website == clean_url:
                    async with HTTP_SEMAPHORE:
                        with open_session() as db:
                            pages = await discover_career_pages(
                                db,
                                clean_url,
                                active_client if not owns_client else SafeHttpClient(db=db),
                                company=db.get(Company, company_id) if company_id else None,
                                save=False,
                                max_candidates=6,
                            )
                    career_count = len(pages)
                    for p in pages:
                        if urlsplit(p["url"]).hostname == urlsplit(clean_url).hostname and p["url"] not in discovered_targets and (p["ats_provider"] or p["has_job_posting_schema"] or p["page_type"] == "rss_feed"):
                            discovered_targets.append(p["url"])

                extracted_all: list[ExtractedJobData] = []
                detected_methods: list[str] = []
                rejected_all: list[dict[str, str]] = []
                for tgt in discovered_targets[:4]:
                    sem = BROWSER_SEMAPHORE if pw_allowed else HTTP_SEMAPHORE
                    async with sem:
                        res = await collect_from_url(
                            tgt,
                            active_client,
                            company_name=comp_name,
                            rpm=rpm,
                            limit=50,
                            use_playwright=pw_allowed,
                        )
                    detected_methods.append(res["method"])
                    extracted_all.extend(res["jobs"])
                    rejected_all.extend(res.get("rejected_diagnostics") or [])

                # Deduplicate within this scan batch & check DB duplicates
                seen_apply: set[str] = set()
                saved_now = 0
                dups_now = 0
                extracted_now = 0
                rejected_now = 0

                with open_session() as db:
                    sj = db.get(ScanJob, scan_job_id)
                    if sj is None or sj.status in ("paused", "cancelled"):
                        return sj
                    for item in extracted_all:
                        bad = classify_non_vacancy_candidate(
                            title=item.title,
                            apply_url=item.apply_url,
                            company_name=item.company_name,
                            location=item.location,
                            description=item.description,
                            page_type=item.page_type,
                            requisition_id=item.requisition_id,
                            posted_at=item.posted_at,
                            has_job_signals=True,
                        )
                        if bad is not None:
                            rejected_now += 1
                            rejected_all.append({"title": item.title[:120], "url": item.apply_url[:300], "code": bad[0], "reason": bad[1]})
                            continue
                        canon = item.canonical_apply_url
                        if canon in seen_apply:
                            continue
                        seen_apply.add(canon)
                        extracted_now += 1
                        dup_match = find_duplicate_job(
                            db,
                            company_id=company_id,
                            apply_url=item.apply_url,
                            title=item.title,
                            location=item.location,
                            description=item.description,
                            requisition_id=item.requisition_id,
                            dedup_fingerprint=item.dedup_fingerprint,
                        )
                        if dup_match is not None:
                            dups_now += 1
                        summary = generate_job_summary(
                            title=item.title,
                            company_name=item.company_name,
                            location=item.location,
                            country=item.country,
                            work_mode=item.work_mode,
                            employment_type=item.employment_type,
                            apply_url=item.apply_url,
                            source_name=src_name,
                            source_url=item.source_url,
                            location_city=item.location_city,
                            location_state=item.location_state,
                            is_fresher=item.is_fresher,
                            qualification=item.qualification,
                            graduation_batch=item.graduation_batch,
                            skills=item.skills,
                            experience_text=item.experience_text,
                            salary_text=item.salary_text,
                            salary_min=item.salary_min,
                            salary_max=item.salary_max,
                            salary_currency=item.salary_currency,
                            vacancy_count=item.vacancy_count,
                            deadline=item.deadline,
                        )

                        saved_job_id = None
                        review_status = "duplicate" if dup_match is not None else "preview"
                        if auto_stage_drafts and resolved_source_id is not None:
                            saved_job, created_new = save_candidate_to_drafts(
                                db,
                                data=item,
                                source_id=resolved_source_id,
                                company_id=company_id,
                                extraction_method=",".join(dict.fromkeys(detected_methods))[:32] or "scanner",
                            )
                            saved_job_id = saved_job.id
                            if created_new:
                                saved_now += 1
                                review_status = "saved"
                            else:
                                review_status = "duplicate"

                        db.add(
                            ScanExtractedJob(
                                scan_job_id=scan_job_id,
                                source_id=resolved_source_id,
                                company_id=company_id,
                                source_url=item.source_url,
                                page_type=item.page_type,
                                ats_provider=item.ats_provider,
                                company_name=item.company_name,
                                title=item.title,
                                requisition_id=item.requisition_id,
                                location=item.location,
                                location_city=item.location_city,
                                location_state=item.location_state,
                                country=item.country,
                                work_mode=item.work_mode,
                                employment_type=item.employment_type,
                                is_fresher=item.is_fresher,
                                salary_min=item.salary_min,
                                salary_max=item.salary_max,
                                salary_currency=item.salary_currency,
                                salary_text=item.salary_text,
                                qualification=item.qualification,
                                required_qualification=item.required_qualification,
                                preferred_qualification=item.preferred_qualification,
                                remote_scope=item.remote_scope,
                                eligibility_countries=item.eligibility_countries,
                                experience_text=item.experience_text,
                                experience_min_years=item.experience_min_years,
                                experience_max_years=item.experience_max_years,
                                skills_json=json.dumps(item.skills),
                                graduation_batch=item.graduation_batch,
                                vacancy_count=item.vacancy_count,
                                description=item.description,
                                generated_summary=summary,
                                apply_url=item.apply_url,
                                canonical_apply_url=canon,
                                posted_at=item.posted_at,
                                deadline=item.deadline,
                                dedup_fingerprint=item.dedup_fingerprint,
                                duplicate_of_job_id=dup_match.job.id if dup_match else None,
                                review_status=review_status,
                                saved_job_id=saved_job_id,
                                raw_json=json.dumps(item.raw_data, default=str)[:32000],
                            )
                        )

                    sj.career_pages_found += career_count
                    sj.jobs_extracted += extracted_now
                    sj.jobs_duplicates += dups_now
                    sj.jobs_saved += saved_now
                    sj.jobs_rejected += len(rejected_all)
                    if rejected_all:
                        existing_diag = json.loads(sj.rejection_diagnostics_json or "[]")
                        sj.rejection_diagnostics_json = json.dumps((existing_diag + rejected_all)[:100])
                    sj.processed_urls += 1
                    sj.cursor_index = idx + 1
                    sj.updated_at = now()
                    note_parts.append(
                        f"{clean_url}: methods={','.join(dict.fromkeys(detected_methods))} extracted={extracted_now} rejected={len(rejected_all)}"
                    )

                    if resolved_source_id is not None:
                        src_rec = db.get(Source, resolved_source_id)
                        if src_rec is not None:
                            src_rec.last_scanned_at = now()
                        db.add(
                            Scan(
                                source_id=resolved_source_id,
                                scan_job_id=scan_job_id,
                                result="success",
                                found=extracted_now,
                                extracted_count=extracted_now,
                                duplicates_count=dups_now,
                                saved_count=saved_now,
                                notes=f"Scanned {clean_url} ({','.join(dict.fromkeys(detected_methods))})"[:1900],
                            )
                        )
                    db.commit()

            except (SSRFBlockedError, AccessRestrictedError, PermissionError) as exc:
                with open_session() as db:
                    sj = db.get(ScanJob, scan_job_id)
                    if sj:
                        sj.error_count += 1
                        sj.processed_urls += 1
                        sj.cursor_index = idx + 1
                        sj.updated_at = now()
                        note_parts.append(f"{raw_url}: blocked/skipped ({exc})")
                        if sj.source_id is not None:
                            db.add(
                                Scan(
                                    source_id=sj.source_id,
                                    scan_job_id=scan_job_id,
                                    result="skipped",
                                    found=0,
                                    notes=str(exc)[:1900],
                                    error_message=str(exc),
                                )
                            )
                        db.commit()
            except Exception as exc:
                with open_session() as db:
                    sj = db.get(ScanJob, scan_job_id)
                    if sj:
                        sj.error_count += 1
                        sj.processed_urls += 1
                        sj.cursor_index = idx + 1
                        sj.updated_at = now()
                        note_parts.append(f"{raw_url}: error ({exc})")
                        if sj.source_id is not None:
                            db.add(
                                Scan(
                                    source_id=sj.source_id,
                                    scan_job_id=scan_job_id,
                                    result="failed",
                                    found=0,
                                    notes=f"Failed scanning {raw_url}"[:1900],
                                    error_message=str(exc),
                                )
                            )
                        db.commit()

        with open_session() as db:
            sj = db.get(ScanJob, scan_job_id)
            if sj and sj.status == "running":
                sj.status = "completed" if sj.error_count < max(1, sj.total_urls) or sj.jobs_extracted > 0 else "failed"
                sj.notes = "\n".join(note_parts)[:4000]
                sj.updated_at = now()
                db.commit()
            return sj
    except Exception as exc:
        with open_session() as db:
            sj = db.get(ScanJob, scan_job_id)
            if sj:
                sj.status = "failed"
                sj.notes = str(exc)
                sj.updated_at = now()
                db.commit()
            return sj


def approve_and_save_extracted_jobs(
    db,
    scan_job_id: int,
    *,
    extracted_ids: list[int] | None = None,
    source_id: int | None = None,
    company_id: int | None = None,
) -> dict[str, int]:
    """Manually approve previewed extracted jobs and save them into pending review queue (deduplicated)."""
    sj = db.get(ScanJob, scan_job_id)
    if sj is None:
        raise ValueError("Scan job not found")

    query = select(ScanExtractedJob).where(
        ScanExtractedJob.scan_job_id == scan_job_id,
        ScanExtractedJob.review_status.in_(("preview", "approved")),
    )
    if extracted_ids:
        query = query.where(ScanExtractedJob.id.in_(extracted_ids))
    items = db.scalars(query.order_by(ScanExtractedJob.id)).all()

    saved = 0
    duplicates = 0
    for item in items:
        eff_source_id = source_id or item.source_id or sj.source_id
        if eff_source_id is None:
            eff_source_id = _ensure_ad_hoc_source(db, item.source_url, company_id=company_id or item.company_id).id
        skills = json.loads(item.skills_json) if item.skills_json else []
        data = normalize_extracted_job(
            company_name=item.company_name,
            title=item.title,
            apply_url=item.apply_url,
            source_url=item.source_url,
            location=item.location,
            country=item.country,
            location_state=item.location_state,
            location_city=item.location_city,
            work_mode=item.work_mode,
            employment_type=item.employment_type,
            is_fresher=item.is_fresher,
            requisition_id=item.requisition_id,
            salary_min=item.salary_min,
            salary_max=item.salary_max,
            salary_currency=item.salary_currency,
            salary_text=item.salary_text,
            qualification=item.qualification,
            experience_text=item.experience_text,
            experience_min_years=item.experience_min_years,
            experience_max_years=item.experience_max_years,
            skills=skills,
            graduation_batch=item.graduation_batch,
            vacancy_count=item.vacancy_count,
            description=item.description,
            posted_at=item.posted_at,
            deadline=item.deadline,
            page_type=item.page_type,
            ats_provider=item.ats_provider,
            raw_data=json.loads(item.raw_json) if item.raw_json else {},
        )
        try:
            job, created_new = save_candidate_to_drafts(
                db,
                data=data,
                source_id=eff_source_id,
                company_id=company_id or item.company_id or sj.company_id,
                extraction_method=item.ats_provider or item.page_type,
            )
        except ValueError as exc:
            item.review_status = "rejected"
            item.rejection_code = "NON_VACANCY"
            item.rejection_reason = str(exc)[:500]
            continue
        item.saved_job_id = job.id
        if created_new:
            item.review_status = "saved"
            saved += 1
        else:
            item.duplicate_of_job_id = job.id
            item.review_status = "duplicate"
            duplicates += 1

    sj.jobs_saved += saved
    sj.jobs_duplicates += duplicates
    sj.updated_at = now()
    db.commit()
    return {"saved": saved, "duplicates": duplicates, "processed": len(items)}

"""Manual job entry, single/multi job URL import, and CSV/XLSX/JSON batch import with expiry & dedup checks."""
from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
from urllib.parse import urlsplit

from sqlalchemy import func, select

from ..database import now
from ..extraction.dedup import find_duplicate_job, infer_company_sector, resolve_or_create_company, save_candidate_to_drafts
from ..extraction.normalizer import (
    UNKNOWN_COUNTRY,
    classify_non_vacancy_candidate,
    normalize_extracted_job,
    parse_date_safe,
    parse_datetime_safe,
)
from ..extraction.summary import generate_job_summary
from ..models import Company, Job, JobImportBatch, Source
from ..review import log
from ..safety import is_host_blocked, local_eligible, local_visible, website
from .importer import detect_format, iter_rows

JOB_IMPORT_FIELDS = (
    "title",
    "company_name",
    "apply_url",
    "source_url",
    "location",
    "country",
    "location_state",
    "location_city",
    "work_mode",
    "employment_type",
    "job_category",
    "is_fresher",
    "qualification",
    "required_qualification",
    "preferred_qualification",
    "experience_text",
    "experience_min_years",
    "experience_max_years",
    "skills",
    "graduation_batch",
    "salary_text",
    "salary_min",
    "salary_max",
    "salary_currency",
    "requisition_id",
    "posted_at",
    "deadline",
    "description",
    "source_evidence",
)

JOB_COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "title": ("title", "job_title", "position", "role", "vacancy", "designation"),
    "company_name": ("company_name", "company", "employer", "organization", "org_name"),
    "apply_url": ("apply_url", "application_url", "url", "job_url", "apply_link"),
    "source_url": ("source_url", "origin_url", "reference_url", "career_url"),
    "location": ("location", "job_location", "city_country"),
    "country": ("country", "country_code", "iso_country"),
    "location_state": ("location_state", "state", "state_ut", "region"),
    "location_city": ("location_city", "city", "town"),
    "work_mode": ("work_mode", "mode", "remote_mode", "workplace_type"),
    "employment_type": ("employment_type", "job_type", "type", "commitment"),
    "job_category": ("job_category", "category", "department"),
    "is_fresher": ("is_fresher", "fresher", "entry_level"),
    "qualification": ("qualification", "education", "degree"),
    "experience_text": ("experience_text", "experience", "exp"),
    "skills": ("skills", "tags", "key_skills"),
    "graduation_batch": ("graduation_batch", "batch"),
    "salary_text": ("salary_text", "salary", "compensation"),
    "salary_min": ("salary_min", "min_salary"),
    "salary_max": ("salary_max", "max_salary"),
    "salary_currency": ("salary_currency", "currency"),
    "requisition_id": ("requisition_id", "req_id", "job_id", "external_id"),
    "posted_at": ("posted_at", "published_at", "posted_date", "date"),
    "deadline": ("deadline", "closing_date", "expiry_date", "last_date"),
    "description": ("description", "summary", "details"),
    "source_evidence": ("source_evidence", "evidence", "license", "provenance"),
}


def suggest_job_mapping(columns: list[str]) -> dict[str, str]:
    normalized = {
        col: col.strip().lower().replace("-", "_").replace(" ", "_")
        for col in columns
        if col and str(col).strip()
    }
    rev = {v: k for k, v in normalized.items()}
    mapping: dict[str, str] = {}
    for target, aliases in JOB_COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in rev:
                mapping[target] = rev[alias]
                break
    return mapping


def _extract_mapped_row(raw: dict, mapping: dict[str, str]) -> dict[str, str | None]:
    out: dict[str, str | None] = {}
    for target in JOB_IMPORT_FIELDS:
        col = mapping.get(target)
        val = raw.get(col) if col and col in raw else raw.get(target)
        if val is not None and str(val).strip() != "":
            out[target] = str(val).strip()
        else:
            out[target] = None
    return out


def _as_bool(raw: str | None) -> bool | None:
    if raw is None:
        return None
    low = raw.strip().lower()
    if low in ("1", "true", "yes", "y", "fresher"):
        return True
    if low in ("0", "false", "no", "n"):
        return False
    return None


def _as_float(raw: str | None) -> float | None:
    if not raw:
        return None
    try:
        return float(str(raw).replace(",", "").strip())
    except ValueError:
        return None


def _as_int(raw: str | None) -> int | None:
    if not raw:
        return None
    try:
        return int(float(str(raw).strip()))
    except ValueError:
        return None


def try_activate_local_job(db, job: Job, *, actor: str = "local_activation") -> bool:
    """Promote an eligible verified/pending vacancy into private localhost search ONLY if source permits local display."""
    from ..automation.feeds import FLOORS, valid_destination
    if job.source_url in FLOORS and job.ingestion_method in ("public_api", "scheduled_api", "ats:usajobs"):
        if not job.posted_at or not valid_destination(job.source_url, job.apply_url):
            return False
    prev_state = job.state
    if job.state not in ("pending", "verified"):
        return False
    if job.deadline and job.deadline < now().date():
        return False
    # Set candidate flags inside savepoint/flush check via local_eligible predicate
    old_scope = job.visibility_scope
    old_state = job.state
    old_ver = job.verified_at
    old_loc = job.local_published_at
    job.visibility_scope = "private_local"
    job.state = "verified"
    job.verified_at = job.verified_at or now()
    job.local_published_at = job.local_published_at or now()
    db.flush()
    ok = bool(db.scalar(select(Job.id).where(Job.id == job.id, local_visible())))
    if not ok:
        job.visibility_scope = old_scope
        job.state = old_state
        job.verified_at = old_ver
        job.local_published_at = old_loc
        db.flush()
        return False
    job.generated_summary = generate_job_summary(
        title=job.title,
        company_name=job.company.name if job.company else "",
        location=job.location,
        country=job.country,
        work_mode=job.work_mode,
        employment_type=job.employment_type,
        apply_url=job.apply_url,
        source_name=job.source.name if job.source else "",
        source_url=job.source_url or (job.source.url if job.source else None),
        location_city=job.location_city,
        location_state=job.location_state,
        is_fresher=bool(job.is_fresher),
        qualification=job.qualification,
        required_qualification=job.required_qualification,
        preferred_qualification=job.preferred_qualification,
        remote_scope=job.remote_scope,
        eligibility_countries=job.eligibility_countries,
        graduation_batch=job.graduation_batch,
        skills=job.skills,
        experience_text=job.experience_text,
        salary_text=job.salary_text,
        salary_min=job.salary_min,
        salary_max=job.salary_max,
        salary_currency=job.salary_currency,
        vacancy_count=job.vacancy_count,
        deadline=job.deadline,
        verified_at=job.verified_at,
    )
    log(db, "job", job.id, actor, prev_state, "verified", visibility_scope="private_local")
    return True


def _resolve_import_source(db, source_id: int | None, apply_url: str, source_url: str | None) -> Source:
    if source_id is not None:
        src = db.get(Source, source_id)
        if src is None:
            raise LookupError(f"Source #{source_id} not found")
        return src
    src_host = (urlsplit(source_url or apply_url).hostname or "").lower()
    if src_host:
        hit = db.scalar(select(Source).where(Source.host == src_host).order_by(Source.enabled.desc(), Source.id.asc()))
        if hit is not None:
            return hit
    # Fall back to first enabled approved manual_only source only if explicit fallback exists
    raise LookupError("Select a registered source matching the job's provenance before importing")


def validate_and_prepare_job_row(
    db,
    row: dict[str, str | None],
    *,
    default_source_id: int | None = None,
    default_evidence: str | None = None,
) -> tuple[dict | None, str | None]:
    """Validate manual/batch job row, rejecting blocked hosts, expired deadlines, missing evidence & non-vacancies."""
    title = (row.get("title") or "").strip()
    apply_raw = (row.get("apply_url") or "").strip()
    comp_name = (row.get("company_name") or "").strip()
    evidence = (row.get("source_evidence") or default_evidence or "").strip()
    if not title or len(title) < 2:
        return None, "Missing job title"
    if not apply_raw:
        return None, "Missing official application URL"
    if not evidence or len(evidence) < 4:
        return None, "Missing source evidence or attribution note"
    try:
        clean_apply = website(apply_raw)
    except ValueError as exc:
        return None, f"Invalid HTTPS apply URL ({exc})"
    apply_host = (urlsplit(clean_apply).hostname or "").lower()
    if is_host_blocked(db, apply_host):
        return None, f"Blocked host {apply_host}"

    raw_src_url = (row.get("source_url") or "").strip() or clean_apply
    try:
        clean_src = website(raw_src_url)
    except ValueError as exc:
        return None, f"Invalid source URL ({exc})"
    if is_host_blocked(db, urlsplit(clean_src).hostname or ""):
        return None, "Source host is blocked"

    deadline_dt = parse_date_safe(row.get("deadline"))
    if deadline_dt and deadline_dt < now().date():
        return None, f"EXPIRED_DEADLINE: Application deadline {deadline_dt.isoformat()} has already passed"

    bad = classify_non_vacancy_candidate(
        title=title,
        apply_url=clean_apply,
        company_name=comp_name,
        location=row.get("location") or "",
        description=row.get("description") or "",
        page_type="manual_entry",
        requisition_id=row.get("requisition_id"),
        posted_at=row.get("posted_at") or now(),
        has_job_signals=True,
    )
    if bad:
        return None, f"{bad[0]}: {bad[1]}"

    if not comp_name:
        comp_name = (apply_host.split(".")[0] or "Employer").replace("-", " ").title()

    src = _resolve_import_source(db, default_source_id, clean_apply, clean_src)
    if src.status == "blocked" or is_host_blocked(db, src.host):
        return None, f"Source host {src.host} is blocked"

    skills_list = [s.strip() for s in str(row.get("skills") or "").split(",") if s.strip()] or None
    extracted = normalize_extracted_job(
        company_name=comp_name,
        title=title,
        apply_url=clean_apply,
        source_url=clean_src,
        location=row.get("location") or "India",
        country=row.get("country"),
        location_state=row.get("location_state"),
        location_city=row.get("location_city"),
        work_mode=row.get("work_mode"),
        employment_type=row.get("employment_type"),
        is_fresher=_as_bool(row.get("is_fresher")),
        requisition_id=row.get("requisition_id"),
        salary_min=_as_float(row.get("salary_min")),
        salary_max=_as_float(row.get("salary_max")),
        salary_currency=row.get("salary_currency"),
        salary_text=row.get("salary_text"),
        qualification=row.get("qualification"),
        required_qualification=row.get("required_qualification"),
        preferred_qualification=row.get("preferred_qualification"),
        experience_text=row.get("experience_text"),
        experience_min_years=_as_int(row.get("experience_min_years")),
        experience_max_years=_as_int(row.get("experience_max_years")),
        skills=skills_list,
        graduation_batch=row.get("graduation_batch"),
        description=row.get("description") or f"{title} at {comp_name}",
        posted_at=parse_datetime_safe(row.get("posted_at")) or now(),
        deadline=deadline_dt,
        page_type="manual_entry",
        api_category=row.get("job_category"),
        raw_data={"manual_row": row, "evidence": evidence},
    )
    return {"extracted": extracted, "source_id": src.id, "evidence": evidence, "company_name": comp_name}, None


def preview_job_file(db, path: Path, file_format: str, *, mapping: dict[str, str] | None = None, limit: int = 100) -> dict:
    rows_raw: list[dict] = []
    total = 0
    for item in iter_rows(path, file_format):
        total += 1
        if len(rows_raw) < limit:
            rows_raw.append(item)
    headers = list(rows_raw[0].keys()) if rows_raw else []
    active_map = mapping or suggest_job_mapping(headers)
    preview_rows: list[dict] = []
    for idx, raw in enumerate(rows_raw, start=1):
        mapped = _extract_mapped_row(raw, active_map)
        dup_status = "new"
        apply_val = mapped.get("apply_url") or ""
        if apply_val:
            try:
                hit = find_duplicate_job(
                    db,
                    company_id=None,
                    apply_url=website(apply_val),
                    title=mapped.get("title") or "",
                    location=mapped.get("location") or "",
                    description=mapped.get("description") or "",
                    requisition_id=mapped.get("requisition_id"),
                )
                if hit is not None:
                    dup_status = f"duplicate ({hit.reason})"
            except ValueError:
                dup_status = "invalid_url"
        deadline_val = parse_date_safe(mapped.get("deadline"))
        expired = bool(deadline_val and deadline_val < now().date())
        preview_rows.append({"row": idx, "mapped": mapped, "duplicate": dup_status, "expired": expired})
    return {"headers": headers, "suggested_mapping": active_map, "estimated_total_rows": total, "preview": preview_rows}


def execute_job_file_import(
    db,
    batch_id: int,
    *,
    source_id: int | None = None,
    source_evidence: str | None = None,
    dry_run: bool = False,
    activate_local: bool = False,
    max_rows: int = 500,
) -> dict:
    batch = db.get(JobImportBatch, batch_id)
    if batch is None or not batch.file_path:
        raise LookupError(f"Job import batch #{batch_id} not found")
    path = Path(batch.file_path)
    if not path.is_file():
        raise LookupError("Uploaded job file not found on disk")
    fmt = detect_format(batch.filename)
    mapping = json.loads(batch.column_mapping_json or "{}") if batch.column_mapping_json else {}

    total = valid = inserted = dups = expired_cnt = rejected = activated = 0
    errors: list[dict] = []
    for idx, raw in enumerate(iter_rows(path, fmt), start=1):
        if total >= max_rows:
            break
        total += 1
        mapped = _extract_mapped_row(raw, mapping)
        prep, err = validate_and_prepare_job_row(
            db,
            mapped,
            default_source_id=source_id or batch.source_id,
            default_evidence=source_evidence,
        )
        if err:
            if err.startswith("EXPIRED_DEADLINE"):
                expired_cnt += 1
            else:
                rejected += 1
            errors.append({"row": idx, "title": mapped.get("title") or "", "error": err})
            continue

        valid += 1
        if dry_run:
            hit = find_duplicate_job(
                db,
                company_id=None,
                apply_url=prep["extracted"].apply_url,
                title=prep["extracted"].title,
                location=prep["extracted"].location,
                description=prep["extracted"].description,
                requisition_id=prep["extracted"].requisition_id,
            )
            if hit:
                dups += 1
            continue

        src = db.get(Source, prep["source_id"])
        comp = resolve_or_create_company(
            db,
            prep["company_name"],
            sector=infer_company_sector(src, employer_name=prep["company_name"], country=prep["extracted"].country, apply_url=prep["extracted"].apply_url, source_url=prep["extracted"].source_url),
        )
        job, created = save_candidate_to_drafts(
            db,
            data=prep["extracted"],
            source_id=prep["source_id"],
            company_id=comp.id,
            extraction_method=f"{fmt}_import",
            visibility_scope="private_local",
            source_evidence=prep["evidence"],
        )
        if created:
            inserted += 1
            if activate_local and try_activate_local_job(db, job, actor="manual_import_activate_local"):
                activated += 1
                db.commit()
        else:
            dups += 1

    batch.total_rows = total
    batch.valid_rows = valid
    batch.inserted_rows = inserted
    batch.duplicate_rows = dups
    batch.expired_rows = expired_cnt
    batch.rejected_rows = rejected
    batch.errors_json = json.dumps(errors[:100])
    batch.status = "previewed" if dry_run else "completed"
    db.commit()
    return {
        "batch_id": batch.id,
        "dry_run": dry_run,
        "total_rows": total,
        "valid_rows": valid,
        "inserted_rows": inserted,
        "duplicate_rows": dups,
        "expired_rows": expired_cnt,
        "rejected_rows": rejected,
        "activated_local": activated,
        "errors": errors[:25],
    }

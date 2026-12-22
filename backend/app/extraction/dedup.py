"""Duplicate job detection and canonical multi-source reference tracking."""
from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher
import hashlib
import json
from urllib.parse import urlsplit

from sqlalchemy import func, select

from ..database import now
from ..models import Company, Job, JobSourceReference, Source
from .normalizer import ExtractedJobData, UNKNOWN_COUNTRY, canonicalize_url, classify_non_vacancy_candidate, normalize_token_text
from .summary import generate_job_summary


@dataclass
class DuplicateMatch:
    job: Job
    reason: str  # apply_url | canonical_url | requisition_id | fingerprint | content_similarity
    similarity: float


def _token_jaccard(a: str, b: str) -> float:
    ta = set(normalize_token_text(a).split())
    tb = set(normalize_token_text(b).split())
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def content_similarity(a_title: str, a_desc: str, b_title: str, b_desc: str) -> float:
    title_sim = SequenceMatcher(None, normalize_token_text(a_title), normalize_token_text(b_title)).ratio()
    if title_sim < 0.72:
        return title_sim * 0.5
    desc_sim = _token_jaccard(a_desc[:2500], b_desc[:2500])
    return round(0.4 * title_sim + 0.6 * desc_sim, 4)


def find_duplicate_job(
    db,
    *,
    company_id: int | None,
    apply_url: str,
    title: str,
    location: str,
    description: str,
    requisition_id: str | None = None,
    dedup_fingerprint: str | None = None,
) -> DuplicateMatch | None:
    canon = canonicalize_url(apply_url)

    # 1. Exact or canonical apply URL
    hit = db.scalar(select(Job).where((Job.apply_url == apply_url) | (Job.canonical_apply_url == canon)))
    if hit is not None:
        reason = "apply_url" if hit.apply_url == apply_url else "canonical_url"
        return DuplicateMatch(job=hit, reason=reason, similarity=1.0)

    # 2. Official requisition ID within company
    if company_id and requisition_id:
        req_clean = requisition_id.strip()
        hit = db.scalar(
            select(Job).where(
                Job.company_id == company_id,
                func.lower(Job.requisition_id) == req_clean.lower(),
            )
        )
        if hit is not None:
            return DuplicateMatch(job=hit, reason="requisition_id", similarity=1.0)

    # 3. Normalized company + title + location fingerprint
    if dedup_fingerprint:
        hit = db.scalar(select(Job).where(Job.dedup_fingerprint == dedup_fingerprint))
        if hit is not None:
            return DuplicateMatch(job=hit, reason="fingerprint", similarity=0.98)

    # 4. Content similarity check among non-archived jobs of the same company
    if company_id:
        candidates = db.scalars(
            select(Job)
            .where(Job.company_id == company_id, Job.state != "archived")
            .order_by(Job.id.desc())
            .limit(100)
        ).all()
        for existing in candidates:
            sim = content_similarity(title, description, existing.title, existing.description)
            if sim >= 0.85:
                return DuplicateMatch(job=existing, reason="content_similarity", similarity=sim)

    return None


def upsert_job_source_reference(
    db,
    *,
    job: Job,
    source_id: int,
    source_url: str,
    title: str,
    location: str | None,
    apply_url: str,
    requisition_id: str | None = None,
    extraction_method: str = "manual",
    raw_payload: dict | None = None,
) -> JobSourceReference:
    payload_hash = hashlib.sha256(
        json.dumps(raw_payload or {"title": title, "apply_url": apply_url}, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()
    existing = db.scalar(
        select(JobSourceReference).where(
            JobSourceReference.job_id == job.id,
            JobSourceReference.source_id == source_id,
            JobSourceReference.source_url == source_url,
        )
    )
    if existing is not None:
        existing.last_seen_at = now()
        existing.raw_title = title[:180]
        existing.raw_location = location[:255] if location else None
        existing.raw_apply_url = apply_url[:2048]
        existing.raw_payload_hash = payload_hash
        existing.requisition_id = requisition_id or existing.requisition_id
        return existing

    ref = JobSourceReference(
        job_id=job.id,
        source_id=source_id,
        source_url=source_url[:2048],
        requisition_id=requisition_id[:120] if requisition_id else None,
        raw_title=title[:180],
        raw_location=location[:255] if location else None,
        raw_apply_url=apply_url[:2048],
        raw_payload_hash=payload_hash,
        extraction_method=extraction_method,
        last_seen_at=now(),
    )
    db.add(ref)
    return ref


def infer_company_sector(
    source: Source | None = None,
    *,
    apply_url: str | None = None,
    source_url: str | None = None,
    sector_hint: str | None = None,
    employer_name: str | None = None,
    country: str | None = None,
) -> str:
    """Infer whether an employer belongs to government or private sector from explicit evidence."""
    if sector_hint in ("government", "private"):
        return sector_hint
    # Exact, reviewed public bodies on operator-verified Indian references.
    if (source and source.kind == "official" and source.permitted_method == "manual_only"
            and source.enabled and source.status == "approved" and (country or "").upper() == "IN"
            and (employer_name or "").strip().casefold() in {
                "national informatics centre", "union public service commission",
                "goa staff selection commission", "income tax department",
                "ministry of electronics and information technology"}):
        return "government"
    # A government board can advertise private employers. Never infer ownership from a URL.
    return "private"


def resolve_or_create_company(
    db,
    company_name: str,
    *,
    sector: str = "private",
    headquarters_country: str | None = None,
    headquarters_state: str | None = None,
    headquarters_city: str | None = None,
) -> Company:
    clean = company_name.strip()[:160]
    existing = db.scalar(select(Company).where(Company.name == clean))
    if existing is not None:
        return existing
    from ..discovery.india_geo import infer_industry_from_evidence
    comp = Company(
        name=clean,
        sector=sector if sector in ("government", "private") else "private",
        country=(headquarters_country or UNKNOWN_COUNTRY)[:2].upper(),
        state=headquarters_state,
        city=headquarters_city,
        industry=infer_industry_from_evidence(clean, sector=sector)[0],
        company_status="discovered",
        website=None,
        official_domain=None,
        website_status="unknown",
        description="",
        discovery_source="job_extraction",
    )
    db.add(comp)
    db.flush()
    return comp


def save_candidate_to_drafts(
    db,
    *,
    data: ExtractedJobData,
    source_id: int,
    company_id: int | None = None,
    extraction_method: str = "scanner",
    visibility_scope: str = "private_local",
    source_evidence: str | None = None,
    commit: bool = True,
) -> tuple[Job, bool]:
    """Save extracted job as a pending draft or attach source reference to existing canonical job.

    Returns (job, created_new). Never auto-publishes. Rejects obvious non-vacancy items fail-closed.
    """
    source = db.get(Source, source_id)
    if source is None:
        raise ValueError(f"Source {source_id} not found")

    bad = classify_non_vacancy_candidate(
        title=data.title,
        apply_url=data.apply_url,
        company_name=data.company_name,
        location=data.location,
        description=data.description,
        page_type=data.page_type,
        requisition_id=data.requisition_id,
        posted_at=data.posted_at,
    )
    if bad is not None:
        raise ValueError(f"Rejected non-vacancy candidate ({bad[0]}): {bad[1]}")

    if company_id is None:
        company = resolve_or_create_company(
            db,
            data.company_name,
            sector=infer_company_sector(source, apply_url=data.apply_url, source_url=data.source_url),
        )
    else:
        company = db.get(Company, company_id)
        if company is None:
            raise ValueError(f"Company {company_id} not found")

    dup = find_duplicate_job(
        db,
        company_id=company.id,
        apply_url=data.apply_url,
        title=data.title,
        location=data.location,
        description=data.description,
        requisition_id=data.requisition_id,
        dedup_fingerprint=data.dedup_fingerprint,
    )
    if dup is not None:
        job = dup.job
        # Never enrich public records or a different source from a private feed.
        if visibility_scope == "private_local" and (job.visibility_scope != visibility_scope or job.source_id != source_id):
            return job, False
        # Enrich only missing factual metadata without overwriting verified copy
        if not job.requisition_id and data.requisition_id:
            job.requisition_id = data.requisition_id
        if not job.salary_text and data.salary_text:
            job.salary_text = data.salary_text
            job.salary_min = data.salary_min
            job.salary_max = data.salary_max
            job.salary_currency = data.salary_currency
        if not job.skills and data.skills:
            job.skills = ", ".join(data.skills)
        job.last_checked_at = now()
        upsert_job_source_reference(
            db,
            job=job,
            source_id=source_id,
            source_url=data.source_url,
            title=data.title,
            location=data.location,
            apply_url=data.apply_url,
            requisition_id=data.requisition_id,
            extraction_method=extraction_method,
            raw_payload=data.raw_data,
        )
        if commit:
            db.commit()
        else:
            db.flush()
        return job, False

    skills_str = ", ".join(data.skills) if data.skills else None
    summary = generate_job_summary(
        title=data.title,
        company_name=company.name,
        location=data.location,
        country=data.country,
        work_mode=data.work_mode,
        employment_type=data.employment_type,
        apply_url=data.apply_url,
        source_name=source.name,
        source_url=data.source_url,
        location_city=data.location_city,
        location_state=data.location_state,
        is_fresher=data.is_fresher,
        qualification=data.qualification,
        required_qualification=data.required_qualification,
        preferred_qualification=data.preferred_qualification,
        remote_scope=data.remote_scope,
        eligibility_countries=data.eligibility_countries,
        graduation_batch=data.graduation_batch,
        skills=skills_str,
        experience_text=data.experience_text,
        salary_text=data.salary_text,
        salary_min=data.salary_min,
        salary_max=data.salary_max,
        salary_currency=data.salary_currency,
        vacancy_count=data.vacancy_count,
        deadline=data.deadline,
    )

    job = Job(
        company_id=company.id,
        source_id=source_id,
        title=data.title,
        location=data.location,
        country=data.country,
        work_mode=data.work_mode,
        employment_type=data.employment_type,
        is_fresher=data.is_fresher,
        description=data.description,
        apply_url=data.apply_url,
        apply_host=urlsplit(data.apply_url).hostname or "",
        deadline=data.deadline,
        state="pending",  # Always enters manual verification queue!
        requisition_id=data.requisition_id,
        location_state=data.location_state,
        location_city=data.location_city,
        salary_min=data.salary_min,
        salary_max=data.salary_max,
        salary_currency=data.salary_currency,
        salary_text=data.salary_text,
        qualification=data.qualification,
        required_qualification=data.required_qualification,
        preferred_qualification=data.preferred_qualification,
        remote_scope=data.remote_scope,
        eligibility_countries=data.eligibility_countries,
        experience_text=data.experience_text,
        experience_min_years=data.experience_min_years,
        experience_max_years=data.experience_max_years,
        skills=skills_str,
        graduation_batch=data.graduation_batch,
        vacancy_count=data.vacancy_count,
        posted_at=data.posted_at,
        source_url=data.source_url,
        canonical_apply_url=data.canonical_apply_url,
        dedup_fingerprint=data.dedup_fingerprint,
        content_hash=data.content_hash,
        generated_summary=summary,
        last_checked_at=now(),
        visibility_scope=visibility_scope,
        job_category=data.job_category,
        ingestion_method=extraction_method[:32] or "scanner",
        source_evidence=source_evidence[:2000] if source_evidence else None,
    )
    db.add(job)
    db.flush()
    upsert_job_source_reference(
        db,
        job=job,
        source_id=source_id,
        source_url=data.source_url,
        title=data.title,
        location=data.location,
        apply_url=data.apply_url,
        requisition_id=data.requisition_id,
        extraction_method=extraction_method,
        raw_payload=data.raw_data,
    )
    if commit:
        db.commit()
    else:
        db.flush()
    return job, True

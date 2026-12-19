"""Transaction-safe, precondition-checked, idempotent Phase 3.1B data remediation."""
from __future__ import annotations

from sqlalchemy import delete, select

from .database import now
from .extraction.normalizer import (
    UNKNOWN_COUNTRY,
    classify_location,
    classify_non_vacancy_candidate,
    compute_dedup_fingerprint,
    extract_qualifications_structured,
    has_suspicious_qualification,
)
from .models import Company, Job, Permission, QueueItem, ScanExtractedJob, Source
from .review import log, summarize, sync_company_hiring_status
from .safety import classify_evidence_quality, is_robots_evidence_url, visible

QUARANTINE_JOB_IDS = (1, 3, 4)
REJECT_JOB_IDS = (60, 61, 62, 63, 64)
SYNTHETIC_COMPANY_ID = 53
WWR_SOURCE_ID = 32
HIMALAYAS_SOURCE_ID = 37
WELLFOUND_DUP_SOURCE_ID = 56


def verify_live_preconditions(db) -> dict:
    """Confirm expected audited records exist and detect unexpected drift before modifying live rows."""
    q_jobs = {j.id: j for j in db.scalars(select(Job).where(Job.id.in_(QUARANTINE_JOB_IDS))).all()}
    if set(q_jobs) != set(QUARANTINE_JOB_IDS):
        raise ValueError(f"Expected quarantine target jobs {QUARANTINE_JOB_IDS}, found {sorted(q_jobs)}")
    for jid, j in q_jobs.items():
        if j.state not in ("verified", "published", "quarantined"):
            raise ValueError(f"Unexpected state {j.state!r} on Job #{jid}")
        if j.apply_host != "himalayas.app" or j.source_id != HIMALAYAS_SOURCE_ID:
            raise ValueError(f"Job #{jid} no longer matches audited Himalayas record")

    r_jobs = {j.id: j for j in db.scalars(select(Job).where(Job.id.in_(REJECT_JOB_IDS))).all()}
    if set(r_jobs) != set(REJECT_JOB_IDS):
        raise ValueError(f"Expected non-vacancy jobs {REJECT_JOB_IDS}, found {sorted(r_jobs)}")
    for jid, j in r_jobs.items():
        if j.company_id != SYNTHETIC_COMPANY_ID:
            raise ValueError(f"Job #{jid} expected company #{SYNTHETIC_COMPANY_ID}, found #{j.company_id}")

    comp53 = db.get(Company, SYNTHETIC_COMPANY_ID)
    if comp53 is None or "Remote Job Board" not in comp53.name:
        raise ValueError("Synthetic Company #53 does not match audit expectation")

    s32 = db.get(Source, WWR_SOURCE_ID)
    s37 = db.get(Source, HIMALAYAS_SOURCE_ID)
    s56 = db.get(Source, WELLFOUND_DUP_SOURCE_ID)
    if not (s32 and s37 and s56):
        raise ValueError("Expected sources #32, #37, and #56 not found")
    if s56.host != "www.wellfound.com":
        raise ValueError(f"Source #56 host mismatch: {s56.host}")

    return {"verified": True, "jobs_total": db.query(Job).count(), "companies_total": db.query(Company).count()}


def apply_phase31b_remediation(db) -> dict[str, int]:
    """Apply Phase 3.1B remediation atomically and idempotently within one DB transaction."""
    verify_live_preconditions(db)
    stats = {
        "jobs_quarantined": 0,
        "jobs_rejected": 0,
        "companies_quarantined": 0,
        "companies_hiring_demoted": 0,
        "companies_country_fixed": 0,
        "sources_governed": 0,
        "permissions_revoked_or_classified": 0,
        "jobs_renormalized": 0,
    }

    # 1. Govern all Permission rows' evidence_quality first (no granting of rights!)
    for perm in db.scalars(select(Permission)).all():
        src = perm.source
        if is_robots_evidence_url(perm.evidence_url):
            if perm.evidence_quality != "robots_only":
                perm.evidence_quality = "robots_only"
            if perm.source_id in (WWR_SOURCE_ID, HIMALAYAS_SOURCE_ID) and perm.revoked_at is None:
                perm.revoked_at = now()
                perm.revocation_reason = (
                    "Phase 3.1B audit: /robots.txt is not valid authorization for collection, republication, or commercial reuse"
                )
                perm.collection_allowed = False
                perm.storage_allowed = False
                perm.reuse_allowed = False
                perm.republication_allowed = False
                perm.commercial_reuse_allowed = False
                stats["permissions_revoked_or_classified"] += 1
                log(
                    db,
                    "source",
                    perm.source_id,
                    "revoke_permission",
                    "robots_only_approved",
                    "revoked",
                    permission_id=perm.id,
                    evidence_url=perm.evidence_url,
                )
        else:
            q = classify_evidence_quality(
                perm.evidence_url,
                source_kind=src.kind if src else "third_party",
                terms_summary=perm.terms_summary,
            )
            if perm.evidence_quality != q and not (
                perm.collection_allowed is False and perm.evidence_quality == "unverified"
            ):
                perm.evidence_quality = q

    # 2. Pause / restrict Sources #32, #37, #56
    for sid, target_status, note in (
        (
            WWR_SOURCE_ID,
            "validated",
            "Phase 3.1B audit: collection paused pending non-robots Terms/RSS redistribution license and direct employer destination checks",
        ),
        (
            HIMALAYAS_SOURCE_ID,
            "validated",
            "Phase 3.1B audit: collection paused pending non-robots API redistribution rights and direct employer destination checks",
        ),
        (
            WELLFOUND_DUP_SOURCE_ID,
            "restricted",
            "Phase 3.1B audit: disabled unchecked duplicate www.wellfound.com record (separate from restricted #36 wellfound.com; never auto-merged)",
        ),
    ):
        src = db.get(Source, sid)
        prev = f"{src.status}:{src.enabled}"
        changed = src.enabled or src.status != target_status
        src.enabled = False
        src.status = target_status
        if note not in (src.validation_notes or ""):
            src.validation_notes = ((src.validation_notes or "") + " | " + note).strip(" |")
        if changed:
            stats["sources_governed"] += 1
            log(db, "source", sid, "governance_pause", prev, f"{src.status}:{src.enabled}", reason=note)

    # 3. Quarantine Jobs #1, #3, #4 & demote unsupported actively_hiring flags
    reason_q = (
        "Phase 3.1B quarantine: unverified employer domain, aggregator himalayas.app apply link, "
        "missing requisition ID, and robots.txt-only source evidence"
    )
    affected_companies: set[int] = set()
    for jid in QUARANTINE_JOB_IDS:
        job = db.get(Job, jid)
        affected_companies.add(job.company_id)
        if job.state != "quarantined":
            before = job.state
            job.state = "quarantined"
            job.verified_at = None
            job.published_at = None
            job.quarantine_reason = reason_q
            db.execute(delete(QueueItem).where(QueueItem.job_id == job.id))
            stats["jobs_quarantined"] += 1
            log(db, "job", job.id, "quarantine", before, "quarantined", reason=reason_q, source_id=job.source_id)

    for cid in affected_companies:
        comp = db.get(Company, cid)
        if comp and comp.company_status == "actively_hiring":
            has_live = db.scalar(select(Job.id).where(Job.company_id == cid, visible()).limit(1))
            if not has_live:
                before_c = comp.company_status
                comp.company_status = "verified" if comp.website_status == "verified" else "discovered"
                stats["companies_hiring_demoted"] += 1
                log(
                    db,
                    "company",
                    cid,
                    "demote_hiring",
                    before_c,
                    comp.company_status,
                    reason="No eligible published openings remain after quarantine",
                )

    # Demote any other unverified companies mistakenly flagged actively_hiring without visible jobs
    for comp in db.scalars(select(Company).where(Company.company_status == "actively_hiring")).all():
        has_live = db.scalar(select(Job.id).where(Job.company_id == comp.id, visible()).limit(1))
        if not has_live:
            before_c = comp.company_status
            comp.company_status = "verified" if comp.website_status == "verified" else "discovered"
            stats["companies_hiring_demoted"] += 1
            log(db, "company", comp.id, "demote_hiring", before_c, comp.company_status, reason="No visible published vacancies")

    # 4. Reject non-vacancy HTML records #60..#64 & quarantine synthetic company #53
    for jid in REJECT_JOB_IDS:
        job = db.get(Job, jid)
        diag = classify_non_vacancy_candidate(
            title=job.title,
            apply_url=job.apply_url,
            company_name=job.company.name if job.company else "",
            location=job.location,
            description=job.description,
            page_type="html",
            requisition_id=job.requisition_id,
            posted_at=job.posted_at,
            has_job_signals=False,
        )
        code, reason_r = diag or ("NON_VACANCY_HTML_NAV", "Non-vacancy homepage navigation link from HTML scan #7")
        if job.state != "rejected" or job.rejection_code != code:
            before = job.state
            job.state = "rejected"
            job.verified_at = None
            job.published_at = None
            job.rejection_code = code
            job.rejection_reason = reason_r[:500]
            db.execute(delete(QueueItem).where(QueueItem.job_id == job.id))
            stats["jobs_rejected"] += 1
            log(db, "job", job.id, "reject_non_vacancy", before, "rejected", code=code, reason=reason_r)

        for ext in db.scalars(select(ScanExtractedJob).where(ScanExtractedJob.saved_job_id == jid)).all():
            if ext.review_status != "rejected" or ext.rejection_code != code:
                ext.review_status = "rejected"
                ext.rejection_code = code
                ext.rejection_reason = reason_r[:500]

    comp53 = db.get(Company, SYNTHETIC_COMPANY_ID)
    if comp53.company_status != "quarantined":
        before53 = comp53.company_status
        comp53.company_status = "quarantined"
        comp53.quarantine_reason = "SYNTHETIC_AGGREGATOR_COMPANY: Non-employer site title extracted during Himalayas HTML homepage scan #7"
        stats["companies_quarantined"] += 1
        log(db, "company", comp53.id, "quarantine", before53, "quarantined", reason=comp53.quarantine_reason)

    # 5. Fix non-verified job_extraction company HQ country placeholders wrongly defaulted to 'IN'
    # Do not overwrite companies #1 (US), #2 (GB), #3 (US), #5 (US), #7 (US), or GLEIF records.
    for comp in db.scalars(
        select(Company).where(
            Company.discovery_source == "job_extraction",
            Company.country == "IN",
            Company.website_status == "unknown",
            Company.state.is_(None),
            Company.city.is_(None),
        )
    ).all():
        comp.country = UNKNOWN_COUNTRY
        stats["companies_country_fixed"] += 1
        log(
            db,
            "company",
            comp.id,
            "fix_country",
            "IN",
            UNKNOWN_COUNTRY,
            reason="Removed unsafe implicit India HQ default derived from unlocated/remote job extraction",
        )

    # 6. Re-normalize all existing feed jobs (#1..#59): clean false qualifications + fix country/remote classification
    for job in db.scalars(select(Job).where(Job.id < 60).order_by(Job.id)).all():
        changed_fields: dict[str, tuple[object, object]] = {}

        # Clean corrupted qualification strings & separate required vs preferred cleanly
        if has_suspicious_qualification(job.qualification) or job.required_qualification is None:
            q_sum, q_req, q_pref = extract_qualifications_structured(f"{job.title}\n{job.description}")
            if job.qualification != q_sum or job.required_qualification != q_req or job.preferred_qualification != q_pref:
                changed_fields["qualification"] = (job.qualification, q_sum)
                job.qualification = q_sum
                job.required_qualification = q_req
                job.preferred_qualification = q_pref

        # Reclassify country, location & remote scope cleanly from factual fields without implicit IN default
        # Pass explicit_country=None when currently 'IN' and no India location exists so Brazil/France/Remote get fixed cleanly!
        loc_text = job.location
        loc_res = classify_location(
            location_text=loc_text,
            explicit_country=None,
            work_mode=job.work_mode,
            title=job.title,
            description=job.description,
        )
        new_country = str(loc_res["country"])
        if job.country != new_country or job.remote_scope != loc_res["remote_scope"] or job.eligibility_countries != loc_res["eligibility_countries"]:
            changed_fields["country"] = (job.country, new_country)
            job.country = new_country
            job.location_city = loc_res["location_city"]
            job.location_state = loc_res["location_state"]
            job.work_mode = str(loc_res["work_mode"])
            job.remote_scope = loc_res["remote_scope"]
            job.eligibility_countries = loc_res["eligibility_countries"]

        job.dedup_fingerprint = compute_dedup_fingerprint(job.company.name if job.company else "", job.title, job.location)
        if changed_fields:
            job.generated_summary = summarize(job)
            stats["jobs_renormalized"] += 1
            log(db, "job", job.id, "renormalize", str({k: v[0] for k, v in changed_fields.items()}), str({k: v[1] for k, v in changed_fields.items()}), changes=changed_fields)

    db.commit()
    return stats

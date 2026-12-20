"""Conservative job evidence checks, publication decisions and expiry monitoring."""
from datetime import timedelta
import json
import re
from urllib.parse import urlsplit

from bs4 import BeautifulSoup
import feedparser
import httpx
from sqlalchemy import delete, or_, select

from .database import now
from .extraction.normalizer import (
    UNKNOWN_COUNTRY,
    canonicalize_url,
    classify_non_vacancy_candidate,
    has_suspicious_qualification,
)
from .extraction.summary import generate_job_summary
from .models import AppSettings, CareerSite, Company, Job, QueueItem, ReviewEvent, Source
from .safety import documented, eligible, is_robots_evidence_url, visible, website

SUSPICIOUS_URL_RE = re.compile(r"(?:^|\.)(?:bit\.ly|tinyurl\.com|t\.co|goo\.gl|ow\.ly|rb\.gy|cutt\.ly)$", re.IGNORECASE)
ALLOWED_VERIFY_METHODS = ("html_permitted", "api", "ats_api", "rss")

CLOSED = re.compile(r"\b(?:this (?:job|position|vacancy|role) (?:has been filled|is (?:closed|no longer available))|applications (?:are|have) closed|no longer accepting applications|job posting has expired)\b", re.I)
SCAM = re.compile(r"\b(?:pay (?:a |the )?(?:registration|application|training|processing) fee|security deposit required|guaranteed (?:placement|income)|send (?:your )?(?:otp|bank details)|pay via (?:upi|crypto)|whatsapp only)\b", re.I)


def log(db, subject, key, action, before, after, **facts):
    db.add(ReviewEvent(subject=subject, record_id=key, action=action, before=before, after=after,
                       evidence=json.dumps(facts, ensure_ascii=False, default=str)))


def latest(db, subject, key):
    return db.scalar(select(ReviewEvent).where(ReviewEvent.subject == subject,
                     ReviewEvent.record_id == key).order_by(ReviewEvent.id.desc()).limit(1))


def duplicate(db, job):
    signals = [Job.canonical_apply_url == canonicalize_url(job.apply_url)]
    if job.requisition_id:
        signals.append((Job.company_id == job.company_id) & (Job.requisition_id == job.requisition_id))
    if job.dedup_fingerprint:
        signals.append(Job.dedup_fingerprint == job.dedup_fingerprint)
    return db.scalar(select(Job.id).where(Job.id != job.id, Job.state.not_in(("archived","expired","rejected")),
                                         or_(*signals)).limit(1))


def has_grant(db, job):
    perm = job.source.permission if job.source else None
    return bool(
        db.scalar(
            select(Source.id).where(Source.id == job.source_id, Source.enabled, Source.status == "approved", documented())
        )
        and perm is not None
        and perm.revoked_at is None
        and perm.evidence_quality != "robots_only"
        and not is_robots_evidence_url(perm.evidence_url)
        and perm.notes.strip()
    )


def official_target(db, job):
    company, source = job.company, job.source
    if (
        company.company_status == "quarantined"
        or company.website_status != "verified"
        or not company.official_domain
        or not company.last_verified_at
        or not company.verification_evidence
        or not company.website
    ):
        return False
    host = urlsplit(website(job.apply_url)).hostname
    if host != job.apply_host or not urlsplit(job.apply_url).path.strip("/"):
        return False
    comp_domain = urlsplit(company.website).hostname
    if source.kind in ("official", "rss", "api"):
        if host == source.host == company.official_domain == comp_domain:
            return True
        sites = db.scalars(
            select(CareerSite).where(
                CareerSite.company_id == company.id,
                CareerSite.source_id == source.id,
                CareerSite.enabled,
                CareerSite.verification_status == "verified",
                CareerSite.url == source.url,
                CareerSite.last_verified_at.is_not(None),
                CareerSite.page_type.in_(("rss_feed", "career_page")),
            )
        ).all()
        return any(s.host == source.host and host in (s.host, company.official_domain) and company.official_domain == comp_domain for s in sites)
    if source.kind != "ats" or host != source.host:
        return False
    sites = db.scalars(select(CareerSite).where(CareerSite.company_id == company.id,
        CareerSite.source_id == source.id, CareerSite.enabled, CareerSite.last_verified_at.is_not(None),
        CareerSite.verification_status == "verified", CareerSite.url == source.url,
        CareerSite.employer_relationship == "verified_ats_board", CareerSite.board_identifier.is_not(None),
        CareerSite.page_type == "ats_board", CareerSite.host == host))
    return any(urlsplit(s.url).path.strip("/") and job.apply_url.startswith(s.url.rstrip("/") + "/") for s in sites)


def is_suspicious_apply_url(url: str) -> bool:
    try:
        parsed = urlsplit(website(url))
    except ValueError:
        return True
    host = (parsed.hostname or "").lower()
    if SUSPICIOUS_URL_RE.search(host):
        return True
    if any(tok in parsed.query.lower() for tok in ("redirect=http", "next=http", "url=http", "target=http")):
        return True
    return False


def checks(db, job):
    days = db.get(AppSettings, 1).freshness_days
    findings = []
    if job.state == "quarantined" or job.quarantine_reason or (job.company and job.company.company_status == "quarantined"):
        findings.append("quarantined_record")
    if classify_non_vacancy_candidate(
        title=job.title,
        apply_url=job.apply_url,
        company_name=job.company.name if job.company else "",
        location=job.location,
        description=job.description,
        requisition_id=job.requisition_id,
        posted_at=job.posted_at,
    ):
        findings.append("non_vacancy_record")
    if is_suspicious_apply_url(job.apply_url):
        findings.append("suspicious_apply_url")
    if not official_target(db, job):
        findings.append("unconfirmed_employer_or_application")
    if not has_grant(db, job) or not db.scalar(select(Job.id).where(Job.id == job.id, eligible())):
        findings.append("permission_or_block")
    if job.source.permitted_method not in ALLOWED_VERIFY_METHODS:
        findings.append("unsupported_verification_method")
    if not job.source_url or job.source_url != job.source.url:
        findings.append("unconfirmed_provenance")
    if not job.requisition_id or not job.requisition_id.strip():
        findings.append("missing_requisition")
    if not job.posted_at or not now() - timedelta(days=days) <= job.posted_at <= now():
        findings.append("missing_or_stale_posting")
    if job.deadline and (job.deadline < now().date() or (job.posted_at and job.deadline < job.posted_at.date())):
        findings.append("invalid_deadline")
    if job.location.strip().lower() in ("", "unknown", "not specified", "n/a") or (
        job.country == UNKNOWN_COUNTRY and job.work_mode != "remote"
    ):
        findings.append("missing_location")
    if has_suspicious_qualification(job.qualification):
        findings.append("invalid_qualification")
    elif not job.qualification or job.qualification.strip().lower() in ("", "n/a", "not specified"):
        findings.append("missing_qualification")
    if (job.salary_min is not None or job.salary_max is not None) and (
            not job.salary_currency or min(job.salary_min or 0, job.salary_max or 0) < 0
            or (job.salary_max is not None and (job.salary_min or 0) > job.salary_max)):
        findings.append("inconsistent_salary")
    if duplicate(db, job):
        findings.append("duplicate")
    if SCAM.search(job.title + " " + job.description):
        findings.append("scam_indicator")
    return findings


def sync_company_hiring_status(db, company: Company) -> None:
    """Demote unsupported actively_hiring flags once no visible published jobs remain."""
    if company.company_status == "actively_hiring":
        has_live = db.scalar(select(Job.id).where(Job.company_id == company.id, visible()).limit(1))
        if not has_live:
            company.company_status = "verified" if company.website_status == "verified" else "discovered"


def normalized(value):
    return " ".join(re.findall(r"\w+", value.casefold()))


async def probe(job, client):
    """Only call with a grant and an exact employer/ATS binding. Never infer closure from an outage."""
    rpm = job.source.permission.rate_limit_rpm
    try:
        robots = await client.check_robots(job.apply_url, rpm=rpm)
        if not robots.allowed:
            return "access_restricted"
        response = await client.fetch(job.apply_url, rpm=rpm, same_host=True, allow_any_status=True)
    except (httpx.HTTPError, ValueError, OSError, PermissionError, TimeoutError):
        return "temporary_or_restricted"
    if response.final_url != website(job.apply_url):
        return "redirect_review"
    if response.status_code in (404, 410):
        return f"removed_{response.status_code}"
    if response.status_code != 200:
        return "temporary_error"
    ct_low = response.content_type.lower()
    if "rss" in ct_low or "atom" in ct_low or ("xml" in ct_low and ("<rss" in response.text[:400].lower() or "<feed" in response.text[:400].lower())):
        parsed = feedparser.parse(response.text)
        body = " ".join(
            f"{e.get('title', '')} {e.get('id', '')} {e.get('summary', '')} {e.get('published', '')}"
            for e in parsed.entries
        )
    else:
        soup = BeautifulSoup(response.text, "lxml")
        body = soup.get_text(" ", strip=True)
    if CLOSED.search(body[:3000]):
        return "closed_notice"
    if "json" in ct_low:
        try:
            record = json.loads(response.text)
        except ValueError:
            return "invalid_response"
        if isinstance(record, dict) and job.requisition_id and str(record.get("id")) == job.requisition_id:
            if str(record.get("status", "")).lower() in {"closed", "removed", "withdrawn", "expired"}:
                return "ats_removed"
    # A legal role page needs the same dates and facts as the record.
    # Unfamiliar formatting goes to a human instead of guessing.
    dates = [job.posted_at.date()] if job.posted_at else []
    if job.deadline:
        dates.append(job.deadline)
    if any(dt.isoformat() not in response.text and dt.strftime("%d %B %Y") not in body for dt in dates):
        return "dates_unconfirmed"
    evidence = normalized(body)
    required = [job.title, job.requisition_id, job.location, job.qualification, job.company.name]
    if job.salary_text:
        required.append(job.salary_text)
    if job.salary_currency:
        required.append(job.salary_currency)
    for amount in (job.salary_min, job.salary_max):
        if amount is not None:
            required.append(f"{amount:g}")
    if any(not x or not normalized(x) or f" {normalized(x)} " not in f" {evidence} " for x in required):
        return "facts_unconfirmed"
    if SCAM.search(body):
        return "scam_indicator"
    return "matched"


def summarize(job):
    keys = ("title", "location", "country", "work_mode", "employment_type", "apply_url",
            "location_city", "location_state", "is_fresher", "qualification",
            "required_qualification", "preferred_qualification", "remote_scope",
            "eligibility_countries", "graduation_batch",
            "skills", "experience_text", "salary_text", "salary_min", "salary_max", "salary_currency",
            "vacancy_count", "deadline", "verified_at")
    return generate_job_summary(**{k: getattr(job, k) for k in keys}, company_name=job.company.name,
                                source_name=job.source.name, source_url=job.source_url or job.source.url)


async def review(db, job, client=None, *, monitor=False):
    before = job.state
    findings = checks(db, job)
    status = "not_requested"
    reason = None
    if job.deadline and job.deadline < now().date():
        reason = "deadline_passed"
    elif monitor and not db.scalar(
            select(Source.id).where(Source.id == job.source_id, documented())):
        reason = "rights_withdrawn"
    elif monitor and job.source.status in {"restricted", "blocked"}:
        reason = "source_withdrawn"
    elif client and (monitor or not findings) and has_grant(db, job) and official_target(db, job) and (
            job.source.permitted_method in ALLOWED_VERIFY_METHODS and
            db.scalar(select(Job.id).where(Job.id == job.id, eligible()))):
        status = await probe(job, client)
        if status in {"removed_404", "removed_410", "closed_notice", "ats_removed"}:
            reason = status
    if reason:
        job.state = "expired"
        db.execute(delete(QueueItem).where(QueueItem.job_id == job.id))
        job.published_at = job.verified_at = None
        if job.company:
            sync_company_hiring_status(db, job.company)
    elif not monitor and not findings and status == "matched" and before == "pending":
        job.state = "verified"
        job.verified_at = now()
        job.generated_summary = summarize(job)
    job.last_checked_at = now()
    evidence = dict(findings=findings, probe=status, reason=reason, source_id=job.source_id,
                    requisition=bool(job.requisition_id), posted=job.posted_at, deadline=job.deadline,
                    salary_disclosed=bool(job.salary_text or job.salary_min or job.salary_max))
    log(db, "job", job.id, "expire" if reason else ("monitor" if monitor else "assess"),
        before, job.state, **evidence)
    db.commit()
    return {"id": job.id, "state": job.state, **evidence}


def auto_publish(db, job):
    settings = db.get(AppSettings, 1)
    if not (settings.automation_enabled and settings.publishing_enabled and settings.auto_publish
            and not settings.emergency_stop and job.state in ("verified", "queued") and job.verified_at
            and job.verified_at >= now() - timedelta(hours=24) and not checks(db, job)):
        return False
    # Only an affirmative automated assessment can opt a record into automated release.
    event = db.scalar(select(ReviewEvent).where(ReviewEvent.subject == "job",
        ReviewEvent.record_id == job.id, ReviewEvent.action != "monitor").order_by(ReviewEvent.id.desc()))
    if (not event or event.action != "assess" or event.before != "pending" or event.after != "verified"
            or json.loads(event.evidence).get("probe") != "matched"):
        return False
    last = latest(db, "job", job.id)
    if last.action == "monitor" and json.loads(last.evidence).get("probe") != "matched":
        return False
    if job.state == "verified":
        job.state = "queued"
        db.add(QueueItem(job_id=job.id))
        log(db, "job", job.id, "auto_enqueue", "verified", "queued")
        db.flush()
    item = db.scalar(select(QueueItem).where(QueueItem.job_id == job.id))
    if item is None:
        return False
    db.delete(item)
    job.generated_summary = summarize(job)
    job.published_at = now()
    job.state = "published"
    job.company.company_status = "actively_hiring"
    log(db, "job", job.id, "auto_publish", "queued", job.state, source_id=job.source_id)
    db.commit()
    return True

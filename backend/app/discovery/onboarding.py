"""14-point Source Onboarding Checklist and reusable Employer Permission Request Templates (no auto-send)."""
from __future__ import annotations

import json

from sqlalchemy import select

from ..database import now
from ..models import CareerSite, Company, EmployerPermissionRequest, Permission, ReviewEvent, Source
from ..review import log
from ..safety import authorized_feed_or_api_source, authorized_source, documented, is_host_blocked, is_robots_evidence_url, local_collection_ready, local_display_permitted, verified_endpoint

EMPLOYER_REQUEST_TEMPLATES: dict[str, dict] = {
    "direct_employer_careers": {
        "label": "Direct Employer Career Website Request",
        "subject": "Permission Request: Official Career Openings Attribution on JobFinder Global ({company_name})",
        "body": (
            "Hello {recipient_label},\n\n"
            "We maintain JobFinder Global, a factual job discovery directory focused on authentic employer openings and direct official application links.\n\n"
            "We would like to request written permission regarding {website_or_career} ({company_name}) for:\n"
            "1. Automated discovery of publicly posted job metadata (job title, location, eligibility/experience, and requisition ID).\n"
            "2. Local storage of normalized factual job metadata with source provenance.\n"
            "3. Display of original, rule-generated factual summaries (we never copy copyrighted full job prose without separate authorization).\n"
            "4. Direct official application links directing candidates straight to your career page / ATS application flow.\n"
            "5. Inclusion in JobFinder Global's commercial discovery service with full employer attribution ({proposed_attribution}).\n"
            "6. Polite, rate-limited refresh checks (maximum {proposed_rpm} requests/minute, respecting robots.txt and conditional headers).\n\n"
            "Please reply confirming any conditions, preferred refresh frequency, API/ATS feed URL, or required attribution wording.\n\n"
            "Sincerely,\n"
            "JobFinder Global Compliance & Data Operations"
        ),
    },
    "ats_board_owner": {
        "label": "ATS Public Board / Employer Recruitment Request",
        "subject": "Authorized ATS Feed Integration Request — {company_name} on JobFinder Global",
        "body": (
            "Hello {recipient_label},\n\n"
            "We confirmed {company_name}'s official recruitment board at {website_or_career} and request authorization to onboard your public ATS/RSS/JSON-LD feed on JobFinder Global.\n\n"
            "Requested scope:\n"
            "- Automated vacancy polling strictly via your documented public board endpoint at <= {proposed_rpm} requests/minute.\n"
            "- Storage of factual job attributes & normalized application destinations.\n"
            "- Display of original factual summaries linking directly to {website_or_career}.\n"
            "- Commercial discovery display with explicit source attribution ({proposed_attribution}).\n\n"
            "No automated collection runs without your written confirmation or documented open license terms.\n\n"
            "Sincerely,\n"
            "JobFinder Global Compliance & Data Operations"
        ),
    },
    "open_dataset_clarification": {
        "label": "Directory / Dataset License & Website Seed Request",
        "subject": "Open Data Licensing & Attribution Clarification for {company_name}",
        "body": (
            "Hello {recipient_label},\n\n"
            "We are compiling verified Indian & international employer websites for JobFinder Global and would like to confirm licensing terms for {website_or_career}.\n\n"
            "Specifically, could you confirm whether company names, locations, and official corporate domain links may be:\n"
            "1. Collected cleanly in automated/structured form (CSV/JSON/API).\n"
            "2. Stored as verified employer reference metadata.\n"
            "3. Reused in our commercial job discovery directory with clear attribution ({proposed_attribution}).\n"
            "4. Refreshed periodically within polite limits ({proposed_rpm} rpm).\n\n"
            "Sincerely,\n"
            "JobFinder Global Compliance & Data Operations"
        ),
    },
}


def evaluate_source_onboarding(db, source_id: int) -> dict:
    """Evaluate all 14 mandatory checklist items before authorizing automated collection or publication."""
    source = db.get(Source, source_id)
    if source is None:
        raise LookupError(f"Source #{source_id} not found")
    perm = db.scalar(select(Permission).where(Permission.source_id == source.id))
    career = db.scalar(
        select(CareerSite).where(CareerSite.source_id == source.id, CareerSite.discovery_method != "rejected").order_by(
            (CareerSite.url == source.url).desc(), CareerSite.id.desc())
    )
    comp = db.get(Company, career.company_id) if career else None
    if comp is None and source.host:
        comp = db.scalar(select(Company).where(Company.official_domain == source.host))

    host_blocked = is_host_blocked(db, source.host)
    ev_url = perm.evidence_url if perm else None
    ev_non_robots = bool(ev_url and not is_robots_evidence_url(ev_url)
                         and perm.evidence_quality not in ("unverified", "robots_only"))
    not_revoked = bool(perm and perm.revoked_at is None)
    unexpired = bool(perm and (perm.expires_on is None or perm.expires_on >= now().date()))
    supported_method = source.permitted_method in ("ats_api", "rss", "api", "html_permitted")

    ownership_confirmed = bool(
        db.scalar(
            select(CareerSite.id).join(Company).join(Source, Source.id == CareerSite.source_id)
            .where(Source.id == source_id, verified_endpoint())
        )
        or db.scalar(select(Source.id).where(Source.id == source_id, authorized_feed_or_api_source()))
    )

    checks = [
        {"key": "verified_employer_identity", "label": "Verified employer identity", "passed": bool((comp and comp.company_status in ("verified", "actively_hiring") and comp.company_status != "quarantined") or source.kind in ("api", "rss") and ownership_confirmed)},
        {"key": "verified_employer_website", "label": "Verified employer website", "passed": bool((comp and comp.website_status == "verified" and comp.official_domain) or source.kind in ("api", "rss") and ownership_confirmed)},
        {"key": "verified_career_page", "label": "Verified career page", "passed": bool((career and career.verification_status == "verified") or source.kind in ("api", "rss") and ownership_confirmed)},
        {"key": "confirmed_ownership", "label": "Confirmed ATS / domain ownership", "passed": ownership_confirmed},
        {"key": "supported_method", "label": "Supported collection method", "passed": supported_method},
        {"key": "collection_permission", "label": "Collection permission", "passed": bool(perm and perm.collection_allowed)},
        {"key": "storage_permission", "label": "Storage permission", "passed": bool(perm and perm.storage_allowed)},
        {"key": "factual_reuse_permission", "label": "Factual reuse permission", "passed": bool(perm and perm.reuse_allowed)},
        {"key": "republication_permission", "label": "Republication permission", "passed": bool(perm and perm.republication_allowed)},
        {"key": "commercial_reuse_permission", "label": "Commercial reuse permission", "passed": bool(perm and perm.commercial_reuse_allowed)},
        {"key": "evidence_url_non_robots", "label": "Valid non-robots evidence URL", "passed": ev_non_robots},
        {"key": "rate_limits_configured", "label": "Rate limits configured (1-120 rpm)", "passed": bool(perm and 1 <= perm.rate_limit_rpm <= 120)},
        {"key": "attribution_requirements", "label": "Attribution requirements recorded", "passed": bool(perm and (perm.attribution_requirements or perm.terms_summary))},
        {"key": "expiry_and_revocation_clear", "label": "Unexpired, unrevoked & host unblocked", "passed": bool(perm and not_revoked and unexpired and not host_blocked)},
    ]
    missing = [c["label"] for c in checks if not c["passed"]]
    local_collection_ok = bool(source.enabled and db.scalar(select(Source.id).where(Source.id == source_id, Source.status == "approved", local_collection_ready())))
    local_display_ok = bool(local_collection_ok and db.scalar(select(Source.id).where(Source.id == source_id, local_display_permitted())))
    collection_ready = bool(db.scalar(select(Source.id).where(Source.id == source_id, authorized_source())))
    publication_ready = collection_ready and not missing and bool(
        db.scalar(select(Source.id).where(Source.id == source_id, documented()))
    )

    return {
        "source_id": source.id,
        "source_name": source.name,
        "host": source.host,
        "company_id": comp.id if comp else None,
        "company_name": comp.name if comp else None,
        "career_site_id": career.id if career else None,
        "ats_provider": career.ats_provider if career else None,
        "local_display_allowed": bool(perm and perm.local_display_allowed),
        "eligible_for_local_collection": local_collection_ok,
        "eligible_for_local_display": local_display_ok,
        "eligible_for_collection": collection_ready,
        "eligible_for_publication": publication_ready,
        "passed_count": sum(1 for c in checks if c["passed"]),
        "total_checks": len(checks),
        "checklist": checks,
        "missing_requirements": missing,
    }


def build_permission_request_draft(
    db,
    *,
    company_id: int,
    source_id: int | None = None,
    template_key: str = "direct_employer_careers",
    recipient_label: str = "Employer Recruitment / Legal Team",
    recipient_contact: str | None = None,
    channel: str = "email",
    proposed_rpm: int = 10,
    proposed_attribution: str | None = None,
) -> EmployerPermissionRequest:
    """Create a reusable permission outreach draft without sending any external messages."""
    comp = db.get(Company, company_id)
    if comp is None:
        raise LookupError(f"Company #{company_id} not found")
    tpl = EMPLOYER_REQUEST_TEMPLATES.get(template_key)
    if tpl is None:
        raise ValueError(f"Unsupported permission template: {template_key}")
    targets = select(CareerSite).where(
        CareerSite.company_id == comp.id, CareerSite.discovery_method != "rejected",
        CareerSite.verification_status == "verified",
    )
    if source_id is not None:
        targets = targets.where(CareerSite.source_id == source_id)
    career = db.scalar(targets.order_by(CareerSite.id))
    target_site = (career.url if career else None) or comp.website or comp.official_domain or "(official website pending)"
    attrib = (proposed_attribution or f"Direct attribution & link to {comp.display_name or comp.name}").strip()

    subject = tpl["subject"].format(company_name=comp.display_name or comp.name)[:255]
    body = tpl["body"].format(
        company_name=comp.display_name or comp.name,
        recipient_label=recipient_label,
        website_or_career=target_site,
        proposed_attribution=attrib,
        proposed_rpm=proposed_rpm,
    )
    req = EmployerPermissionRequest(
        company_id=comp.id,
        source_id=source_id,
        recipient_label=recipient_label[:160],
        recipient_contact=recipient_contact[:255] if recipient_contact else None,
        channel=channel,
        template_key=template_key,
        subject=subject,
        body_text=body,
        requested_rights_json=json.dumps({
            "automated_vacancy_discovery": True,
            "factual_metadata_storage": True,
            "original_factual_summary_display": True,
            "official_application_links": True,
            "commercial_discovery_service": True,
            "proposed_rpm": proposed_rpm,
        }),
        proposed_attribution=attrib[:500],
        proposed_rpm=proposed_rpm,
        status="draft",
    )
    db.add(req)
    db.flush()
    log(db, "company", comp.id, "permission_request_drafted", None, template_key, note=f"Request #{req.id} saved as draft (not sent)")
    db.commit()
    return req


def update_permission_request_status(
    db,
    request_id: int,
    *,
    status: str,
    response_notes: str | None = None,
    evidence_url: str | None = None,
) -> EmployerPermissionRequest:
    req = db.get(EmployerPermissionRequest, request_id)
    if req is None:
        raise LookupError(f"Permission request #{request_id} not found")
    before = req.status
    req.status = status
    if response_notes is not None:
        req.response_notes = response_notes[:2000]
    if evidence_url is not None:
        req.evidence_url = evidence_url[:2048]
    req.updated_at = now()
    log(
        db,
        "company",
        req.company_id,
        "permission_request_updated",
        before,
        status,
        request_id=req.id,
    )
    db.commit()
    return req

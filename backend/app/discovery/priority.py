"""Configurable, transparent 0-100 Company Priority Scoring Engine (P0-P4)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
import json

from sqlalchemy import func, select

from ..database import now
from ..models import AppSettings, CareerSite, Company, Job, Permission, Source
from ..safety import is_robots_evidence_url, visible
from .india_geo import PRIORITY_INDIAN_CITIES

PRIORITY_VERSION = "v1.0"

DEFAULT_PRIORITY_WEIGHTS: dict[str, float] = {
    "country_india": 15.0,
    "priority_state_city": 15.0,
    "industry_priority": 10.0,
    "legal_identity": 15.0,
    "website_signal": 15.0,
    "career_and_ats": 12.0,
    "hiring_and_rights": 10.0,
    "freshness_and_completeness": 8.0,
}

_PRIORITY_CITY_KEYS = {c.lower() for c in PRIORITY_INDIAN_CITIES} | {
    "delhi ncr",
    "ncr",
    "noida",
    "greater noida",
    "gurugram",
    "faridabad",
    "ghaziabad",
    "serilingampally",
}

_HIGH_PRIORITY_INDUSTRIES = {"it_software": 1.0, "banking_finance": 0.9, "healthcare": 0.8, "engineering": 0.8, "manufacturing": 0.75, "bpo_support": 0.7, "startups": 0.85, "retail": 0.7, "government": 0.75, "mnc": 0.85, "other": 0.2}


def tier_for_score(score: float) -> str:
    if score >= 90.0:
        return "P0"
    if score >= 75.0:
        return "P1"
    if score >= 50.0:
        return "P2"
    if score >= 25.0:
        return "P3"
    return "P4"


def get_priority_weights(db) -> dict[str, float]:
    weights = dict(DEFAULT_PRIORITY_WEIGHTS)
    settings = db.get(AppSettings, 1)
    if settings and settings.priority_weights_json:
        try:
            stored = json.loads(settings.priority_weights_json)
            if isinstance(stored, dict):
                for k, v in stored.items():
                    if k in weights and isinstance(v, (int, float)) and 0.0 <= float(v) <= 30.0:
                        weights[k] = round(float(v), 2)
        except Exception:
            pass
    return weights


def save_priority_weights(db, new_weights: dict[str, float]) -> dict[str, float]:
    settings = db.get(AppSettings, 1)
    if settings is None:
        settings = AppSettings(id=1, publishing_enabled=True, page_size=12)
        db.add(settings)
    clean = dict(DEFAULT_PRIORITY_WEIGHTS)
    for k in clean:
        if k in new_weights:
            clean[k] = round(max(0.0, min(30.0, float(new_weights[k]))), 2)
    settings.priority_weights_json = json.dumps(clean)
    db.commit()
    return clean


@dataclass
class CompanySignals:
    career_verified_count: int = 0
    career_total_count: int = 0
    ats_count: int = 0
    active_job_count: int = 0
    best_evidence_quality: str = "unverified"
    has_active_grant: bool = False


def compute_company_priority(
    company: Company,
    signals: CompanySignals,
    weights: dict[str, float] | None = None,
) -> tuple[float, str, list[dict]]:
    """Compute a transparent, reproducible 0-100 priority score using only recorded factual signals."""
    w = weights or DEFAULT_PRIORITY_WEIGHTS
    reasons: list[dict] = []

    if company.company_status == "quarantined":
        return 0.0, "P4", [{"factor": "quarantined", "points": 0.0, "max": 100.0, "reason": "Company is quarantined"}]

    # 1. Country
    w_country = w["country_india"]
    if company.country == "IN":
        p_country = w_country
        r_country = "India-first target country (IN)"
    elif company.country and company.country != "ZZ":
        p_country = round(w_country * 0.4, 2)
        r_country = f"International employer ({company.country})"
    else:
        p_country = 0.0
        r_country = "Country unknown (ZZ)"
    reasons.append({"factor": "country", "points": p_country, "max": w_country, "reason": r_country})

    # 2. State & city prioritization
    w_geo = w["priority_state_city"]
    city_low = (company.city or "").strip().lower()
    if company.country == "IN" and city_low in _PRIORITY_CITY_KEYS and company.state:
        p_geo = w_geo
        r_geo = f"Priority metro & state populated ({company.city}, {company.state})"
    elif company.country == "IN" and company.state and company.city:
        p_geo = round(w_geo * 0.65, 2)
        r_geo = f"Indian state & city populated ({company.city}, {company.state})"
    elif company.state or company.city:
        p_geo = round(w_geo * 0.4, 2)
        r_geo = f"Partial locality ({company.city or company.state})"
    else:
        p_geo = 0.0
        r_geo = "Missing state and city"
    reasons.append({"factor": "geography", "points": p_geo, "max": w_geo, "reason": r_geo})

    # 3. Industry priority (evidence-based only)
    w_ind = w["industry_priority"]
    mult = _HIGH_PRIORITY_INDUSTRIES.get(company.industry or "other", 0.2)
    p_ind = round(w_ind * mult, 2)
    reasons.append(
        {
            "factor": "industry",
            "points": p_ind,
            "max": w_ind,
            "reason": f"Industry classification: {company.industry or 'other'}",
        }
    )

    # 4. Legal entity identity & completeness
    w_ident = w["legal_identity"]
    p_ident = 0.0
    ident_parts: list[str] = []
    if company.registration_id or (company.discovery_source or "").startswith("GLEIF"):
        p_ident += w_ident * 0.65
        ident_parts.append(f"Legal/registration ID ({company.registration_id or 'GLEIF'})")
    if company.legal_name or company.name:
        p_ident += w_ident * 0.2
        ident_parts.append("Legal name recorded")
    if company.display_name and company.country != "ZZ":
        p_ident += w_ident * 0.15
        ident_parts.append("Normalized entity")
    p_ident = round(min(w_ident, p_ident), 2)
    reasons.append(
        {
            "factor": "legal_identity",
            "points": p_ident,
            "max": w_ident,
            "reason": "; ".join(ident_parts) or "Minimal entity identity",
        }
    )

    # 5. Official website status & confidence
    w_web = w["website_signal"]
    ws = company.website_status
    if ws == "verified":
        p_web = w_web
    elif ws in ("candidate", "under_review"):
        p_web = round(w_web * (0.45 + 0.35 * min(1.0, company.verification_confidence or 0.0)), 2)
    elif ws == "unknown":
        p_web = round(w_web * 0.2, 2)
    elif ws == "unreachable":
        p_web = round(w_web * 0.1, 2)
    else:
        p_web = 0.0
    reasons.append(
        {
            "factor": "official_website",
            "points": p_web,
            "max": w_web,
            "reason": f"Website status '{ws}' (conf={round(company.verification_confidence or 0.0, 2)})",
        }
    )

    # 6. Career page & ATS availability
    w_cat = w["career_and_ats"]
    p_cat = 0.0
    if signals.career_verified_count > 0:
        p_cat += w_cat * 0.55
    elif signals.career_total_count > 0:
        p_cat += w_cat * 0.25
    if signals.ats_count > 0:
        p_cat += w_cat * 0.45
    p_cat = round(min(w_cat, p_cat), 2)
    reasons.append(
        {
            "factor": "career_and_ats",
            "points": p_cat,
            "max": w_cat,
            "reason": f"{signals.career_verified_count} verified / {signals.career_total_count} total career sites; {signals.ats_count} ATS boards",
        }
    )

    # 7. Verified hiring & permission evidence quality
    w_hir = w["hiring_and_rights"]
    p_hir = 0.0
    if signals.active_job_count > 0:
        p_hir += w_hir * 0.5
    if signals.has_active_grant:
        p_hir += w_hir * 0.5
    elif signals.best_evidence_quality in ("terms_documented", "explicit_written", "official_employer"):
        p_hir += w_hir * 0.35
    elif signals.best_evidence_quality == "robots_only":
        p_hir += w_hir * 0.05
    p_hir = round(min(w_hir, p_hir), 2)
    reasons.append(
        {
            "factor": "hiring_and_rights",
            "points": p_hir,
            "max": w_hir,
            "reason": f"{signals.active_job_count} verified live jobs; evidence='{signals.best_evidence_quality}'",
        }
    )

    # 8. Freshness, completeness & retry penalty
    w_fresh = w["freshness_and_completeness"]
    p_fresh = 0.0
    if company.last_verified_at and company.last_verified_at >= now() - timedelta(days=30):
        p_fresh += w_fresh * 0.55
    if company.description and len(company.description.strip()) >= 20:
        p_fresh += w_fresh * 0.25
    if company.discovery_attempts == 0:
        p_fresh += w_fresh * 0.2
    elif ws in ("unreachable", "invalid", "rejected", "suspicious") and company.discovery_attempts > 1:
        p_fresh -= min(w_fresh, float(company.discovery_attempts) * 2.0)
    p_fresh = round(max(0.0, min(w_fresh, p_fresh)), 2)
    reasons.append(
        {
            "factor": "freshness_completeness",
            "points": p_fresh,
            "max": w_fresh,
            "reason": f"Attempts={company.discovery_attempts}; last_verified={'yes' if company.last_verified_at else 'never'}",
        }
    )

    total = round(max(0.0, min(100.0, sum(r["points"] for r in reasons))), 2)
    tier = tier_for_score(total)
    return total, tier, reasons


def score_single_company(db, company: Company, *, commit: bool = True) -> dict:
    weights = get_priority_weights(db)
    sig = _load_signals_map(db, company_ids=[company.id]).get(company.id, CompanySignals())
    score, tier, reasons = compute_company_priority(company, sig, weights)
    company.priority_score = score
    company.priority_tier = tier
    company.priority_reasons_json = json.dumps(reasons)
    company.priority_version = PRIORITY_VERSION
    company.priority_calculated_at = now()
    if commit:
        db.commit()
    return {"company_id": company.id, "priority_score": score, "priority_tier": tier, "reasons": reasons}


def _load_signals_map(db, company_ids: list[int] | None = None) -> dict[int, CompanySignals]:
    sigs: dict[int, CompanySignals] = {}

    def get_s(cid: int) -> CompanySignals:
        s = sigs.get(cid)
        if s is None:
            s = CompanySignals()
            sigs[cid] = s
        return s

    cs_q = select(CareerSite.company_id, CareerSite.verification_status, CareerSite.ats_provider, CareerSite.discovery_method, CareerSite.source_id)
    if company_ids is not None:
        cs_q = cs_q.where(CareerSite.company_id.in_(company_ids))
    source_ids_for_comp: dict[int, set[int]] = {}
    for cid, vstat, ats, dmeth, sid in db.execute(cs_q).all():
        if dmeth == "rejected" or vstat == "rejected":
            continue
        s = get_s(cid)
        s.career_total_count += 1
        if vstat == "verified":
            s.career_verified_count += 1
        if ats:
            s.ats_count += 1
        if sid:
            source_ids_for_comp.setdefault(cid, set()).add(sid)

    job_q = select(Job.company_id, func.count(Job.id)).where(visible()).group_by(Job.company_id)
    if company_ids is not None:
        job_q = job_q.where(Job.company_id.in_(company_ids))
    for cid, cnt in db.execute(job_q).all():
        get_s(cid).active_job_count = int(cnt)

    # Map source permissions cleanly
    perm_rows = db.execute(
        select(
            Permission.source_id,
            Permission.evidence_quality,
            Permission.evidence_url,
            Permission.collection_allowed,
            Permission.republication_allowed,
            Permission.revoked_at,
            Source.enabled,
            Source.status,
        ).join(Source, Source.id == Permission.source_id)
    ).all()
    quality_rank = {"unverified": 0, "robots_only": 1, "terms_documented": 2, "explicit_written": 3, "official_employer": 4}
    source_info = {
        sid: (
            eq,
            bool(en and st == "approved" and col and rep and rev is None and not is_robots_evidence_url(ev_url) and eq != "robots_only"),
        )
        for sid, eq, ev_url, col, rep, rev, en, st in perm_rows
    }
    for cid, sids in source_ids_for_comp.items():
        s = get_s(cid)
        best_r = -1
        for sid in sids:
            if sid in source_info:
                eq, active_ok = source_info[sid]
                if active_ok:
                    s.has_active_grant = True
                r = quality_rank.get(eq, 0)
                if r > best_r:
                    best_r = r
                    s.best_evidence_quality = eq
    return sigs


def recompute_all_company_priorities(db, *, limit: int | None = None) -> dict:
    weights = get_priority_weights(db)
    sigs = _load_signals_map(db)
    tier_counts = {"P0": 0, "P1": 0, "P2": 0, "P3": 0, "P4": 0}
    ts = now()
    query = select(Company).order_by(Company.id)
    if limit is not None:
        query = query.limit(limit)

    batch_cnt = 0
    total = 0
    for comp in db.scalars(query).yield_per(250):
        score, tier, reasons = compute_company_priority(comp, sigs.get(comp.id, CompanySignals()), weights)
        comp.priority_score = score
        comp.priority_tier = tier
        comp.priority_reasons_json = json.dumps(reasons)
        comp.priority_version = PRIORITY_VERSION
        comp.priority_calculated_at = ts
        tier_counts[tier] += 1
        total += 1
        batch_cnt += 1
        if batch_cnt >= 250:
            db.commit()
            batch_cnt = 0
    db.commit()
    return {"scored": total, "tiers": tier_counts, "version": PRIORITY_VERSION}

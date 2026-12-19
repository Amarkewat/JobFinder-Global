"""Offline company enrichment: geographic normalization, legal/display names, IDs, and evidence-based industry."""
from __future__ import annotations

import json
import re

from sqlalchemy import select

from ..database import now
from ..models import Company, CompanyDiscoveryRun
from .india_geo import (
    AMBIGUOUS_INDIAN_CITIES,
    CITY_TO_STATE,
    infer_industry_from_evidence,
    infer_state_from_postal_code,
    normalize_indian_state,
)

_CORP_SUFFIX_RE = re.compile(
    r"\s*(?:,?\s*\b(?:PVT\.?\s*LTD\.?|PRIVATE\s+LIMITED|LIMITED|LTD\.?|LLP|INC\.?|CORP\.?|CORPORATION|LLC|GMBH)\b)+\s*$",
    re.IGNORECASE,
)
_ACRONYMS = {"it", "ai", "ml", "bpo", "kpo", "llp", "usa", "uk", "uae", "ev", "hr", "ui", "ux", "api", "hrms"}


def clean_display_name(raw_name: str) -> str:
    """Create a readable display name from a registered corporate name without losing acronyms."""
    trimmed = _CORP_SUFFIX_RE.sub("", " ".join(raw_name.split())).strip(" ,.-")
    if not trimmed:
        return " ".join(raw_name.split())[:160]
    words: list[str] = []
    for tok in trimmed.split():
        low = tok.lower()
        if low in _ACRONYMS:
            words.append(tok.upper())
        elif tok.isupper() or tok.islower():
            words.append(tok.capitalize())
        else:
            words.append(tok)
    return " ".join(words)[:160]


def _parse_metadata(raw: str | None) -> dict:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}


def extract_registration_id(company: Company, meta: dict | None = None) -> str | None:
    if company.registration_id:
        return company.registration_id
    m = meta if meta is not None else _parse_metadata(company.discovery_metadata)
    for key in ("lei", "cin", "registration_id", "registration_number"):
        val = m.get(key)
        if isinstance(val, str) and 4 <= len(val.strip()) <= 64:
            return val.strip().upper()
    return None


def enrich_company_record_offline(company: Company) -> dict[str, bool | str | None]:
    """Enrich one Company row purely locally without guessing missing/ambiguous locations or external requests."""
    changed = False
    state_filled = False
    industry_enriched = False
    reg_extracted = False
    display_set = False
    ambiguous_city = False

    meta = _parse_metadata(company.discovery_metadata)
    if not company.legal_name:
        company.legal_name = company.name
        changed = True
    clean_disp = clean_display_name(company.legal_name)
    if company.display_name != clean_disp:
        company.display_name = clean_disp
        display_set = True
        changed = True

    reg_id = extract_registration_id(company, meta)
    if reg_id and company.registration_id != reg_id:
        company.registration_id = reg_id
        reg_extracted = True
        changed = True

    if not company.postal_code and isinstance(meta.get("postal_code"), str) and meta["postal_code"].strip():
        company.postal_code = meta["postal_code"].strip()[:20]
        changed = True
    if not company.address_line and isinstance(meta.get("address_line"), str) and meta["address_line"].strip():
        company.address_line = meta["address_line"].strip()[:500]
        changed = True

    # Normalize existing city/state values strictly without guessing ambiguous cities.
    if company.country == "IN":
        city_clean = " ".join((company.city or "").split())
        if city_clean:
            low_city = city_clean.lower()
            if low_city in AMBIGUOUS_INDIAN_CITIES and not company.state:
                ambiguous_city = True
            elif low_city in CITY_TO_STATE:
                canon_city, canon_state = CITY_TO_STATE[low_city]
                if company.city != canon_city:
                    company.city = canon_city
                    changed = True
                if not company.state:
                    company.state = canon_state
                    state_filled = True
                    changed = True
        if company.state:
            norm_st = normalize_indian_state(company.state)
            if norm_st and company.state != norm_st:
                company.state = norm_st
                changed = True
        elif company.postal_code:
            pin_state = infer_state_from_postal_code(company.postal_code)
            if pin_state:
                company.state = pin_state
                state_filled = True
                changed = True
            else:
                ambiguous_city = True
        elif not company.state:
            # Check address_line text only if it names a full Indian state cleanly
            if company.address_line:
                for cand in re.split(r"[,;\n]+", company.address_line):
                    st = normalize_indian_state(cand)
                    if st and cand.strip().lower() not in AMBIGUOUS_INDIAN_CITIES and len(cand.strip()) > 2:
                        if st != cand.strip()[:120] or st in {v[1] for v in CITY_TO_STATE.values()}:
                            company.state = st
                            state_filled = True
                            changed = True
                            break

    # Evidence-based industry enrichment only when unset/other (never overwrites curated labels).
    if company.industry == "other":
        canon_ind, sub_ind = infer_industry_from_evidence(
            company.legal_name or company.name,
            description=company.description,
            sector=company.sector,
        )
        if canon_ind != "other":
            company.industry = canon_ind
            industry_enriched = True
            changed = True
            if sub_ind:
                meta["sub_industry"] = sub_ind
        elif sub_ind and not meta.get("sub_industry"):
            meta["sub_industry"] = sub_ind

    if changed:
        meta["offline_enriched_at"] = now().isoformat()
        company.discovery_metadata = json.dumps(meta)

    return {
        "changed": changed,
        "state_filled": state_filled,
        "industry_enriched": industry_enriched,
        "reg_extracted": reg_extracted,
        "display_set": display_set,
        "ambiguous_city": ambiguous_city,
    }


def run_offline_enrichment(db, *, limit: int | None = None, recompute_priority: bool = True) -> dict:
    """Enrich existing companies incrementally without making any outbound network calls."""
    from .priority import recompute_all_company_priorities

    run = CompanyDiscoveryRun(
        adapter_name="offline_enrichment",
        country="IN",
        status="running",
        notes="Local state, legal/display name, registration ID, and evidence-based industry enrichment",
    )
    db.add(run)
    db.commit()

    stats = {
        "processed": 0,
        "updated": 0,
        "states_filled": 0,
        "industries_enriched": 0,
        "registration_ids_extracted": 0,
        "display_names_set": 0,
        "ambiguous_skipped": 0,
    }
    try:
        query = select(Company).order_by(Company.id)
        if limit is not None:
            query = query.limit(limit)

        batch_counter = 0
        for comp in db.scalars(query).yield_per(250):
            stats["processed"] += 1
            res = enrich_company_record_offline(comp)
            if res["changed"]:
                stats["updated"] += 1
            if res["state_filled"]:
                stats["states_filled"] += 1
            if res["industry_enriched"]:
                stats["industries_enriched"] += 1
            if res["reg_extracted"]:
                stats["registration_ids_extracted"] += 1
            if res["display_set"]:
                stats["display_names_set"] += 1
            if res["ambiguous_city"]:
                stats["ambiguous_skipped"] += 1
            batch_counter += 1
            if batch_counter >= 250:
                db.commit()
                batch_counter = 0
        db.commit()

        priority_summary = recompute_all_company_priorities(db) if recompute_priority else None
        run.discovered_count = stats["processed"]
        run.updated_count = stats["updated"]
        run.skipped_count = stats["ambiguous_skipped"]
        run.status = "completed"
        run.finished_at = now()
        run.notes = json.dumps(stats)
        db.commit()
        return {**stats, "priority_summary": priority_summary}
    except Exception as exc:
        db.rollback()
        run.status = "failed"
        run.finished_at = now()
        run.notes = str(exc)[:500]
        db.add(run)
        db.commit()
        raise

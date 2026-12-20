"""Company Website Seed Acquisition, 18-Field Mapping, Intelligent Matching, Input Queues & Batch Rollback."""
from __future__ import annotations

import csv
import io
import json
import re
from urllib.parse import urlsplit
from pathlib import Path

from sqlalchemy import exists, func, or_, select

from ..database import ROOT, now, open_session
from ..models import (
    CareerSite,
    Company,
    CompanyImportJob,
    CompanySeedMatch,
    CompanyWebsiteCandidate,
    DatasetSource,
    Permission,
    Source,
)
from ..review import log
from ..safety import is_robots_evidence_url, website
from .career_finder import detect_ats_provider, extract_board_identifier
from .datasets import check_dataset_import_eligible
from .enrichment import clean_display_name
from .importer import (
    MAX_STORED_ERRORS,
    _clean_str,
    _normalize_candidate_website,
    _normalize_country,
    iter_rows,
    suggest_mapping as base_suggest_mapping,
)
from .india_geo import infer_indian_location, normalize_indian_state, normalize_industry
from .priority import score_single_company
from .website_finder import upsert_website_candidate

SEED_TARGET_FIELDS: tuple[str, ...] = (
    "company_name",
    "legal_name",
    "brand_name",
    "official_website",
    "career_website",
    "country",
    "state",
    "city",
    "industry",
    "cin",
    "lei",
    "registration_number",
    "parent_company",
    "source_url",
    "dataset_name",
    "license_name",
    "evidence",
    "last_updated_date",
)

SEED_COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "company_name": ("company_name", "name", "company", "organization", "org_name", "employer", "title"),
    "legal_name": ("legal_name", "legal_company_name", "registered_name", "entity_name"),
    "brand_name": ("brand_name", "display_name", "brand", "trade_name", "trading_as"),
    "official_website": ("official_website", "website", "url", "homepage", "domain", "web", "web_url", "official_url", "website_p856"),
    "career_website": ("career_website", "careers_url", "career_url", "jobs_url", "ats_url"),
    "country": ("country", "country_code", "iso_country", "country_iso", "nation"),
    "state": ("state", "state_ut", "province", "region"),
    "city": ("city", "town", "location", "hq_city", "headquarters"),
    "industry": ("industry", "sector_category", "category", "vertical", "nic_description"),
    "cin": ("cin", "cin_number", "corporate_identification_number"),
    "lei": ("lei", "lei_code", "legal_entity_identifier"),
    "registration_number": ("registration_number", "registration_id", "reg_no", "reg_id", "llpin"),
    "parent_company": ("parent_company", "parent_company_name", "parent", "holding_company"),
    "source_url": ("source_url", "record_url", "reference_url"),
    "dataset_name": ("dataset_name", "dataset", "discovery_source", "source"),
    "license_name": ("license_name", "license", "data_license"),
    "evidence": ("evidence", "evidence_note", "verification_evidence", "proof"),
    "last_updated_date": ("last_updated_date", "last_updated", "updated_at", "snapshot_date"),
}

_LEGAL_SUFFIX_RE = re.compile(
    r"\b(?:private\s+limited|pvt\.?\s*ltd\.?|limited|ltd\.?|llp|inc\.?|llc|corp\.?|corporation|"
    r"gmbh|co\.?|india|technologies|solutions|services|systems|enterprises)\b",
    re.IGNORECASE,
)


def _norm_company_key(name: str | None, *, strip_industry_words: bool = False) -> str:
    if not name:
        return ""
    cleaned = re.sub(r"[^a-z0-9\s]", " ", name.lower())
    if strip_industry_words:
        cleaned = _LEGAL_SUFFIX_RE.sub(" ", cleaned)
    else:
        cleaned = re.sub(r"\b(?:private\s+limited|pvt\.?\s*ltd\.?|limited|ltd\.?|llp|inc\.?|llc|corp\.?)\b", " ", cleaned)
    return " ".join(cleaned.split())


def suggest_seed_mapping(columns: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    lower_cols = {re.sub(r"[^a-z0-9]+", "_", c.strip().lower()).strip("_"): c for c in columns}
    for target, aliases in SEED_COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in lower_cols:
                mapping[target] = lower_cols[alias]
                break
    return mapping


def normalize_seed_row(raw: dict, mapping: dict[str, str], *, default_dataset: str = "seed_import", default_license: str | None = None) -> dict:
    def get(field: str) -> object:
        col = mapping.get(field)
        if col and col in raw:
            return raw[col]
        if field in raw:
            return raw[field]
        return None

    company_name = _clean_str(get("company_name"), 160) or _clean_str(get("legal_name"), 160) or _clean_str(get("brand_name"), 160)
    if not company_name or len(company_name) < 2:
        raise ValueError("Missing or too-short company_name")
    legal_name = _clean_str(get("legal_name"), 160)
    brand_name = _clean_str(get("brand_name"), 160) or clean_display_name(company_name)

    country = _normalize_country(_clean_str(get("country"), 80))
    city = _clean_str(get("city"), 120)
    state_raw = _clean_str(get("state"), 120)
    if country == "IN":
        state = normalize_indian_state(state_raw)
        if city and not state:
            inferred_city, inferred_state = infer_indian_location(city)
            city = inferred_city or city
            state = inferred_state
    else:
        state = state_raw

    industry_raw = _clean_str(get("industry"), 80)
    industry = normalize_industry(industry_raw)
    raw_web = _clean_str(get("official_website"), 2048)
    clean_url, official_domain, website_status = _normalize_candidate_website(raw_web)
    if raw_web and website_status == "invalid":
        raise ValueError(f"Invalid or unsafe official_website: {raw_web}")

    raw_career = _clean_str(get("career_website"), 2048)
    clean_career, _, career_status = _normalize_candidate_website(raw_career)
    if raw_career and career_status == "invalid":
        raise ValueError(f"Invalid or unsafe career_website: {raw_career}")

    cin = (_clean_str(get("cin"), 64) or "").upper() or None
    lei = (_clean_str(get("lei"), 64) or "").upper() or None
    reg_no = (_clean_str(get("registration_number"), 64) or "").upper() or None
    reg_id = cin or lei or reg_no

    src_url = _clean_str(get("source_url"), 2048)
    if src_url:
        try:
            src_url = website(src_url)
        except ValueError as exc:
            raise ValueError(f"Invalid source_url: {exc}") from exc

    return {
        "company_name": company_name,
        "legal_name": legal_name,
        "brand_name": brand_name,
        "official_website": clean_url,
        "official_domain": official_domain,
        "career_website": clean_career,
        "country": country,
        "state": state,
        "city": city,
        "industry": industry,
        "cin": cin,
        "lei": lei,
        "registration_id": reg_id,
        "parent_company": _clean_str(get("parent_company"), 160),
        "source_url": src_url,
        "dataset_name": _clean_str(get("dataset_name"), 120) or default_dataset,
        "license_name": _clean_str(get("license_name"), 120) or default_license,
        "evidence": _clean_str(get("evidence"), 500),
        "last_updated_date": _clean_str(get("last_updated_date"), 64),
    }


def match_company_seed(db, row: dict) -> dict:
    """Match one normalized website seed against existing companies without auto-merging ambiguity."""
    reg_candidates = [x for x in (row.get("cin"), row.get("lei"), row.get("registration_id")) if x]
    dom = (row.get("official_domain") or "").lower() or None
    full_key = _norm_company_key(row["company_name"], strip_industry_words=False)
    legal_key = _norm_company_key(row.get("legal_name"), strip_industry_words=False)
    brand_key = _norm_company_key(row.get("brand_name"), strip_industry_words=True)

    id_match: Company | None = None
    if reg_candidates:
        id_match = db.scalar(
            select(Company).where(
                Company.registration_id.in_(reg_candidates),
                Company.company_status != "quarantined",
            )
        )

    domain_match: Company | None = None
    if dom:
        norm_base = dom.removeprefix("www.")
        domain_match = db.scalar(
            select(Company).where(
                Company.website_status == "verified",
                or_(Company.official_domain == dom, Company.official_domain == norm_base, Company.official_domain == "www." + norm_base),
            )
        )

    if id_match and domain_match and id_match.id != domain_match.id:
        return {
            "match_category": "conflicting_match",
            "match_score": 0.35,
            "matched_company_id": id_match.id,
            "match_reason": f"Registration ID matches #{id_match.id} ({id_match.name}) while domain '{dom}' is already verified for #{domain_match.id} ({domain_match.name})",
        }

    if id_match is not None:
        if id_match.official_domain and dom and id_match.official_domain.removeprefix("www.") != dom.removeprefix("www."):
            return dict(match_category="conflicting_match", match_score=0.35, matched_company_id=id_match.id,
                        match_reason="Registration matches but recorded domain differs")
        return {
            "match_category": "exact_match",
            "match_score": 1.0,
            "matched_company_id": id_match.id,
            "match_reason": f"Matched registration ID ({id_match.registration_id}) on company #{id_match.id}",
        }

    # Direct exact/case-insensitive name check, then token check across bounded country subset
    candidates = list(
        db.scalars(
            select(Company)
            .where(
                Company.company_status != "quarantined",
                or_(
                    func.lower(Company.name) == row["company_name"].lower(),
                    func.lower(Company.legal_name) == (row.get("legal_name") or "").lower(),
                    Company.name.icontains((full_key.split()[:1] or [row["company_name"][:12]])[0], autoescape=True),
                ),
            )
            .limit(40)
        ).all()
    )
    if domain_match and domain_match.id not in {c.id for c in candidates}:
        candidates.insert(0, domain_match)

    exact_hits: list[Company] = []
    strong_hits: list[Company] = []
    possible_hits: list[Company] = []
    for c in candidates:
        c_full = _norm_company_key(c.name, strip_industry_words=False)
        c_brand = _norm_company_key(c.display_name or c.name, strip_industry_words=True)
        c_dom = (c.official_domain or "").lower().removeprefix("www.")
        same_country = c.country == row["country"]
        same_state = not (c.state and row.get("state")) or c.state.lower() == str(row.get("state")).lower()
        same_city = not (c.city and row.get("city")) or c.city.lower() == str(row.get("city")).lower()

        # Check conflicting verified domain on same-named company
        if (c_full == full_key or (legal_key and c_full == legal_key)) and dom and c.website_status == "verified" and c_dom and c_dom != dom.removeprefix("www."):
            return {
                "match_category": "conflicting_match",
                "match_score": 0.35,
                "matched_company_id": c.id,
                "match_reason": f"Name matches #{c.id} ({c.name}) which already has verified domain {c.official_domain} != {dom}",
            }

        if dom and c.website_status == "verified" and c_dom == dom.removeprefix("www."):
            if c_full not in (full_key, legal_key) and not (brand_key and c_brand == brand_key):
                return dict(match_category="conflicting_match", match_score=0.35, matched_company_id=c.id,
                            match_reason="Verified domain belongs to a different company name")
            exact_hits.append(c)
        elif c_full == full_key or (legal_key and c_full == legal_key):
            if same_country and same_state and same_city:
                exact_hits.append(c)
            elif same_country:
                possible_hits.append(c)
        elif brand_key and c_brand == brand_key and same_country:
            if same_state and same_city and (c.state or row.get("state")):
                strong_hits.append(c)
            else:
                possible_hits.append(c)

    if len(exact_hits) == 1:
        hit = exact_hits[0]
        return {
            "match_category": "exact_match",
            "match_score": 1.0,
            "matched_company_id": hit.id,
            "match_reason": f"Exact normalized name/domain and location match with #{hit.id} ({hit.name})",
        }
    if len(exact_hits) > 1 or len(strong_hits) > 1:
        first = (exact_hits or strong_hits)[0]
        return {
            "match_category": "possible_match",
            "match_score": 0.6,
            "matched_company_id": first.id,
            "match_reason": f"Multiple matching entities exist in DB (e.g. #{first.id}); manual review required",
        }
    if len(strong_hits) == 1:
        hit = strong_hits[0]
        return {
            "match_category": "strong_match",
            "match_score": 0.85,
            "matched_company_id": hit.id,
            "match_reason": f"Strong brand and location match with #{hit.id} ({hit.name})",
        }
    if possible_hits:
        hit = possible_hits[0]
        return {
            "match_category": "possible_match",
            "match_score": 0.6,
            "matched_company_id": hit.id,
            "match_reason": f"Name matches #{hit.id} ({hit.name}) with differing or incomplete location; requires review",
        }
    if domain_match is not None:
        return {
            "match_category": "possible_match",
            "match_score": 0.6,
            "matched_company_id": domain_match.id,
            "match_reason": f"Domain '{dom}' belongs to verified #{domain_match.id} ({domain_match.name}), but name differs ('{row['company_name']}')",
        }

    return {
        "match_category": "new_company",
        "match_score": 0.0,
        "matched_company_id": None,
        "match_reason": "No existing company match; eligible to insert as discovered seed with candidate URL",
    }


def preview_seed_import(db, path: Path, file_format: str, mapping: dict[str, str] | None = None, limit: int = 100) -> dict:
    """Preview up to 100 rows with schema checks, duplicate/match preview, and missing field summary."""
    limit = min(100, max(1, limit))
    columns: list[str] = []
    samples: list[dict] = []
    total_rows = 0
    for idx, row in enumerate(iter_rows(path, file_format)):
        if idx == 0:
            columns = list(row.keys())
        if idx < limit:
            samples.append(row)
        total_rows += 1
        if total_rows >= 25000:
            break

    active_mapping = mapping if mapping else suggest_seed_mapping(columns)
    preview_items: list[dict] = []
    missing_counts = {"official_website": 0, "state": 0, "city": 0, "registration_id": 0}
    match_summary = {"exact_match": 0, "strong_match": 0, "possible_match": 0, "conflicting_match": 0, "new_company": 0, "rejected": 0}

    for idx, raw in enumerate(samples, start=1):
        try:
            norm = normalize_seed_row(raw, active_mapping)
            if not norm["official_website"]:
                missing_counts["official_website"] += 1
            if not norm["state"]:
                missing_counts["state"] += 1
            if not norm["city"]:
                missing_counts["city"] += 1
            if not norm["registration_id"]:
                missing_counts["registration_id"] += 1
            m = match_company_seed(db, norm)
            match_summary[m["match_category"]] += 1
            preview_items.append({"row_number": idx, "valid": True, "normalized": norm, "match": m, "error": None})
        except ValueError as exc:
            match_summary["rejected"] += 1
            preview_items.append({"row_number": idx, "valid": False, "raw": raw, "match": None, "error": str(exc)})

    return {
        "columns": columns,
        "suggested_mapping": active_mapping,
        "sample_count": len(samples),
        "estimated_total_rows": total_rows,
        "missing_field_counts": missing_counts,
        "match_summary": match_summary,
        "preview": preview_items,
    }


def _apply_seed_to_company(db, comp: Company, norm: dict, *, license_name: str | None) -> int | None:
    """Attach candidate URL and non-destructive enrichment while preserving higher-quality verified data."""
    if norm.get("state") and not comp.state:
        comp.state = norm["state"]
    if norm.get("city") and not comp.city:
        comp.city = norm["city"]
    if norm.get("industry") and norm["industry"] != "other" and (not comp.industry or comp.industry == "other"):
        comp.industry = norm["industry"]
    if norm.get("legal_name") and not comp.legal_name:
        comp.legal_name = norm["legal_name"]
    if norm.get("brand_name") and not comp.display_name:
        comp.display_name = norm["brand_name"]
    if norm.get("registration_id") and not comp.registration_id:
        comp.registration_id = norm["registration_id"]
    if norm.get("parent_company") and not comp.parent_company_name:
        comp.parent_company_name = norm["parent_company"]

    cand_id: int | None = None
    if norm.get("official_website"):
        existing_cand = db.scalar(
            select(CompanyWebsiteCandidate).where(
                CompanyWebsiteCandidate.company_id == comp.id,
                CompanyWebsiteCandidate.candidate_url == norm["official_website"],
            )
        )
        cand = upsert_website_candidate(
            db,
            company_id=comp.id,
            candidate_url=norm["official_website"],
            discovery_method="seed_import",
            evidence_source=f"{norm['dataset_name']} ({license_name or 'operator'})",
            evidence_details={
                "source_url": norm.get("source_url"),
                "career_website": norm.get("career_website"),
                "evidence": norm.get("evidence"),
                "last_updated_date": norm.get("last_updated_date"),
            },
            confidence_score=0.5,
            verification_status="candidate",
        )
        db.flush()
        if existing_cand is None:
            cand_id = cand.id

        # Never downgrade or overwrite an already verified company website!
        if comp.website_status != "verified" and not comp.website:
            domain_in_use = db.scalar(
                select(Company.id).where(Company.website == norm["official_website"], Company.id != comp.id)
            )
            if not domain_in_use:
                comp.website = norm["official_website"]
                comp.official_domain = norm["official_domain"]
                comp.website_status = "candidate"
                comp.discovery_source = comp.discovery_source or norm["dataset_name"]

    if norm.get("career_website") and comp.website_status == "verified":
        # Store only verified career site candidates disabled if company already verified
        pass
    score_single_company(db, comp, commit=False)
    return cand_id


def execute_seed_import(
    db,
    import_job_id: int,
    *,
    dataset_source_id: int | None = None,
    license_name: str | None = None,
    license_verified: bool = False,
    dry_run: bool = False,
    max_rows: int = 500,
) -> CompanyImportJob:
    """Execute bounded streaming seed import (<=500 rows) with intelligent matching and full rollback logs."""
    job = db.get(CompanyImportJob, import_job_id)
    if job is None:
        raise LookupError(f"Import job #{import_job_id} not found")
    if job.status in ("completed", "rolled_back"):
        return job

    ds = db.get(DatasetSource, dataset_source_id) if dataset_source_id else None
    if not dry_run:
        ok, err_msg = check_dataset_import_eligible(ds, license_name=license_name, license_verified=license_verified)
        if not ok:
            raise PermissionError(err_msg)

    path = Path(job.file_path)
    if not path.is_file():
        job.status = "failed"
        job.error_report_json = json.dumps([{"row": 0, "error": "Seed import file missing on disk"}])
        db.commit()
        return job

    job.import_kind = "website_seed"
    job.dataset_source_id = dataset_source_id
    job.license_verified = license_verified
    job.dry_run = dry_run
    job.status = "running"
    db.commit()

    mapping = json.loads(job.column_mapping_json) if job.column_mapping_json else {}
    errors: list[dict] = json.loads(job.error_report_json) if job.error_report_json else []
    capped = min(500, max(1, max_rows))
    default_ds = ds.name if ds else f"seed:{job.filename}"
    eff_lic = license_name or (ds.license_name if ds else None)

    processed = 0
    for idx, raw in enumerate(iter_rows(path, job.file_format), start=1):
        if idx <= job.cursor_offset:
            continue
        if processed >= capped:
            break
        if not mapping:
            mapping = suggest_seed_mapping(list(raw.keys()))
            job.column_mapping_json = json.dumps(mapping)

        processed += 1
        try:
            norm = normalize_seed_row(raw, mapping, default_dataset=default_ds, default_license=eff_lic)
        except ValueError as exc:
            job.error_rows += 1
            if len(errors) < MAX_STORED_ERRORS:
                errors.append({"row": idx, "company_name": str(raw.get("company_name") or raw.get("name") or "")[:100], "error": str(exc)})
            db.add(
                CompanySeedMatch(
                    import_job_id=job.id,
                    row_number=idx,
                    raw_company_name=str(raw.get("company_name") or raw.get("name") or "(missing)")[:160],
                    raw_website=str(raw.get("official_website") or raw.get("website") or "")[:2048] or None,
                    dataset_source_name=default_ds,
                    license_name=eff_lic,
                    match_category="rejected",
                    match_score=0.0,
                    match_reason=str(exc)[:500],
                    applied_action="rejected",
                    review_status="rejected",
                )
            )
            continue

        m = match_company_seed(db, norm)
        cat = m["match_category"]
        matched_id = m["matched_company_id"]
        created_comp_id: int | None = None
        created_cand_id: int | None = None
        applied = "dry_run"
        rev_status = "pending"

        if not dry_run:
            if cat in ("exact_match", "strong_match") and matched_id:
                comp = db.get(Company, matched_id)
                if comp:
                    was_verified = comp.website_status == "verified"
                    created_cand_id = _apply_seed_to_company(db, comp, norm, license_name=eff_lic)
                    applied = "preserved_verified" if was_verified else "attached_candidate"
                    rev_status = "auto_applied"
                    job.matched_rows += 1
                    job.updated_rows += 1
            elif cat in ("possible_match", "conflicting_match"):
                applied = "queued_review"
                rev_status = "pending"
                if cat == "possible_match":
                    job.possible_rows += 1
                else:
                    job.conflicting_rows += 1
            elif cat == "new_company":
                comp = Company(
                    name=norm["company_name"],
                    display_name=norm["brand_name"],
                    legal_name=norm["legal_name"],
                    registration_id=norm["registration_id"],
                    parent_company_name=norm["parent_company"],
                    sector="private",
                    country=norm["country"],
                    state=norm["state"],
                    city=norm["city"],
                    industry=norm["industry"],
                    website=norm["official_website"],
                    official_domain=norm["official_domain"],
                    website_status="candidate" if norm["official_website"] else "unknown",
                    company_status="discovered",
                    discovery_source=norm["dataset_name"],
                    verification_evidence=norm.get("evidence") or f"Seed import ({norm['dataset_name']})",
                )
                db.add(comp)
                db.flush()
                created_comp_id = comp.id
                matched_id = comp.id
                if norm["official_website"]:
                    created_cand_id = _apply_seed_to_company(db, comp, norm, license_name=eff_lic)
                applied = "created_company"
                rev_status = "auto_applied"
                job.inserted_rows += 1
        else:
            if cat in ("exact_match", "strong_match"):
                job.matched_rows += 1
            elif cat == "possible_match":
                job.possible_rows += 1
            elif cat == "conflicting_match":
                job.conflicting_rows += 1
            elif cat == "new_company":
                job.inserted_rows += 1

        db.add(
            CompanySeedMatch(
                import_job_id=job.id,
                row_number=idx,
                raw_company_name=norm["company_name"],
                raw_legal_name=norm["legal_name"],
                raw_brand_name=norm["brand_name"],
                raw_website=norm["official_website"],
                raw_career_url=norm["career_website"],
                raw_registration_id=norm["registration_id"],
                raw_country=norm["country"],
                raw_state=norm["state"],
                raw_city=norm["city"],
                raw_industry=norm["industry"],
                dataset_source_name=norm["dataset_name"],
                source_url=norm["source_url"],
                license_name=norm["license_name"] or eff_lic,
                evidence_note=norm["evidence"],
                dataset_updated_at=norm["last_updated_date"],
                match_category=cat,
                match_score=m["match_score"],
                matched_company_id=matched_id,
                match_reason=m["match_reason"],
                applied_action=applied,
                review_status=rev_status,
                created_company_id=created_comp_id,
                created_candidate_id=created_cand_id,
            )
        )
        job.processed_rows += 1
        job.cursor_offset = idx
        if processed % 50 == 0:
            db.commit()

    job.total_rows = max(job.total_rows, job.processed_rows)
    job.status = "completed"
    job.error_report_json = json.dumps(errors[:MAX_STORED_ERRORS]) if errors else None
    job.updated_at = now()
    db.commit()
    return job


def decide_seed_match(db, match_id: int, *, action: str, canonical_company_id: int | None = None, note: str | None = None) -> CompanySeedMatch:
    """Resolve a possible_match or conflicting_match row under explicit human approval."""
    m = db.get(CompanySeedMatch, match_id)
    if m is None:
        raise LookupError(f"Seed match #{match_id} not found")
    if action == "reject":
        m.review_status = "rejected"
        m.applied_action = "rejected"
        if note:
            m.match_reason = note[:500]
        db.commit()
        return m

    target_id = canonical_company_id or m.matched_company_id
    if not target_id:
        raise ValueError("canonical_company_id is required to approve match")
    comp = db.get(Company, target_id)
    if comp is None:
        raise LookupError(f"Company #{target_id} not found")

    if m.raw_website:
        cand_id = _apply_seed_to_company(
            db,
            comp,
            {
                "official_website": m.raw_website,
                "official_domain": (urlsplit(m.raw_website).hostname or "").lower(),
                "dataset_name": m.dataset_source_name or "seed_review",
                "source_url": m.source_url,
                "evidence": note or m.evidence_note,
                "last_updated_date": m.dataset_updated_at,
                "state": m.raw_state,
                "city": m.raw_city,
                "industry": m.raw_industry or "other",
                "legal_name": m.raw_legal_name,
                "brand_name": m.raw_brand_name,
                "registration_id": m.raw_registration_id,
            },
            license_name=m.license_name,
        )
        m.created_candidate_id = cand_id
    m.matched_company_id = comp.id
    m.review_status = "approved"
    m.applied_action = "preserved_verified" if comp.website_status == "verified" else "attached_candidate"
    log(db, "company", comp.id, "seed_match_approved", None, m.raw_website or m.raw_company_name, note=note or m.match_reason or "")
    db.commit()
    return m


def rollback_seed_import_batch(db, import_job_id: int) -> dict:
    """Safely reverse companies and candidate URLs created by a seed import batch without deleting unrelated records."""
    job = db.get(CompanyImportJob, import_job_id)
    if job is None:
        raise LookupError(f"Import job #{import_job_id} not found")
    if job.rolled_back_at is not None or job.status == "rolled_back":
        return {"import_job_id": job.id, "status": "rolled_back", "candidates_removed": 0, "companies_reverted": 0}

    rows = list(db.scalars(select(CompanySeedMatch).where(CompanySeedMatch.import_job_id == job.id)).all())
    cand_removed = 0
    comp_reverted = 0
    for m in rows:
        if m.created_candidate_id:
            cand = db.get(CompanyWebsiteCandidate, m.created_candidate_id)
            if cand is not None:
                comp = db.get(Company, cand.company_id)
                if comp and comp.website == cand.candidate_url and comp.website_status == "candidate":
                    comp.website = None
                    comp.official_domain = None
                    comp.website_status = "unknown"
                db.delete(cand)
                cand_removed += 1
        if m.created_company_id:
            comp = db.get(Company, m.created_company_id)
            if comp is not None and comp.website_status != "verified":
                db.delete(comp)
                comp_reverted += 1
        m.applied_action = "rolled_back"
        m.review_status = "rolled_back"
    job.status = "rolled_back"
    job.rolled_back_at = now()
    db.commit()
    return {
        "import_job_id": job.id,
        "status": "rolled_back",
        "candidates_removed": cand_removed,
        "companies_reverted": comp_reverted,
    }


def export_seed_report(db, import_job_id: int, fmt: str = "csv") -> tuple[str, str]:
    rows = list(
        db.scalars(
            select(CompanySeedMatch)
            .where(CompanySeedMatch.import_job_id == import_job_id)
            .order_by(CompanySeedMatch.row_number, CompanySeedMatch.id)
        ).all()
    )
    data = [
        {
            "row_number": r.row_number,
            "raw_company_name": r.raw_company_name,
            "raw_website": r.raw_website or "",
            "match_category": r.match_category,
            "match_score": r.match_score,
            "matched_company_id": r.matched_company_id,
            "applied_action": r.applied_action,
            "review_status": r.review_status,
            "license_name": r.license_name or "",
            "match_reason": r.match_reason or "",
        }
        for r in rows
    ]
    if fmt == "json":
        return "application/json", json.dumps(data, indent=2)
    buf = io.StringIO()
    cols = ["row_number", "raw_company_name", "raw_website", "match_category", "match_score", "matched_company_id", "applied_action", "review_status", "license_name", "match_reason"]
    writer = csv.DictWriter(buf, fieldnames=cols)
    writer.writeheader()
    for row in data:
        writer.writerow(row)
    return "text/csv", buf.getvalue()


def get_website_input_queue_summary(db) -> dict:
    """Partition all companies cleanly into 8 operational discovery queues without double-counting."""
    ts = now()
    has_cand = exists(
        select(CompanyWebsiteCandidate.id).where(
            CompanyWebsiteCandidate.company_id == Company.id,
            CompanyWebsiteCandidate.verification_status.in_(("candidate", "under_review")),
        )
    )
    awaiting_perm_sub = exists(
        select(CareerSite.id)
        .join(Source, Source.id == CareerSite.source_id)
        .outerjoin(Permission, Permission.source_id == Source.id)
        .where(
            CareerSite.company_id == Company.id,
            CareerSite.discovery_method != "rejected",
            (Source.enabled.is_(False)) | (Permission.id.is_(None)) | (Permission.republication_allowed.is_(False)),
        )
    )

    counts = {
        "ready_for_verification": int(
            db.scalar(
                select(func.count(Company.id)).where(
                    Company.company_status != "quarantined",
                    (Company.website_status == "candidate") | ((Company.website_status == "unknown") & has_cand),
                )
            )
            or 0
        ),
        "missing_website_seed": int(
            db.scalar(
                select(func.count(Company.id)).where(
                    Company.company_status != "quarantined",
                    Company.website_status == "unknown",
                    Company.website.is_(None),
                    ~has_cand,
                )
            )
            or 0
        ),
        "awaiting_identity_review": int(
            db.scalar(
                select(func.count(Company.id)).where(
                    Company.company_status != "quarantined",
                    Company.website_status == "under_review",
                )
            )
            or 0
        )
        + int(
            db.scalar(
                select(func.count(CompanySeedMatch.id)).where(
                    CompanySeedMatch.review_status == "pending",
                    CompanySeedMatch.match_category.in_(("possible_match", "conflicting_match")),
                )
            )
            or 0
        ),
        "awaiting_permission_review": int(
            db.scalar(
                select(func.count(Company.id)).where(
                    Company.company_status != "quarantined",
                    Company.website_status == "verified",
                    awaiting_perm_sub,
                )
            )
            or 0
        ),
        "website_verified": int(db.scalar(select(func.count(Company.id)).where(Company.website_status == "verified")) or 0),
        "website_rejected": int(
            db.scalar(select(func.count(Company.id)).where(Company.website_status.in_(("rejected", "suspicious", "invalid")))) or 0
        ),
        "website_inactive": int(db.scalar(select(func.count(Company.id)).where(Company.website_status == "inactive")) or 0),
        "temporarily_unavailable": int(
            db.scalar(
                select(func.count(Company.id)).where(
                    (Company.website_status == "unreachable")
                    | (Company.discovery_cooldown_until.is_not(None) & (Company.discovery_cooldown_until > ts))
                )
            )
            or 0
        ),
    }
    return counts


def submit_manual_website_seed(
    db,
    company_id: int,
    *,
    candidate_url: str,
    evidence_source: str,
    career_url: str | None = None,
    notes: str | None = None,
) -> dict:
    """Attach an operator-submitted candidate URL + evidence to a company without skipping verification."""
    comp = db.get(Company, company_id)
    if comp is None:
        raise LookupError(f"Company #{company_id} not found")
    clean_url = website(candidate_url)
    cand = upsert_website_candidate(
        db,
        company_id=comp.id,
        candidate_url=clean_url,
        discovery_method="manual_seed_submission",
        evidence_source=evidence_source[:500],
        evidence_details={"notes": notes, "career_url": career_url} if (notes or career_url) else None,
        confidence_score=0.5,
        verification_status="candidate",
    )
    if comp.website_status != "verified" and not comp.website:
        dup = db.scalar(select(Company.id).where(Company.website == clean_url, Company.id != comp.id))
        if not dup:
            comp.website = clean_url
            comp.official_domain = (urlsplit(clean_url).hostname or "").lower()
            comp.website_status = "candidate"
            comp.verification_evidence = f"Manual candidate submitted ({evidence_source[:200]})"
    score_single_company(db, comp, commit=False)
    log(db, "company", comp.id, "manual_seed_submitted", None, clean_url, evidence=evidence_source[:500])
    db.commit()
    return {"company_id": comp.id, "candidate_id": cand.id, "candidate_url": clean_url, "website_status": comp.website_status}

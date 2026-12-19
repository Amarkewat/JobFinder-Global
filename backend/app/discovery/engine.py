"""Incremental company discovery engine from authorized datasets, directories and job provenance."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlsplit

from sqlalchemy import select

from ..database import now
from ..models import Company, CompanyDiscoveryRun, Job, ScanExtractedJob
from ..net import SafeHttpClient
from ..safety import can_automate_source, website
from .importer import detect_format, iter_rows, normalize_company_row, suggest_mapping
from .india_geo import normalize_indian_state, normalize_industry


def _insert_company_batch(db, normalized_items: list[dict]) -> tuple[int, int]:
    """Insert non-duplicate company records and return (inserted, skipped)."""
    if not normalized_items:
        return 0, 0
    names = [item["name"] for item in normalized_items]
    websites = [item["website"] for item in normalized_items if item["website"]]
    domains = [item["official_domain"] for item in normalized_items if item["official_domain"]]

    existing_names = {n.lower() for n in db.scalars(select(Company.name).where(Company.name.in_(names)))}
    existing_websites = (
        set(db.scalars(select(Company.website).where(Company.website.in_(websites)))) if websites else set()
    )
    existing_domains = (
        set(db.scalars(select(Company.official_domain).where(Company.official_domain.in_(domains))))
        if domains
        else set()
    )

    seen_names: set[str] = set()
    seen_websites: set[str] = set()
    seen_domains: set[str] = set()
    to_add: list[Company] = []
    skipped = 0
    for item in normalized_items:
        low = item["name"].lower()
        web = item["website"]
        dom = item["official_domain"]
        if (
            low in existing_names
            or low in seen_names
            or (web and (web in existing_websites or web in seen_websites))
            or (dom and (dom in existing_domains or dom in seen_domains))
        ):
            skipped += 1
            continue
        seen_names.add(low)
        if web:
            seen_websites.add(web)
        if dom:
            seen_domains.add(dom)
        to_add.append(Company(**item))

    if to_add:
        db.add_all(to_add)
        db.commit()
    return len(to_add), skipped


def run_authorized_dataset_discovery(
    db,
    *,
    dataset_path: Path,
    adapter_name: str = "authorized_dataset",
    country: str = "IN",
    state_filter: str | None = None,
    industry_filter: str | None = None,
    cursor: str | None = None,
    limit: int = 1000,
    mapping: dict[str, str] | None = None,
) -> CompanyDiscoveryRun:
    """Incrementally ingest real companies from an authorized CSV/XLSX/JSON public/government dataset."""
    if not dataset_path.is_file():
        raise FileNotFoundError(f"Dataset file not found: {dataset_path}")
    fmt = detect_format(dataset_path.name)
    start_offset = int(cursor) if cursor and cursor.isdigit() else 0
    norm_state_filter = normalize_indian_state(state_filter) if state_filter else None
    norm_ind_filter = normalize_industry(industry_filter) if industry_filter else None

    run = CompanyDiscoveryRun(
        adapter_name=adapter_name,
        country=country.upper(),
        state_filter=norm_state_filter,
        industry_filter=norm_ind_filter,
        cursor=str(start_offset),
        status="running",
    )
    db.add(run)
    db.commit()

    batch: list[dict] = []
    discovered = 0
    inserted = 0
    skipped = 0
    last_row = start_offset
    active_mapping = mapping

    try:
        for idx, raw_row in enumerate(iter_rows(dataset_path, fmt), start=1):
            if idx <= start_offset:
                continue
            last_row = idx
            if active_mapping is None:
                active_mapping = suggest_mapping(list(raw_row.keys()))
            try:
                norm = normalize_company_row(raw_row, active_mapping, default_source=adapter_name)
            except ValueError:
                skipped += 1
                continue
            if norm["country"] != country.upper():
                skipped += 1
                continue
            if norm_state_filter and (norm.get("state") or "").lower() != norm_state_filter.lower():
                skipped += 1
                continue
            if norm_ind_filter and norm.get("industry") != norm_ind_filter:
                skipped += 1
                continue
            discovered += 1
            batch.append(norm)
            if len(batch) >= 250:
                ins, sk = _insert_company_batch(db, batch)
                inserted += ins
                skipped += sk
                batch = []
            if discovered >= limit:
                break

        if batch:
            ins, sk = _insert_company_batch(db, batch)
            inserted += ins
            skipped += sk

        run.cursor = str(last_row)
        run.discovered_count = discovered
        run.inserted_count = inserted
        run.skipped_count = skipped
        run.status = "completed"
        run.finished_at = now()
        run.notes = f"Processed up to row {last_row} from {dataset_path.name}"
        db.commit()
        return run
    except Exception as exc:
        run.cursor = str(last_row)
        run.discovered_count = discovered
        run.inserted_count = inserted
        run.skipped_count = skipped
        run.status = "failed"
        run.finished_at = now()
        run.notes = str(exc)
        db.commit()
        raise


def run_job_employer_discovery(db, *, country: str = "IN", limit: int = 500) -> CompanyDiscoveryRun:
    """Discover real companies from extracted job records and promote actively hiring status."""
    run = CompanyDiscoveryRun(
        adapter_name="extracted_jobs_employers",
        country=country.upper(),
        status="running",
    )
    db.add(run)
    db.commit()

    rows = db.scalars(
        select(ScanExtractedJob)
        .where(ScanExtractedJob.country == country.upper())
        .order_by(ScanExtractedJob.id.desc())
        .limit(limit)
    ).all()

    candidates: list[dict] = []
    for item in rows:
        if not item.company_name or len(item.company_name.strip()) < 2:
            continue
        candidates.append(
            {
                "name": item.company_name.strip()[:160],
                "sector": "private",
                "country": item.country,
                "state": item.location_state,
                "district": None,
                "city": item.location_city,
                "industry": "other",
                "is_mnc": False,
                "website": None,
                "official_domain": None,
                "website_status": "unknown",
                "company_status": "discovered",
                "description": "",
                "discovery_source": "extracted_jobs",
            }
        )

    inserted, skipped = _insert_company_batch(db, candidates)

    # Mark companies with live published jobs as actively_hiring
    active_company_ids = set(db.scalars(select(Job.company_id).where(Job.state == "published").distinct()))
    updated = 0
    if active_company_ids:
        for comp in db.scalars(select(Company).where(Company.id.in_(active_company_ids))):
            if comp.company_status != "actively_hiring":
                comp.company_status = "actively_hiring"
                updated += 1
        db.commit()

    run.discovered_count = len(candidates)
    run.inserted_count = inserted
    run.updated_count = updated
    run.skipped_count = skipped
    run.status = "completed"
    run.finished_at = now()
    run.notes = "Synchronized employers from extracted jobs and active published listings"
    db.commit()
    return run


async def run_permitted_directory_discovery(
    db,
    *,
    source_id: int,
    client: SafeHttpClient,
    country: str = "IN",
    cursor: str | None = None,
    limit: int = 200,
) -> CompanyDiscoveryRun:
    """Discover real companies from an explicitly permitted JSON directory source."""
    source = can_automate_source(db, source_id)
    run = CompanyDiscoveryRun(
        adapter_name=f"source:{source.name}",
        country=country.upper(),
        cursor=cursor,
        status="running",
    )
    db.add(run)
    db.commit()

    try:
        target_url = website(source.url)
        if cursor and cursor.startswith("https://"):
            next_url = website(cursor)
            if urlsplit(next_url).hostname != source.host:
                raise PermissionError("Cursor URL host does not match permitted source host")
            target_url = next_url

        robots = await client.check_robots(target_url, rpm=source.permission.rate_limit_rpm if source.permission else 10)
        if not robots.allowed:
            raise PermissionError("Directory discovery disallowed by robots.txt")

        resp = await client.fetch(target_url, rpm=source.permission.rate_limit_rpm if source.permission else 10)
        payload = json.loads(resp.text)
        items = payload if isinstance(payload, list) else payload.get("items") or payload.get("companies") or payload.get("data") or []
        next_cursor = payload.get("next_cursor") if isinstance(payload, dict) else None

        normalized: list[dict] = []
        skipped = 0
        for row in items[:limit]:
            if not isinstance(row, dict):
                skipped += 1
                continue
            mapping = suggest_mapping(list(row.keys()))
            try:
                norm = normalize_company_row(row, mapping, default_source=f"directory:{source.host}")
                if norm["country"] == country.upper():
                    normalized.append(norm)
                else:
                    skipped += 1
            except ValueError:
                skipped += 1

        inserted, dup_skipped = _insert_company_batch(db, normalized)
        run.discovered_count = len(normalized)
        run.inserted_count = inserted
        run.skipped_count = skipped + dup_skipped
        run.cursor = str(next_cursor) if next_cursor else None
        run.status = "completed"
        run.finished_at = now()
        run.notes = f"Fetched {len(items)} records from {target_url}"
        db.commit()
        return run
    except Exception as exc:
        run.status = "failed"
        run.finished_at = now()
        run.notes = str(exc)
        db.commit()
        raise

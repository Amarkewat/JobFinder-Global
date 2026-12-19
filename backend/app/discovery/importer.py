"""Constant-memory streaming bulk company import (CSV, XLSX, JSON) with cancel/resume & export."""
from __future__ import annotations

import csv
from datetime import datetime
import io
import json
from pathlib import Path
import re
from typing import Iterator
from urllib.parse import urlsplit
import uuid

import openpyxl
from sqlalchemy import select

from ..database import ROOT, now, open_session
from ..models import Company, CompanyImportJob
from ..safety import domain, website
from .india_geo import infer_indian_location, normalize_indian_state, normalize_industry

IMPORTS_DIR = ROOT / "data" / "imports"
MAX_UPLOAD_BYTES = 100 * 1024 * 1024  # 100 MB cap
MAX_STORED_ERRORS = 500
CHUNK_SIZE = 250

TARGET_FIELDS = (
    "name",
    "sector",
    "country",
    "state",
    "district",
    "city",
    "industry",
    "is_mnc",
    "website",
    "description",
    "discovery_source",
)

COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "name": ("name", "company", "company_name", "organization", "org_name", "employer", "title"),
    "sector": ("sector", "company_type", "org_type", "ownership"),
    "country": ("country", "country_code", "iso_country", "nation"),
    "state": ("state", "state_ut", "province", "region"),
    "district": ("district", "county"),
    "city": ("city", "town", "location", "headquarters", "hq"),
    "industry": ("industry", "category", "vertical", "domain_sector"),
    "is_mnc": ("is_mnc", "mnc", "multinational"),
    "website": ("website", "url", "official_website", "homepage", "domain", "web"),
    "description": ("description", "about", "summary", "overview", "notes"),
    "discovery_source": ("discovery_source", "source", "dataset", "origin"),
}

COUNTRY_NAME_TO_CODE = {
    "india": "IN",
    "in": "IN",
    "united states": "US",
    "usa": "US",
    "us": "US",
    "united kingdom": "GB",
    "uk": "GB",
    "gb": "GB",
    "canada": "CA",
    "ca": "CA",
    "germany": "DE",
    "de": "DE",
    "singapore": "SG",
    "sg": "SG",
    "united arab emirates": "AE",
    "uae": "AE",
    "ae": "AE",
    "australia": "AU",
    "au": "AU",
}


def detect_format(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".csv":
        return "csv"
    if ext in (".xlsx", ".xlsm"):
        return "xlsx"
    if ext in (".json", ".jsonl", ".ndjson"):
        return "json"
    raise ValueError("Unsupported file format. Upload .csv, .xlsx, .json, or .jsonl")


def safe_import_path(filename: str) -> Path:
    IMPORTS_DIR.mkdir(parents=True, exist_ok=True)
    clean_name = re.sub(r"[^a-zA-Z0-9._-]+", "_", Path(filename).name)[:100] or "upload.csv"
    return IMPORTS_DIR / f"{uuid.uuid4().hex}_{clean_name}"


def _iter_csv(path: Path) -> Iterator[dict]:
    with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            if row:
                yield {str(k).strip(): v for k, v in row.items() if k is not None}


def _iter_xlsx(path: Path) -> Iterator[dict]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = wb.active
        rows = sheet.iter_rows(values_only=True)
        headers_raw = next(rows, None)
        if not headers_raw:
            return
        headers = [str(h).strip() if h is not None else f"col_{i}" for i, h in enumerate(headers_raw)]
        for values in rows:
            if values is None or all(v is None or str(v).strip() == "" for v in values):
                continue
            yield {headers[i]: values[i] if i < len(values) else None for i in range(len(headers))}
    finally:
        wb.close()


def _iter_json(path: Path) -> Iterator[dict]:
    decoder = json.JSONDecoder()
    with path.open("r", encoding="utf-8-sig", errors="replace") as handle:
        buf = ""
        # Read first non-whitespace char to detect NDJSON vs JSON array/wrapper
        while True:
            chunk = handle.read(65536)
            buf += chunk
            stripped = buf.lstrip()
            if stripped or not chunk:
                buf = stripped
                break
        if not buf:
            return

        if buf.startswith("[") or (buf.startswith("{") and "\n" not in buf[:256] and '"items"' in buf[:256] or buf.startswith('{"')):
            # Check if file is NDJSON (each non-empty line parses as complete JSON dict)
            first_line = buf.splitlines()[0].strip()
            if first_line.startswith("{") and first_line.endswith("}"):
                try:
                    first_obj = json.loads(first_line)
                    if isinstance(first_obj, dict) and not any(isinstance(v, list) for v in first_obj.values()):
                        # Treat as NDJSON stream
                        yield first_obj
                        rest_lines = buf.splitlines()[1:]
                        for line in rest_lines:
                            s = line.strip()
                            if s:
                                obj = json.loads(s)
                                if isinstance(obj, dict):
                                    yield obj
                        for raw_line in handle:
                            s = raw_line.strip()
                            if s:
                                obj = json.loads(s)
                                if isinstance(obj, dict):
                                    yield obj
                        return
                except json.JSONDecodeError:
                    pass

        # Stream JSON array (possibly wrapped inside an outer object like {"companies": [...]})
        if buf.startswith("{"):
            bracket = buf.find("[")
            while bracket == -1:
                chunk = handle.read(65536)
                if not chunk:
                    # Single JSON object fallback
                    obj = json.loads(buf)
                    if isinstance(obj, dict):
                        yield obj
                    return
                buf += chunk
                bracket = buf.find("[")
            buf = buf[bracket:]

        if not buf.startswith("["):
            raise ValueError("JSON import must be a JSON array, NDJSON lines, or object containing an array")
        buf = buf[1:]

        while True:
            buf = buf.lstrip(" \t\r\n,")
            while not buf:
                chunk = handle.read(65536)
                if not chunk:
                    return
                buf = chunk.lstrip(" \t\r\n,")
            if buf.startswith("]"):
                return
            while True:
                try:
                    obj, idx = decoder.raw_decode(buf)
                    buf = buf[idx:]
                    if isinstance(obj, dict):
                        yield obj
                    break
                except json.JSONDecodeError:
                    chunk = handle.read(65536)
                    if not chunk:
                        raise ValueError("Malformed or truncated JSON array")
                    buf += chunk


def iter_rows(path: Path, file_format: str) -> Iterator[dict]:
    if file_format == "csv":
        yield from _iter_csv(path)
    elif file_format == "xlsx":
        yield from _iter_xlsx(path)
    elif file_format == "json":
        yield from _iter_json(path)
    else:
        raise ValueError(f"Unsupported format: {file_format}")


def suggest_mapping(columns: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    lower_cols = {re.sub(r"[^a-z0-9]+", "_", c.strip().lower()).strip("_"): c for c in columns}
    for target, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in lower_cols:
                mapping[target] = lower_cols[alias]
                break
    return mapping


def _clean_str(val: object, max_len: int = 255) -> str | None:
    if val is None:
        return None
    s = re.sub(r"\s+", " ", str(val)).strip()
    return s[:max_len] if s else None


def _normalize_country(raw: str | None) -> str:
    if not raw:
        return "IN"
    low = raw.strip().lower()
    if low in COUNTRY_NAME_TO_CODE:
        return COUNTRY_NAME_TO_CODE[low]
    if re.fullmatch(r"[a-zA-Z]{2}", raw.strip()):
        return raw.strip().upper()
    raise ValueError(f"Invalid country: {raw}")


def _normalize_candidate_website(raw: str | None) -> tuple[str | None, str | None, str]:
    """Normalize a candidate website URL without ever marking it verified."""
    if not raw:
        return None, None, "unknown"
    text = raw.strip()
    if not text:
        return None, None, "unknown"
    if "://" not in text:
        text = "https://" + text
    elif text.lower().startswith("http://"):
        text = "https://" + text[7:]
    try:
        clean_url = website(text)
        host = urlsplit(clean_url).hostname
        return clean_url, host, "candidate"
    except ValueError:
        try:
            host = domain(urlsplit(text).hostname or text)
            return f"https://{host}/", host, "candidate"
        except ValueError:
            return None, None, "invalid"


def normalize_company_row(raw: dict, mapping: dict[str, str], default_source: str = "bulk_import") -> dict:
    def get(target: str) -> object:
        col = mapping.get(target)
        if col and col in raw:
            return raw[col]
        if target in raw:
            return raw[target]
        return None

    name = _clean_str(get("name"), 160)
    if not name or len(name) < 2:
        raise ValueError("Missing or too-short company name")

    raw_sector = (_clean_str(get("sector"), 40) or "").lower()
    raw_industry = _clean_str(get("industry"), 80)
    if raw_sector in ("government", "govt", "public", "psu", "public sector"):
        sector = "government"
    elif raw_industry and any(k in raw_industry.lower() for k in ("government", "psu", "ministry")):
        sector = "government"
    else:
        sector = "private"

    country = _normalize_country(_clean_str(get("country"), 80))
    city = _clean_str(get("city"), 120)
    district = _clean_str(get("district"), 120)
    state_raw = _clean_str(get("state"), 120)

    if country == "IN":
        state = normalize_indian_state(state_raw)
        if city and not state:
            inferred_city, inferred_state = infer_indian_location(city)
            city = inferred_city or city
            state = inferred_state
    else:
        state = state_raw

    industry = normalize_industry(raw_industry, sector=sector)
    raw_mnc = _clean_str(get("is_mnc"), 20)
    is_mnc = industry == "mnc" or (raw_mnc or "").lower() in ("1", "true", "yes", "y", "mnc")

    raw_web = _clean_str(get("website"), 2048)
    clean_url, official_domain, website_status = _normalize_candidate_website(raw_web)
    if raw_web and website_status == "invalid":
        raise ValueError(f"Invalid website or domain: {raw_web}")

    description = _clean_str(get("description"), 5000) or ""
    discovery_source = _clean_str(get("discovery_source"), 120) or default_source

    return {
        "name": name,
        "sector": sector,
        "country": country,
        "state": state,
        "district": district,
        "city": city,
        "industry": industry,
        "is_mnc": is_mnc,
        "website": clean_url,
        "official_domain": official_domain,
        "website_status": website_status,
        "company_status": "discovered",
        "description": description,
        "discovery_source": discovery_source,
    }


def preview_import(path: Path, file_format: str, mapping: dict[str, str] | None = None, limit: int = 25) -> dict:
    columns: list[str] = []
    raw_samples: list[dict] = []
    total_estimated = 0
    for idx, row in enumerate(iter_rows(path, file_format)):
        if idx == 0:
            columns = list(row.keys())
        if idx < limit:
            raw_samples.append(row)
        total_estimated += 1
        # Bound preview counting for huge files to keep preview responsive
        if total_estimated >= 50000:
            break

    active_mapping = mapping if mapping else suggest_mapping(columns)
    preview_rows: list[dict] = []
    for idx, row in enumerate(raw_samples, start=1):
        try:
            normalized = normalize_company_row(row, active_mapping)
            preview_rows.append({"row_number": idx, "valid": True, "normalized": normalized, "error": None})
        except ValueError as exc:
            preview_rows.append({"row_number": idx, "valid": False, "raw": row, "error": str(exc)})

    return {
        "columns": columns,
        "suggested_mapping": active_mapping,
        "sample_count": len(raw_samples),
        "estimated_total_rows": total_estimated,
        "preview": preview_rows,
    }


def run_import_job_sync(import_job_id: int, *, batch_size: int = CHUNK_SIZE) -> CompanyImportJob:
    """Process a bulk company import job in constant-memory chunks with cancel/resume support."""
    with open_session() as db:
        job = db.get(CompanyImportJob, import_job_id)
        if job is None:
            raise ValueError(f"Import job {import_job_id} not found")
        if job.status in ("completed", "cancelled"):
            return job
        job.status = "running"
        job.updated_at = now()
        db.commit()

        path = Path(job.file_path)
        if not path.is_file():
            job.status = "failed"
            job.error_report_json = json.dumps([{"row": 0, "error": "Uploaded file is missing"}])
            job.updated_at = now()
            db.commit()
            return job

        mapping = json.loads(job.column_mapping_json) if job.column_mapping_json else {}
        errors: list[dict] = json.loads(job.error_report_json) if job.error_report_json else []
        start_offset = job.cursor_offset

        batch: list[dict] = []
        row_index = 0

        def flush_batch() -> None:
            nonlocal batch
            if not batch:
                return
            names = [item["name"] for item in batch]
            websites = [item["website"] for item in batch if item["website"]]
            domains = [item["official_domain"] for item in batch if item["official_domain"]]

            existing_names = {
                n.lower()
                for n in db.scalars(select(Company.name).where(Company.name.in_(names)))
            }
            existing_websites = (
                set(db.scalars(select(Company.website).where(Company.website.in_(websites))))
                if websites
                else set()
            )
            existing_domains = (
                set(db.scalars(select(Company.official_domain).where(Company.official_domain.in_(domains))))
                if domains
                else set()
            )

            seen_names: set[str] = set()
            seen_websites: set[str] = set()
            seen_domains: set[str] = set()

            to_insert: list[Company] = []
            for item in batch:
                low_name = item["name"].lower()
                web = item["website"]
                dom = item["official_domain"]
                if (
                    low_name in existing_names
                    or low_name in seen_names
                    or (web and (web in existing_websites or web in seen_websites))
                    or (dom and (dom in existing_domains or dom in seen_domains))
                ):
                    job.duplicate_rows += 1
                    continue
                seen_names.add(low_name)
                if web:
                    seen_websites.add(web)
                if dom:
                    seen_domains.add(dom)
                to_insert.append(Company(**item))

            if to_insert:
                db.add_all(to_insert)
                job.inserted_rows += len(to_insert)
            job.processed_rows = row_index
            job.cursor_offset = row_index
            job.updated_at = now()
            if errors:
                job.error_report_json = json.dumps(errors[:MAX_STORED_ERRORS])
            db.commit()
            batch = []

        try:
            for idx, raw_row in enumerate(iter_rows(path, job.file_format), start=1):
                if idx <= start_offset:
                    continue
                row_index = idx
                if idx == start_offset + 1 and not mapping:
                    mapping = suggest_mapping(list(raw_row.keys()))
                    job.column_mapping_json = json.dumps(mapping)

                try:
                    normalized = normalize_company_row(raw_row, mapping, default_source=f"import:{job.filename}")
                    batch.append(normalized)
                except ValueError as exc:
                    job.error_rows += 1
                    if len(errors) < MAX_STORED_ERRORS:
                        errors.append(
                            {
                                "row": idx,
                                "name": str(raw_row.get(mapping.get("name", "name"), ""))[:100],
                                "error": str(exc),
                            }
                        )

                if len(batch) >= batch_size or (idx - start_offset) % batch_size == 0:
                    flush_batch()
                    db.refresh(job)
                    if job.status in ("paused", "cancelled"):
                        return job

            flush_batch()
            if job.total_rows < row_index:
                job.total_rows = row_index
            job.processed_rows = row_index
            job.cursor_offset = row_index
            job.status = "completed"
            job.updated_at = now()
            if errors:
                job.error_report_json = json.dumps(errors[:MAX_STORED_ERRORS])
            db.commit()
            return job
        except Exception as exc:
            db.rollback()
            job = db.get(CompanyImportJob, import_job_id)
            if job is not None:
                job.status = "failed"
                errors.append({"row": row_index, "error": f"Import failed: {exc}"})
                job.error_report_json = json.dumps(errors[:MAX_STORED_ERRORS])
                job.updated_at = now()
                db.commit()
            raise


EXPORT_COLUMNS = (
    "id",
    "name",
    "sector",
    "country",
    "state",
    "district",
    "city",
    "industry",
    "is_mnc",
    "company_status",
    "website",
    "official_domain",
    "website_status",
    "verification_confidence",
    "last_verified_at",
    "discovery_source",
    "created_at",
)


def _company_to_export_row(company: Company) -> dict:
    return {
        "id": company.id,
        "name": company.name,
        "sector": company.sector,
        "country": company.country,
        "state": company.state or "",
        "district": company.district or "",
        "city": company.city or "",
        "industry": company.industry,
        "is_mnc": company.is_mnc,
        "company_status": company.company_status,
        "website": company.website or "",
        "official_domain": company.official_domain or "",
        "website_status": company.website_status,
        "verification_confidence": company.verification_confidence,
        "last_verified_at": company.last_verified_at.isoformat() if isinstance(company.last_verified_at, datetime) else "",
        "discovery_source": company.discovery_source or "",
        "created_at": company.created_at.isoformat() if isinstance(company.created_at, datetime) else "",
    }


def stream_company_export(query, fmt: str) -> Iterator[bytes]:
    """Stream company database export in CSV, JSON, or XLSX using SQLAlchemy yield_per."""
    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=EXPORT_COLUMNS)
        writer.writeheader()
        yield buf.getvalue().encode("utf-8")
        buf.seek(0)
        buf.truncate(0)
        with open_session() as db:
            for company in db.scalars(query).yield_per(500):
                writer.writerow(_company_to_export_row(company))
                yield buf.getvalue().encode("utf-8")
                buf.seek(0)
                buf.truncate(0)
        return

    if fmt == "json":
        yield b"[\n"
        first = True
        with open_session() as db:
            for company in db.scalars(query).yield_per(500):
                prefix = b"" if first else b",\n"
                first = False
                yield prefix + json.dumps(_company_to_export_row(company)).encode("utf-8")
        yield b"\n]\n"
        return

    if fmt == "xlsx":
        wb = openpyxl.Workbook(write_only=True)
        ws = wb.create_sheet("Companies")
        ws.append(list(EXPORT_COLUMNS))
        with open_session() as db:
            for company in db.scalars(query).yield_per(500):
                row_dict = _company_to_export_row(company)
                ws.append([row_dict[col] for col in EXPORT_COLUMNS])
        out = io.BytesIO()
        wb.save(out)
        wb.close()
        out.seek(0)
        while chunk := out.read(65536):
            yield chunk
        return

    raise ValueError("Unsupported export format. Use csv, json, or xlsx.")

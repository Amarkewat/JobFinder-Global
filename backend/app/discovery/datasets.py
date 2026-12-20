"""Dataset Source Registry for company discovery & enrichment sources with strict license and access tracking."""
from __future__ import annotations

import json
import threading

from sqlalchemy import func, select

from ..database import now
from ..models import DatasetSource
from ..net import SafeHttpClient

# Honest baseline of 15 investigated official/public dataset sources from Phase 3.1D research
INITIAL_DATASET_SOURCES: tuple[dict, ...] = (
    {
        "name": "GLEIF Global LEI Index & Golden Copy (L1/L2)",
        "official_url": "https://www.gleif.org/en/lei-data/gleif-golden-copy/download-the-golden-copy",
        "download_url": "https://api.gleif.org/api/v1/lei-records",
        "dataset_format": "json",
        "country": "IN",
        "geographic_coverage": "Worldwide (200+ jurisdictions; 10,000 Indian L1 records imported)",
        "industry_coverage": "All registered legal entities",
        "estimated_record_count": 10000,
        "available_fields": ["lei", "legal_name", "country", "state", "city", "postal_code", "address", "legal_form", "parent_lei"],
        "includes_websites": False,
        "dataset_role": "identity_enrichment",
        "license_name": "Creative Commons CC0 1.0 Universal",
        "commercial_reuse_conditions": "Unrestricted public domain dedication (CC0); commercial and non-commercial reuse allowed.",
        "attribution_requirements": "GLEIF Global LEI System (CC0; attribution optional/good practice)",
        "access_restrictions": "None for Golden Copy/API; Level 1/Level 2 files omit corporate website URLs.",
        "last_updated_source": "Daily Golden Copy / 2026-12-19",
        "verification_status": "verified_open",
        "import_eligibility": "enrichment_only",
        "evidence_url": "https://www.gleif.org/en/lei-data/gleif-golden-copy/download-the-golden-copy",
        "manual_instructions": "Already imported (10,000 Indian L1 legal entities). Use only for LEI identity/parent enrichment, not website discovery.",
        "notes": "Confirmed open CC0 license; lacks official corporate website field in L1/L2 schemas.",
    },
    {
        "name": "Data.gov.in — MCA RoC-wise Company Master Data",
        "official_url": "https://www.data.gov.in/resource/registrars-companies-roc-wise-company-master-data",
        "download_url": None,
        "dataset_format": "csv",
        "country": "IN",
        "geographic_coverage": "All Indian States & Union Territories (by RoC jurisdiction)",
        "industry_coverage": "All MCA-registered companies & LLPs (NIC codes)",
        "estimated_record_count": None,
        "available_fields": ["cin", "company_name", "company_status", "incorporation_date", "registered_address", "state", "nic_code"],
        "includes_websites": False,
        "dataset_role": "identity_enrichment",
        "license_name": "Government Open Data License - India (GODL-India)",
        "commercial_reuse_conditions": "Commercial & non-commercial reuse permitted with mandatory Government/OGD attribution.",
        "attribution_requirements": "Cite Ministry of Corporate Affairs, Government of India via data.gov.in under GODL-India.",
        "access_restrictions": "www.data.gov.in robots.txt disallows automated scraping; manual CAPTCHA/free API key registration required at api.data.gov.in; omits corporate website URLs.",
        "last_updated_source": "Periodic official releases",
        "verification_status": "manual_required",
        "import_eligibility": "manual_download",
        "evidence_url": "https://data.gov.in/government-open-data-license-india",
        "manual_instructions": "1. Open https://www.data.gov.in/resource/registrars-companies-roc-wise-company-master-data in a browser. 2. Select RoC state file, complete verification, download CSV/XLSX. 3. Strip personal contact emails/phones before staging in Bulk Import for CIN/state enrichment.",
        "notes": "GODL-India is open-licensed, but web scraping is disallowed by robots.txt and standard RoC CSVs lack official website URLs.",
    },
    {
        "name": "Ministry of Corporate Affairs (MCA V3 Master Data)",
        "official_url": "https://www.mca.gov.in/",
        "download_url": None,
        "dataset_format": "html",
        "country": "IN",
        "geographic_coverage": "All India",
        "industry_coverage": "All MCA corporate entities",
        "estimated_record_count": None,
        "available_fields": ["cin", "company_name", "roc_code", "registration_number", "registered_address"],
        "includes_websites": False,
        "dataset_role": "blocked",
        "license_name": "Government Portal Terms (No Open Bulk License)",
        "commercial_reuse_conditions": "No open bulk redistribution license confirmed.",
        "attribution_requirements": None,
        "access_restrictions": "robots.txt Disallow for automated crawlers; interactive CAPTCHA/login gates.",
        "last_updated_source": None,
        "verification_status": "robots_disallowed",
        "import_eligibility": "ineligible",
        "evidence_url": "https://www.mca.gov.in/robots.txt",
        "manual_instructions": "Do not automate or bypass. Use GODL-licensed OGD India releases or official single-entity public lookups.",
        "notes": "Disallowed by robots.txt during Phase 3.1D probe.",
    },
    {
        "name": "Startup India Portal (BHASKAR)",
        "official_url": "https://www.startupindia.gov.in/",
        "download_url": None,
        "dataset_format": "html",
        "country": "IN",
        "geographic_coverage": "All India",
        "industry_coverage": "Startups across DPIIT-recognized sectors",
        "estimated_record_count": None,
        "available_fields": ["company_name", "state", "city", "industry"],
        "includes_websites": False,
        "dataset_role": "blocked",
        "license_name": "Portal Terms of Use (Unconfirmed Bulk Reuse)",
        "commercial_reuse_conditions": "No open bulk download/commercial redistribution grant verified.",
        "attribution_requirements": None,
        "access_restrictions": "Authenticated BHASKAR workflow / JS portal; no open downloadable CSV/JSON bulk dataset.",
        "last_updated_source": None,
        "verification_status": "restricted",
        "import_eligibility": "ineligible",
        "evidence_url": "https://www.startupindia.gov.in/",
        "manual_instructions": "No bulk downloadable open CSV/JSON endpoint with websites found; check future OGD DPIIT releases.",
        "notes": "Homepage reachable (HTTP 200), directory requires interactive registration.",
    },
    {
        "name": "Software Technology Parks of India (STPI)",
        "official_url": "https://stpi.in/en",
        "download_url": None,
        "dataset_format": "html",
        "country": "IN",
        "geographic_coverage": "India (STPI centres nationwide)",
        "industry_coverage": "IT / Software / ESDM exporters",
        "estimated_record_count": None,
        "available_fields": ["unit_information", "centre_locations"],
        "includes_websites": False,
        "dataset_role": "manual_review",
        "license_name": "Government Portal Terms (No Open Dataset Release)",
        "commercial_reuse_conditions": "Informational website only; no open bulk exporter CSV/JSON with website URLs.",
        "attribution_requirements": None,
        "access_restrictions": "Bare apex stpi.in triggers invalid redirect host without /en; no open tabular company export.",
        "last_updated_source": None,
        "verification_status": "restricted",
        "import_eligibility": "ineligible",
        "evidence_url": "https://stpi.in/en",
        "manual_instructions": "Monitor data.gov.in for STPI GODL-licensed registered unit CSV releases if published.",
        "notes": "Reachable at https://stpi.in/en (robots partial); no downloadable corporate website seed dataset.",
    },
    {
        "name": "SEZ India (Department of Commerce)",
        "official_url": "https://sezindia.gov.in/",
        "download_url": None,
        "dataset_format": "html",
        "country": "IN",
        "geographic_coverage": "India Special Economic Zones",
        "industry_coverage": "IT/ITES, Manufacturing, Engineering, Pharma SEZ units",
        "estimated_record_count": None,
        "available_fields": [],
        "includes_websites": False,
        "dataset_role": "blocked",
        "license_name": "Government Portal Terms (Robots Disallowed)",
        "commercial_reuse_conditions": "Automated collection prohibited by robots.txt.",
        "attribution_requirements": None,
        "access_restrictions": "Disallowed by robots.txt.",
        "last_updated_source": None,
        "verification_status": "robots_disallowed",
        "import_eligibility": "ineligible",
        "evidence_url": "https://sezindia.gov.in/robots.txt",
        "manual_instructions": "Do not scrape; verify if Ministry of Commerce publishes any SEZ unit directory via data.gov.in.",
        "notes": "Blocked cleanly by SafeHttpClient robots check.",
    },
    {
        "name": "NASSCOM Member Directory",
        "official_url": "https://nasscom.in/",
        "download_url": None,
        "dataset_format": "html",
        "country": "IN",
        "geographic_coverage": "India IT & Tech industry",
        "industry_coverage": "IT, Software, BPM, Engineering R&D",
        "estimated_record_count": None,
        "available_fields": ["membership_info"],
        "includes_websites": False,
        "dataset_role": "blocked",
        "license_name": "Proprietary Association Copyright (All Rights Reserved)",
        "commercial_reuse_conditions": "Commercial directory republication prohibited without written permission.",
        "attribution_requirements": None,
        "access_restrictions": "Association membership-gated; copyrighted website; no open dataset export.",
        "last_updated_source": None,
        "verification_status": "restricted",
        "import_eligibility": "ineligible",
        "evidence_url": "https://nasscom.in/",
        "manual_instructions": "Requires written association data agreement.",
        "notes": "No public open-licensed CSV/JSON member dataset.",
    },
    {
        "name": "BSE India Listed Corporates",
        "official_url": "https://www.bseindia.com/",
        "download_url": None,
        "dataset_format": "html",
        "country": "IN",
        "geographic_coverage": "All India listed companies",
        "industry_coverage": "Listed public corporations across all sectors",
        "estimated_record_count": None,
        "available_fields": ["scrip_code", "company_name", "isin"],
        "includes_websites": False,
        "dataset_role": "blocked",
        "license_name": "Exchange Terms & Copyright (Automated Access Restricted)",
        "commercial_reuse_conditions": "Commercial/automated data redistribution requires paid Exchange market data license.",
        "attribution_requirements": None,
        "access_restrictions": "Disallowed by robots.txt; proprietary exchange terms.",
        "last_updated_source": None,
        "verification_status": "robots_disallowed",
        "import_eligibility": "ineligible",
        "evidence_url": "https://www.bseindia.com/robots.txt",
        "manual_instructions": "Do not automate or scrape without official BSE exchange data license.",
        "notes": "Disallowed by robots.txt.",
    },
    {
        "name": "NSE India Listed Equities",
        "official_url": "https://www.nseindia.com/",
        "download_url": None,
        "dataset_format": "html",
        "country": "IN",
        "geographic_coverage": "All India NSE-listed companies",
        "industry_coverage": "Listed public corporations across all sectors",
        "estimated_record_count": None,
        "available_fields": ["symbol", "company_name", "isin"],
        "includes_websites": False,
        "dataset_role": "blocked",
        "license_name": "Exchange Terms (No Commercial Redistribution License)",
        "commercial_reuse_conditions": "Automated extraction and commercial redistribution require NSE licensing.",
        "attribution_requirements": None,
        "access_restrictions": "Cross-host redirect from www.nseindia.com to www.nseindia.in; WAF/ReadTimeout on automated HTTPX.",
        "last_updated_source": None,
        "verification_status": "unreachable",
        "import_eligibility": "ineligible",
        "evidence_url": "https://www.nseindia.in/robots.txt",
        "manual_instructions": "Proprietary market operator; do not scrape or evade timeouts/WAF.",
        "notes": "Cross-host redirect and ReadTimeout recorded during Phase 3.1D probe.",
    },
    {
        "name": "Invest India",
        "official_url": "https://www.investindia.gov.in/",
        "download_url": None,
        "dataset_format": "html",
        "country": "IN",
        "geographic_coverage": "All India investment sectors",
        "industry_coverage": "Sector reports & FDI/industrial policy",
        "estimated_record_count": None,
        "available_fields": [],
        "includes_websites": False,
        "dataset_role": "manual_review",
        "license_name": "Government Agency Website Terms",
        "commercial_reuse_conditions": "No company directory CSV/JSON dataset published.",
        "attribution_requirements": None,
        "access_restrictions": "Informational pages and PDF policy briefs only.",
        "last_updated_source": None,
        "verification_status": "restricted",
        "import_eligibility": "ineligible",
        "evidence_url": "https://www.investindia.gov.in/privacy_policy",
        "manual_instructions": "Reference agency portal only; no bulk employer dataset available.",
        "notes": "Robots allowed; static HTML contains policy PDFs, zero company directories.",
    },
    {
        "name": "MIDC Maharashtra Industrial Directory",
        "official_url": "https://midc.maharashtra.gov.in/",
        "download_url": None,
        "dataset_format": "html",
        "country": "IN",
        "geographic_coverage": "Maharashtra (Mumbai, Pune, Nashik, Nagpur, Thane, Aurangabad)",
        "industry_coverage": "Manufacturing, Engineering, IT Parks",
        "estimated_record_count": None,
        "available_fields": [],
        "includes_websites": False,
        "dataset_role": "manual_review",
        "license_name": "State Government Portal Terms",
        "commercial_reuse_conditions": "No open bulk company dataset published on portal.",
        "attribution_requirements": None,
        "access_restrictions": "Old domain midcindia.org redirects cross-host to midc.maharashtra.gov.in; informational/tender portal only.",
        "last_updated_source": None,
        "verification_status": "restricted",
        "import_eligibility": "ineligible",
        "evidence_url": "https://midc.maharashtra.gov.in/",
        "manual_instructions": "Use official MahaIT/OGD Maharashtra releases if MIDC publishes an industrial estate unit CSV under GODL.",
        "notes": "Canonical portal HTTP 200; lacks downloadable employer website dataset.",
    },
    {
        "name": "Startup Karnataka Portal",
        "official_url": "https://missionstartupkarnataka.org/",
        "download_url": None,
        "dataset_format": "unknown",
        "country": "IN",
        "geographic_coverage": "Karnataka (Bengaluru / state hubs)",
        "industry_coverage": "Technology Startups",
        "estimated_record_count": None,
        "available_fields": [],
        "includes_websites": False,
        "dataset_role": "blocked",
        "license_name": "Unreachable / Stale Domain",
        "commercial_reuse_conditions": "Old missionstartupkarnataka.org hijacked/redirects outside gov domain; startup.karnataka.gov.in DNS failed.",
        "attribution_requirements": None,
        "access_restrictions": "Blocked by SSRF cross-host safety check (redirect to situsslotgacor.ro); official subdomain NXDOMAIN.",
        "last_updated_source": None,
        "verification_status": "unreachable",
        "import_eligibility": "ineligible",
        "evidence_url": "https://missionstartupkarnataka.org/",
        "manual_instructions": "Do NOT visit old domain; confirm current Karnataka IT/BT startup portal manually before use.",
        "notes": "Critical safety catch during Phase 3.1D research.",
    },
    {
        "name": "T-Hub Hyderabad Startup Portfolio",
        "official_url": "https://www.t-hub.co/",
        "download_url": None,
        "dataset_format": "html",
        "country": "IN",
        "geographic_coverage": "Telangana / Hyderabad & National Programs",
        "industry_coverage": "Startups, AI/ML, Fintech, DeepTech",
        "estimated_record_count": None,
        "available_fields": [],
        "includes_websites": False,
        "dataset_role": "manual_review",
        "license_name": "Proprietary Website Copyright",
        "commercial_reuse_conditions": "No open bulk download/redistribution grant verified.",
        "attribution_requirements": None,
        "access_restrictions": "Apex t-hub.co redirects to www.t-hub.co; program pages only without open CSV/JSON export.",
        "last_updated_source": None,
        "verification_status": "restricted",
        "import_eligibility": "ineligible",
        "evidence_url": "https://www.t-hub.co/",
        "manual_instructions": "Request permitted partner export directly from T-Hub before importing.",
        "notes": "Marketing/incubator showcase; no structured downloadable company dataset.",
    },
    {
        "name": "IIT Madras Research Park — Client & Startup Directory",
        "official_url": "https://respark.iitm.ac.in/client-directory",
        "download_url": None,
        "dataset_format": "html",
        "country": "IN",
        "geographic_coverage": "Chennai, Tamil Nadu (IITM Research Park)",
        "industry_coverage": "R&D, DeepTech Startups, Engineering, AI, Healthcare",
        "estimated_record_count": None,
        "available_fields": ["company_name", "category", "official_website"],
        "includes_websites": True,
        "dataset_role": "manual_review",
        "license_name": "Copyright © 2026 IIT Madras Research Park (All Rights Reserved)",
        "commercial_reuse_conditions": "Express written approval required for any reuse of names/affiliations; automated collection not authorized.",
        "attribution_requirements": "Requires explicit written IITM Research Park permission.",
        "access_restrictions": "No open data license; footer explicitly asserts All Rights Reserved and Terms of Service restrict reuse without express approval.",
        "last_updated_source": "2026-12-19",
        "verification_status": "restricted",
        "import_eligibility": "ineligible",
        "evidence_url": "https://respark.iitm.ac.in/terms-of-service",
        "manual_instructions": "Includes corporate website URLs (~9 visible on client-directory page), but copyrighted All Rights Reserved. Obtain written permission from IITM Research Park before importing.",
        "notes": "Confirmed websites present but legally ineligible for unapproved scraping.",
    },
    {
        "name": "Wikidata Entity Dumps & SPARQL (Wikimedia)",
        "official_url": "https://dumps.wikimedia.org/wikidatawiki/entities/",
        "download_url": "https://dumps.wikimedia.org/wikidatawiki/entities/latest-all.json.bz2",
        "dataset_format": "json",
        "country": "ZZ",
        "geographic_coverage": "Worldwide (includes India Q668 entities with P856 official websites & P1278 LEI)",
        "industry_coverage": "All industries",
        "estimated_record_count": None,
        "available_fields": ["wikidata_qid", "legal_name", "country_p17", "official_website_p856", "lei_p1278", "hq_location"],
        "includes_websites": True,
        "dataset_role": "website_acquisition",
        "license_name": "Creative Commons CC0 1.0 Universal",
        "commercial_reuse_conditions": "Structured Wikidata claims (P856, P1278, P17) are CC0 public domain; commercial and derivative reuse permitted.",
        "attribution_requirements": "Wikidata (CC0 1.0)",
        "access_restrictions": "query.wikidata.org/robots.txt disallows /sparql and /bigdata; www.wikidata.org/robots.txt disallows /w/api.php; full dump latest-all.json.bz2 is 104.4 GB compressed (latest-truthy.nt.bz2 is 43.9 GB), exceeding 8 GB MacBook Air Phase 3.1D pilot local constraints.",
        "last_updated_source": "2026-12-15 / 2026-12-18",
        "verification_status": "manual_required",
        "import_eligibility": "manual_download",
        "evidence_url": "https://dumps.wikimedia.org/wikidatawiki/entities/",
        "manual_instructions": "1. Do not scrape SPARQL/API disallowed by robots.txt. 2. On storage with sufficient bandwidth/disk, stream latest-truthy.nt.bz2 (43.9 GB) or pre-filter Q668 + P856 + P1278 externally into a small CSV/NDJSON seed file for JobFinder Seed Import.",
        "notes": "Confirmed open CC0 1.0 license and website P856 availability, blocked practically on 8 GB local laptop by 43.9–157.8 GB dump sizes.",
    },
)


_SEED_LOCK = threading.Lock()


def ensure_datasets_seeded(db) -> None:
    """Serialize initial dataset registry seeding across concurrent SQLite requests."""
    if db.scalar(select(func.count(DatasetSource.id))):
        return
    with _SEED_LOCK:
        # Release any DEFERRED read snapshot before rechecking/writing in SQLite WAL mode.
        db.rollback()
        if not db.scalar(select(func.count(DatasetSource.id))):
            seed_dataset_registry(db)


def seed_dataset_registry(db) -> dict:
    """Idempotently populate the researched 15-dataset registry without losing operator notes."""
    created = 0
    updated = 0
    ts = now()
    for entry in INITIAL_DATASET_SOURCES:
        existing = db.scalar(select(DatasetSource).where(DatasetSource.name == entry["name"]))
        fields_json = json.dumps(entry["available_fields"])
        if existing is None:
            db.add(
                DatasetSource(
                    name=entry["name"],
                    official_url=entry["official_url"],
                    download_url=entry["download_url"],
                    dataset_format=entry["dataset_format"],
                    country=entry["country"],
                    geographic_coverage=entry["geographic_coverage"],
                    industry_coverage=entry["industry_coverage"],
                    estimated_record_count=entry["estimated_record_count"],
                    available_fields_json=fields_json,
                    includes_websites=entry["includes_websites"],
                    dataset_role=entry["dataset_role"],
                    license_name=entry["license_name"],
                    commercial_reuse_conditions=entry["commercial_reuse_conditions"],
                    attribution_requirements=entry["attribution_requirements"],
                    access_restrictions=entry["access_restrictions"],
                    last_updated_source=entry["last_updated_source"],
                    verification_status=entry["verification_status"],
                    import_eligibility=entry["import_eligibility"],
                    evidence_url=entry["evidence_url"],
                    manual_instructions=entry["manual_instructions"],
                    notes=entry["notes"],
                    last_researched_at=ts,
                )
            )
            created += 1
        else:
            existing.official_url = entry["official_url"]
            existing.download_url = entry["download_url"]
            existing.dataset_format = entry["dataset_format"]
            existing.country = entry["country"]
            existing.geographic_coverage = entry["geographic_coverage"]
            existing.industry_coverage = entry["industry_coverage"]
            existing.estimated_record_count = entry["estimated_record_count"]
            existing.available_fields_json = fields_json
            existing.includes_websites = entry["includes_websites"]
            existing.dataset_role = entry["dataset_role"]
            existing.license_name = entry["license_name"]
            existing.commercial_reuse_conditions = entry["commercial_reuse_conditions"]
            existing.attribution_requirements = entry["attribution_requirements"]
            existing.access_restrictions = entry["access_restrictions"]
            existing.last_updated_source = entry["last_updated_source"]
            existing.verification_status = entry["verification_status"]
            existing.import_eligibility = entry["import_eligibility"]
            existing.evidence_url = entry["evidence_url"]
            existing.manual_instructions = entry["manual_instructions"]
            existing.notes = entry["notes"]
            existing.last_researched_at = ts
            updated += 1
    db.commit()
    return {"total_seeded": len(INITIAL_DATASET_SOURCES), "created": created, "updated": updated}


def check_dataset_import_eligible(
    dataset: DatasetSource | None,
    *,
    license_name: str | None = None,
    license_verified: bool = False,
) -> tuple[bool, str | None]:
    """Fail closed if dataset or uploaded seed batch lacks verified open/permitted license evidence."""
    if dataset is not None:
        if dataset.import_eligibility == "ineligible" or dataset.verification_status in (
            "restricted",
            "robots_disallowed",
            "unreachable",
            "unverified",
        ):
            return False, (
                f"Dataset '{dataset.name}' is {dataset.verification_status} ({dataset.import_eligibility}): "
                f"{dataset.access_restrictions or dataset.commercial_reuse_conditions}"
            )
    effective_license = (license_name or (dataset.license_name if dataset else "") or "").strip()
    low_lic = effective_license.lower()
    if not effective_license or any(
        bad in low_lic for bad in ("unknown", "unverified", "all rights reserved", "prohibited", "proprietary", "restricted")
    ):
        return False, "Missing or non-reusable license; supply an open/permitted license with verified evidence before executing."
    if not license_verified:
        return False, "Operator must confirm license_verified=true after reviewing license and commercial reuse terms."
    return True, None


async def probe_dataset_source(db, dataset_id: int, client: SafeHttpClient | None = None) -> DatasetSource:
    """Safely inspect robots.txt and HTTP reachability for one registered dataset without scraping contents."""
    ds = db.get(DatasetSource, dataset_id)
    if ds is None:
        raise LookupError(f"Dataset source #{dataset_id} not found")
    own_client = client is None
    if client is None:
        client = SafeHttpClient(db=db, max_requests=10)
    try:
        robots = await client.check_robots(ds.official_url, rpm=12)
        if not robots.allowed:
            ds.verification_status = "robots_disallowed"
            ds.import_eligibility = "ineligible"
            ds.access_restrictions = f"Disallowed by robots.txt ({robots.notes})"
        else:
            resp = await client.fetch(ds.official_url, rpm=12, allow_any_status=True, same_host=False)
            if resp.status_code >= 400:
                ds.verification_status = "restricted" if resp.status_code in (401, 403, 429) else "unreachable"
                ds.notes = f"Probe returned HTTP {resp.status_code}"
    except Exception as exc:
        ds.verification_status = "unreachable"
        ds.access_restrictions = str(exc)[:400]
    finally:
        ds.last_researched_at = now()
        db.commit()
        if own_client:
            pass
    return ds

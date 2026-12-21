"""Phase 3.1F regressions: local-vs-public visibility separation, API/Scan Now activation, filters, manual imports & external links."""
from __future__ import annotations

from datetime import timedelta
import io
import json
import sqlite3
from unittest.mock import patch

from alembic import command
from alembic.config import Config
import httpx
import openpyxl
import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from backend.app import database
from backend.app.ats.adapters import USAJOBSAdapter
from backend.app.ats.feeds import extract_public_api_jobs
from backend.app.database import now, open_session
from backend.app.main import app
from backend.app.models import AppSettings, Company, Job, JobSourceReference, Permission, ScanJob, Source
from backend.app.net import SafeHttpClient
from backend.app.review import review
from backend.app.safety import can_automate_source, can_collect_locally
from backend.app.scanner.service import run_scan_job
from backend.backup import create_backup

A = "/api/v1/admin"
P = "/api/v1"


@pytest.fixture
async def api(tmp_path, monkeypatch):
    path = tmp_path / "phase31f.sqlite3"
    engine = database.make_engine(path)
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "db_path", path)
    monkeypatch.setattr("backend.app.discovery.importer.IMPORTS_DIR", tmp_path / "imports")
    command.upgrade(Config("alembic.ini"), "head")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://localhost") as client:
        yield client
    engine.dispose()


def _seed_local_api_source(session, url: str = "https://remotive.com/api/remote-jobs", name: str = "Remotive API Local"):
    src = Source(
        name=name,
        kind="api",
        url=url,
        host=httpx.URL(url).host,
        enabled=False,
        status="validated",
        permitted_method="api",
    )
    session.add(src)
    session.flush()
    perm = Permission(
        source_id=src.id,
        collection_allowed=True,
        storage_allowed=True,
        local_display_allowed=True,
        reuse_allowed=True,
        republication_allowed=False,
        commercial_reuse_allowed=False,
        api_available=True,
        robots_status="partial",
        evidence_url=f"https://{src.host}/api-documentation",
        evidence_quality="terms_documented",
        attribution_requirements="Link back and cite source",
        terms_summary="Private localhost search and local attribution only; no commercial reuse or public export",
        notes="Documented API terms allowing local use without commercial redistribution",
        rate_limit_rpm=2,
    )
    session.add(perm)
    session.commit()
    return src.id, perm.id


async def test_local_vs_public_separation_and_permission_decoupling(api):
    with open_session() as session:
        sid, pid = _seed_local_api_source(session)

    # Enabling a private-local licensed API succeeds even though commercial_reuse_allowed=False
    tog = await api.post(f"{A}/sources/{sid}/toggle", json={"enabled": True})
    assert tog.status_code == 200 and tog.json()["enabled"] is True

    with open_session() as session:
        assert can_collect_locally(session, sid).id == sid
        with pytest.raises(PermissionError):
            can_automate_source(session, sid)  # Commercial automation remains blocked!

    posted = now().isoformat()
    sample_payload = {
        "0-legal-notice": "Remotive API attribution terms",
        "jobs": [
            {
                "id": 9001,
                "url": "https://remotive.com/remote-jobs/software-dev/senior-python-engineer-9001",
                "title": "Senior Python Engineer",
                "company_name": "Acme Cloud Labs",
                "category": "Software Development",
                "tags": ["Python", "FastAPI", "SQL"],
                "job_type": "full_time",
                "publication_date": posted,
                "candidate_required_location": "Worldwide, India",
                "description": "<p>Build scalable REST APIs in Python and SQL. B.Tech preferred. 4+ years experience.</p>",
            },
            {
                "id": 9002,
                "url": "https://remotive.com/remote-jobs/data/ml-intern-9002",
                "title": "Data Science Internship",
                "company_name": "DataCraft India",
                "category": "Data",
                "tags": ["Python", "Machine Learning"],
                "job_type": "internship",
                "publication_date": posted,
                "candidate_required_location": "Bengaluru, India",
                "description": "<p>Open to freshers and final year graduates in BCA or BSc.</p>",
            },
        ],
    }

    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(200, headers={"content-type": "application/json"}, json=sample_payload)

    with open_session() as session:
        sj = ScanJob(
            source_id=sid,
            mode="source",
            target_urls_json=json.dumps(["https://remotive.com/api/remote-jobs"]),
            status="queued",
            total_urls=1,
            operator_confirmed_permission=True,
        )
        session.add(sj)
        session.commit()
        sj_id = sj.id

    client = SafeHttpClient(transport=httpx.MockTransport(handler), enforce_rate_limit=False)
    done = await run_scan_job(sj_id, client_factory=lambda: client, auto_stage_drafts=True, auto_activate_local=True)
    assert done.status == "completed" and done.jobs_saved == 2 and done.jobs_rejected == 0

    # Localhost requests see the 2 private_local jobs across FTS & rich filters
    local_res = await api.get(f"{P}/jobs")
    assert local_res.status_code == 200 and local_res.json()["total"] == 2
    assert local_res.json()["items"][0]["is_local_only"] is True
    assert (await api.get(f"{P}/jobs?q=Python&recent_days=1")).json()["total"] == 2
    assert (await api.get(f"{P}/jobs?employment_type=Internship&fresher_only=true")).json()["total"] == 1
    assert (await api.get(f"{P}/jobs?experienced_only=true")).json()["total"] == 1
    assert (await api.get(f"{P}/jobs?job_category=data_ai")).json()["total"] == 1
    assert (await api.get(f"{P}/jobs?qualification=B.Tech")).json()["total"] == 1
    assert (await api.get(f"{P}/jobs?city=Bengaluru&country=IN")).json()["total"] == 1
    assert (await api.get(f"{P}/jobs?category=remote")).json()["total"] == 2

    # Cursor pagination works seamlessly across private_local coalesced timestamps
    c1 = (await api.get(f"{P}/jobs?cursor=start&size=1")).json()
    assert len(c1["items"]) == 1 and c1["next_cursor"]
    c2 = (await api.get(f"{P}/jobs?cursor={c1['next_cursor']}&size=1")).json()
    assert len(c2["items"]) == 1 and c2["next_cursor"] is None

    # Public scope, public-export endpoints & forwarded non-local requests MUST hide all private_local records!
    assert (await api.get(f"{P}/jobs?scope=public")).json()["total"] == 0
    assert (await api.get(f"{P}/public-export/jobs")).json()["total"] == 0
    assert (await api.get(f"{P}/public-export/jobs/1")).status_code == 404
    # Next.js loopback proxy headers preserve localhost visibility, while public forwarded headers MUST hide private_local!
    assert (await api.get(f"{P}/jobs?scope=auto", headers={"x-forwarded-host": "localhost:3000", "x-forwarded-for": "::1"})).json()["total"] == 2
    assert (await api.get(f"{P}/jobs?scope=auto", headers={"x-forwarded-host": "public.example.com"})).json()["total"] == 0
    assert (await api.get(f"{P}/jobs?scope=auto", headers={"x-forwarded-for": "8.8.8.8"})).json()["total"] == 0
    assert (await api.get(f"{P}/jobs?scope=auto", headers={"forwarded": "for=8.8.8.8;host=public.example.com"})).json()["total"] == 0
    exp_pub = await api.get(f"{A}/reports/export?kind=jobs&fmt=json&scope=public")
    assert exp_pub.status_code == 200 and json.loads(exp_pub.text) == []
    exp_all = await api.get(f"{A}/reports/export?kind=jobs&fmt=json&scope=all")
    assert len(json.loads(exp_all.text)) == 2

    # Commercial public publish still fails closed (409) without commercial & republication grants!
    assert (await api.post(f"{A}/jobs/1/publish", json={})).status_code == 409

    # Running Scan Now a second time deduplicates cleanly without creating extra rows
    with open_session() as session:
        sj2 = ScanJob(source_id=sid, mode="source", target_urls_json=json.dumps(["https://remotive.com/api/remote-jobs"]), status="queued", total_urls=1, operator_confirmed_permission=True)
        session.add(sj2)
        session.commit()
        sj2_id = sj2.id
    res2 = await run_scan_job(sj2_id, client_factory=lambda: client, auto_stage_drafts=True, auto_activate_local=True)
    assert res2.jobs_saved == 0 and res2.jobs_duplicates == 2

    # Revoking local_display_allowed immediately removes private_local vacancies from localhost search!
    with open_session() as session:
        p = session.get(Permission, pid)
        p.local_display_allowed = False
        session.commit()
    assert (await api.get(f"{P}/jobs")).json()["total"] == 0
    assert (await api.get(f"{P}/jobs/1")).status_code == 404


async def test_manual_entry_url_refs_csv_xlsx_json_and_expiry(api, monkeypatch):
    async def fail_net(*args, **kwargs):
        pytest.fail("Manual reference import must never scrape restricted URLs")

    monkeypatch.setattr(SafeHttpClient, "fetch", fail_net)

    # Setup an approved manual-only local reference source (collection_allowed=False!)
    with open_session() as session:
        src = Source(
            name="Manual Government Desk",
            kind="official",
            url="https://employmentnews.gov.in/",
            host="employmentnews.gov.in",
            enabled=False,
            status="validated",
            permitted_method="manual_only",
        )
        session.add(src)
        session.flush()
        perm = Permission(
            source_id=src.id,
            collection_allowed=False,  # Automated scraping stays disabled!
            storage_allowed=True,
            local_display_allowed=True,
            reuse_allowed=True,
            republication_allowed=False,
            commercial_reuse_allowed=False,
            robots_status="allowed",
            evidence_url="https://employmentnews.gov.in/terms",
            evidence_quality="official_employer",
            attribution_requirements="Employment News factual reference",
            notes="Manual entry permitted without automated scraping",
            rate_limit_rpm=5,
        )
        session.add(perm)
        session.commit()
        sid = src.id

    assert (await api.post(f"{A}/sources/{sid}/toggle", json={"enabled": True})).status_code == 200
    assert (await api.post(f"{A}/sources/{sid}/scan-now", json={})).status_code == 409  # Scraping stays blocked!

    # Expired manual job rejected (422)
    yesterday = (now().date() - timedelta(days=1)).isoformat()
    next_wk = (now().date() + timedelta(days=10)).isoformat()
    bad_exp = await api.post(
        f"{A}/job-imports/manual",
        json={
            "source_id": sid,
            "company_name": "National Informatics Centre",
            "title": "Scientist B",
            "location": "New Delhi",
            "country": "IN",
            "apply_url": "https://employmentnews.gov.in/vacancies/old-1",
            "deadline": yesterday,
            "source_evidence": "Weekly gazette manual entry",
            "description": "Expired test job entry",
            "activate_local": True,
        },
    )
    assert bad_exp.status_code == 422

    # Valid manual government entry succeeds and becomes searchable locally (never publicly exported)
    ok_man = await api.post(
        f"{A}/job-imports/manual",
        json={
            "source_id": sid,
            "company_name": "National Informatics Centre",
            "title": "Scientific Officer Software",
            "location": "New Delhi, Delhi",
            "country": "IN",
            "work_mode": "onsite",
            "employment_type": "Full-time",
            "qualification": "B.Tech",
            "deadline": next_wk,
            "apply_url": "https://employmentnews.gov.in/vacancies/nic-2026-01",
            "source_evidence": "Employment News official weekly bulletin factual entry",
            "description": "Government technical role requiring B.Tech in Computer Science.",
            "activate_local": True,
        },
    )
    assert ok_man.status_code == 201 and ok_man.json()["activated_local"] is True
    assert (await api.get(f"{P}/jobs?category=government&qualification=B.Tech")).json()["total"] == 1
    assert (await api.get(f"{P}/public-export/jobs")).json()["total"] == 0

    # Multi-URL manual reference import works completely offline without hitting fetch()
    url_imp = await api.post(
        f"{A}/job-imports/urls",
        json={
            "urls": [
                "https://employmentnews.gov.in/vacancies/nic-2026-01",  # duplicate!
                "https://employmentnews.gov.in/vacancies/project-associate-2026-02",
            ],
            "source_id": sid,
            "manual_reference_only": True,
            "default_company_name": "NIC India",
            "default_location": "Pune, Maharashtra",
            "source_evidence": "Operator verified vacancy circular URLs",
            "activate_local": True,
        },
    )
    assert url_imp.status_code == 201
    assert url_imp.json()["duplicate_rows"] == 1 and url_imp.json()["inserted_rows"] == 1

    # CSV, XLSX & JSON file upload/preview/execute tests (catching expired rows & duplicates)
    csv_bytes = (
        "title,company_name,apply_url,location,country,deadline,source_evidence,description\n"
        f"Junior Analyst,NIC India,https://employmentnews.gov.in/vacancies/csv-1,Mumbai,IN,{next_wk},Gazette p4,Analyst role in Mumbai.\n"
        f"Stale Role,NIC India,https://employmentnews.gov.in/vacancies/csv-old,Delhi,IN,{yesterday},Gazette p5,Already closed vacancy.\n"
    ).encode("utf-8")
    up_csv = await api.post(f"{A}/job-imports/upload?filename=jobs.csv", headers={"content-type": "text/csv"}, content=csv_bytes)
    assert up_csv.status_code == 201 and up_csv.json()["preview"]["preview"][1]["expired"] is True
    exec_csv = await api.post(
        f"{A}/job-imports/batches/{up_csv.json()['batch']['id']}/execute",
        json={"source_id": sid, "activate_local": True},
    )
    assert exec_csv.status_code == 200 and exec_csv.json()["inserted_rows"] == 1 and exec_csv.json()["expired_rows"] == 1

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["title", "company_name", "apply_url", "location", "country", "source_evidence", "description"])
    ws.append(["QA Engineer", "NIC India", "https://employmentnews.gov.in/vacancies/xlsx-1", "Hyderabad", "IN", "Gazette p6", "QA vacancy Hyderabad."])
    buf = io.BytesIO()
    wb.save(buf)
    up_xlsx = await api.post(
        f"{A}/job-imports/upload?filename=jobs.xlsx",
        headers={"content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},
        content=buf.getvalue(),
    )
    assert up_xlsx.status_code == 201
    ex_xlsx = await api.post(f"{A}/job-imports/batches/{up_xlsx.json()['batch']['id']}/execute", json={"source_id": sid, "activate_local": True})
    assert ex_xlsx.json()["inserted_rows"] == 1

    json_bytes = json.dumps([
        {
            "title": "DevOps Specialist",
            "company_name": "NIC India",
            "apply_url": "https://employmentnews.gov.in/vacancies/json-1",
            "location": "Chennai",
            "country": "IN",
            "source_evidence": "Gazette p7",
            "description": "DevOps specialist role.",
        }
    ]).encode("utf-8")
    up_json = await api.post(f"{A}/job-imports/upload?filename=jobs.json", headers={"content-type": "application/json"}, content=json_bytes)
    assert up_json.status_code == 201
    ex_json = await api.post(f"{A}/job-imports/batches/{up_json.json()['batch']['id']}/execute", json={"source_id": sid, "activate_local": True})
    assert ex_json.json()["inserted_rows"] == 1
    assert (await api.get(f"{P}/jobs")).json()["total"] == 5


async def test_all_11_external_search_platforms_and_api_parsers(api, monkeypatch):
    await api.post(f"{A}/sources/import-candidates", json={})
    ext = (await api.get(f"{P}/external-search-links?q=python&location=Pune&work_mode=remote&fresher_only=true")).json()["items"]
    names = {i["name"] for i in ext}
    for expected in (
        "LinkedIn Jobs",
        "Naukri",
        "Indeed",
        "foundit",
        "Glassdoor",
        "Wellfound",
        "Internshala",
        "Cutshort",
        "Hirist",
        "Instahyre",
        "Freshersworld",
    ):
        assert expected in names, f"Missing external search platform: {expected}"
    fw = next(i for i in ext if i["name"] == "Freshersworld")
    assert "freshersworld.com" in fw["url"] and "python" in fw["url"]

    # Verify Arbeitnow & Himalayas applicationLink / epoch timestamp parsers
    arb_json = json.dumps({
        "data": [
            {
                "slug": "backend-eng-2026",
                "company_name": "EuroTech GmbH",
                "title": "Backend Engineer",
                "description": "Python and SQL in Berlin",
                "remote": True,
                "url": "https://www.arbeitnow.com/jobs/companies/eurotech/backend-eng-2026",
                "tags": ["Python", "SQL"],
                "job_types": ["Full-time"],
                "location": "Berlin, Germany",
                "created_at": int(now().timestamp()),
            }
        ]
    })
    parsed_arb = extract_public_api_jobs(arb_json, "https://www.arbeitnow.com/api/job-board-api")
    assert len(parsed_arb) == 1 and parsed_arb[0].ats_provider == "arbeitnow" and parsed_arb[0].country == "DE" and parsed_arb[0].posted_at is not None

    him_json = json.dumps({
        "jobs": [
            {
                "guid": "https://himalayas.app/companies/acme/jobs/sre-1",
                "title": "Site Reliability Engineer",
                "companyName": "Acme",
                "applicationLink": "https://himalayas.app/companies/acme/jobs/sre-1?utm_source=api",
                "locationRestrictions": ["Worldwide"],
                "employmentType": "Full Time",
                "pubDate": int(now().timestamp()),
                "expiryDate": int((now() + timedelta(days=20)).timestamp()),
                "description": "SRE role",
            }
        ]
    })
    parsed_him = extract_public_api_jobs(him_json, "https://himalayas.app/jobs/api")
    assert len(parsed_him) == 1 and "utm_source=api" in parsed_him[0].apply_url and parsed_him[0].deadline is not None

    # Verify USAJOBS adapter fails closed when free API credentials are unset
    monkeypatch.delenv("USAJOBS_API_KEY", raising=False)
    monkeypatch.delenv("USAJOBS_USER_AGENT", raising=False)
    with pytest.raises(PermissionError, match="USAJOBS_API_KEY"):
        await USAJOBSAdapter().collect("https://data.usajobs.gov/api/search", SafeHttpClient())


def test_migration_c2e4_to_e7b2_roundtrip_and_backup_restore(tmp_path, monkeypatch):
    path = tmp_path / "mig_31f.sqlite3"
    engine = database.make_engine(path)
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "db_path", path)
    cfg = Config("alembic.ini")
    command.upgrade(cfg, "c2e4f8a1d309")

    with engine.begin() as conn:
        conn.execute(text("INSERT INTO companies (id, name, sector, country, description, industry, is_mnc, company_status, website_status, verification_confidence, created_at, updated_at) VALUES (1,'SeedCo','private','IN','','other',0,'discovered','unknown',0.0,CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)"))
        conn.execute(text("INSERT INTO sources (id, name, kind, url, host, enabled, priority, scan_frequency_minutes, status, created_at) VALUES (1,'SeedSrc','api','https://seed.example/api','seed.example',0,50,1440,'validated',CURRENT_TIMESTAMP)"))
        conn.execute(text("INSERT INTO jobs (id, company_id, source_id, title, location, country, work_mode, employment_type, is_fresher, description, apply_url, apply_host, state, created_at) VALUES (1,1,1,'Existing Role','Mumbai','IN','onsite','Full-time',0,'Existing desc','https://seed.example/jobs/1','seed.example','pending',CURRENT_TIMESTAMP)"))

    command.upgrade(cfg, "e7b2c9a4d510")
    command.upgrade(cfg, "head")
    command.check(cfg)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT visibility_scope FROM jobs WHERE id=1")).scalar() == "public_export"
        assert conn.execute(text("SELECT COUNT(*) FROM job_fts")).scalar() == 1

    bak = create_backup(path)
    with sqlite3.connect(bak.resolve().as_uri() + "?mode=ro", uri=True) as bcon:
        assert bcon.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert not bcon.execute("PRAGMA foreign_key_check").fetchall()

    command.downgrade(cfg, "c2e4f8a1d309")
    command.upgrade(cfg, "e7b2c9a4d510")
    command.upgrade(cfg, "head")
    command.check(cfg)
    engine.dispose()

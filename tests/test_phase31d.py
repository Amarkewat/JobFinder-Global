"""Phase 3.1D regression suite: dataset registry, license gates, seed import/matching/rollback, ATS adapters & onboarding."""
from __future__ import annotations

import json
import sqlite3

from alembic import command
from alembic.config import Config
import httpx
import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from backend.app import database
from backend.app.ats.adapters import (
    OracleRecruitingAdapter,
    RecruiteeAdapter,
    TeamtailorAdapter,
    WorkableAdapter,
)
from backend.app.ats.registry import match_ats_adapter, supported_platform_catalog
from backend.app.database import now
from backend.app.discovery.batch import create_discovery_batch
from backend.app.discovery.datasets import INITIAL_DATASET_SOURCES, seed_dataset_registry
from backend.app.discovery.onboarding import build_permission_request_draft, evaluate_source_onboarding
from backend.app.discovery.seed_importer import rollback_seed_import_batch
from backend.app.models import (
    CareerSite,
    Company,
    CompanyImportJob,
    CompanySeedMatch,
    CompanyWebsiteCandidate,
    DatasetSource,
    EmployerPermissionRequest,
    Permission,
    Source,
)
from backend.app.net import SafeHttpClient
from backend.backup import create_backup

A = "/api/v1/admin"
P = "/api/v1"


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr("backend.app.discovery.importer.IMPORTS_DIR", tmp_path / "imports")
    path = tmp_path / "phase31d.sqlite3"
    engine = database.make_engine(path)
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "db_path", path)
    command.upgrade(Config("alembic.ini"), "head")
    yield engine
    engine.dispose()


@pytest.fixture
async def api(db):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=__import__("backend.app.main", fromlist=["app"]).app), base_url="http://localhost") as client:
        yield client


async def test_dataset_registry_and_license_gating(db, api):
    ov = await api.get(f"{A}/acquisition/overview")
    assert ov.status_code == 200
    assert ov.json()["datasets_total"] == len(INITIAL_DATASET_SOURCES) == 15

    # Ensure restricted / All Rights Reserved dataset cannot execute live seed imports
    ds_list = (await api.get(f"{A}/acquisition/datasets")).json()["items"]
    iitm = next(d for d in ds_list if "IIT Madras" in d["name"])
    assert iitm["import_eligibility"] == "ineligible"

    csv_body = b"company_name,official_website,country,state,city\nSeed Corp,https://seedcorp.example/,IN,Karnataka,Bengaluru\n"
    up = await api.post(
        f"{A}/acquisition/seeds/upload?filename=seeds.csv",
        content=csv_body,
        headers={"content-type": "application/octet-stream"},
    )
    assert up.status_code == 201
    jid = up.json()["job"]["id"]

    # Blocked if linked to ineligible dataset
    bad1 = await api.post(
        f"{A}/acquisition/seeds/jobs/{jid}/execute",
        json={"dataset_source_id": iitm["id"], "license_name": "Creative Commons CC0 1.0", "license_verified": True},
    )
    assert bad1.status_code == 409

    # Blocked if license not confirmed by operator
    bad2 = await api.post(
        f"{A}/acquisition/seeds/jobs/{jid}/execute",
        json={"license_name": "Creative Commons CC0 1.0", "license_verified": False},
    )
    assert bad2.status_code == 409

    # Blocked if proprietary / All Rights Reserved
    bad3 = await api.post(
        f"{A}/acquisition/seeds/jobs/{jid}/execute",
        json={"license_name": "Copyright All Rights Reserved", "license_verified": True},
    )
    assert bad3.status_code == 409


async def test_seed_import_matching_preservation_review_and_rollback(db, api):
    with Session(db) as session:
        # 1. Verified company that MUST NEVER be overwritten with lower-quality seed data
        c_verified = Company(
            name="TORUS DIGITAL PRIVATE LIMITED",
            legal_name="TORUS DIGITAL PRIVATE LIMITED",
            display_name="Torus Digital",
            country="IN",
            state="Maharashtra",
            city="Mumbai",
            sector="private",
            registration_id="U67190MH2020PTC340000",
            website="https://www.torusdigital.com/",
            official_domain="www.torusdigital.com",
            website_status="verified",
            company_status="verified",
        )
        # 2. Existing unknown company matching by LEI / Name
        c_unknown = Company(
            name="KINETIC ROBOTICS INDIA PRIVATE LIMITED",
            legal_name="KINETIC ROBOTICS INDIA PRIVATE LIMITED",
            display_name="Kinetic Robotics India",
            country="IN",
            state="Telangana",
            city="Hyderabad",
            sector="private",
            registration_id="648800KINETIC1234567",
            website=None,
            website_status="unknown",
        )
        # 3. Ambiguous differently-located company (same name in Delhi vs Pune seed -> possible_match)
        c_ambig = Company(
            name="MERIDIAN ANALYTICS PRIVATE LIMITED",
            country="IN",
            state="Delhi",
            city="New Delhi",
            sector="private",
            website=None,
            website_status="unknown",
        )
        session.add_all([c_verified, c_unknown, c_ambig])
        session.commit()
        cid_ver, cid_unk, cid_amb = c_verified.id, c_unknown.id, c_ambig.id

    csv_rows = "\n".join([
        "org_name,web_url,country_iso,state_ut,hq_city,lei_code,cin_number,data_license",
        # Conflicting domain vs already verified Torus
        "TORUS DIGITAL PRIVATE LIMITED,https://wrong-torus.example/,IN,Maharashtra,Mumbai,,U67190MH2020PTC340000,CC0 1.0",
        # Exact match on LEI + unknown website -> becomes candidate!
        "KINETIC ROBOTICS INDIA PRIVATE LIMITED,https://kineticrobotics.example/,IN,Telangana,Hyderabad,648800KINETIC1234567,,CC0 1.0",
        # Possible match (same name, Pune instead of New Delhi, no ID) -> queued for manual review!
        "MERIDIAN ANALYTICS PRIVATE LIMITED,https://meridiananalytics.example/,IN,Maharashtra,Pune,,,CC0 1.0",
        # Brand new company with SSRF IP literal -> rejected!
        "LOCALHOST EVIL PRIVATE LIMITED,https://127.0.0.1/secret,IN,Karnataka,Bengaluru,,,CC0 1.0",
        # Genuine brand new company -> inserted as discovered + website_status=candidate
        "BHARAT QUANTUM LABS PRIVATE LIMITED,https://bharatquantum.example/,IN,Karnataka,Bengaluru,,,CC0 1.0",
    ]).encode("utf-8")

    up = await api.post(
        f"{A}/acquisition/seeds/upload?filename=hub_seeds.csv",
        content=csv_rows,
        headers={"content-type": "application/octet-stream"},
    )
    assert up.status_code == 201
    jid = up.json()["job"]["id"]
    prev = up.json()["preview"]
    assert prev["sample_count"] == 5 and prev["match_summary"]["rejected"] == 1

    # Custom 18-field mapping check
    mp = await api.put(
        f"{A}/acquisition/seeds/jobs/{jid}/mapping",
        json={
            "mapping": {
                "company_name": "org_name",
                "official_website": "web_url",
                "country": "country_iso",
                "state": "state_ut",
                "city": "hq_city",
                "lei": "lei_code",
                "cin": "cin_number",
                "license_name": "data_license",
            }
        },
    )
    assert mp.status_code == 200

    # Dry run first -> must NOT touch DB
    dry = await api.post(
        f"{A}/acquisition/seeds/jobs/{jid}/execute",
        json={"license_name": "Creative Commons CC0 1.0 Universal", "license_verified": True, "dry_run": True, "max_rows": 500},
    )
    assert dry.status_code == 200
    assert dry.json()["dry_run"] is True
    with Session(db) as session:
        assert session.get(Company, cid_unk).website is None
        assert session.query(Company).count() == 3

    # Re-upload clean job for live execute & rollback check
    up2 = await api.post(
        f"{A}/acquisition/seeds/upload?filename=hub_seeds_live.csv",
        content=csv_rows,
        headers={"content-type": "application/octet-stream"},
    )
    jid2 = up2.json()["job"]["id"]
    await api.put(
        f"{A}/acquisition/seeds/jobs/{jid2}/mapping",
        json={
            "mapping": {
                "company_name": "org_name",
                "official_website": "web_url",
                "country": "country_iso",
                "state": "state_ut",
                "city": "hq_city",
                "lei": "lei_code",
                "cin": "cin_number",
                "license_name": "data_license",
            }
        },
    )
    live = await api.post(
        f"{A}/acquisition/seeds/jobs/{jid2}/execute",
        json={"license_name": "Creative Commons CC0 1.0 Universal", "license_verified": True, "dry_run": False, "max_rows": 500},
    )
    assert live.status_code == 200
    body = live.json()
    assert body["matched_rows"] == 1
    assert body["possible_rows"] == 1
    assert body["conflicting_rows"] == 1
    assert body["inserted_rows"] == 1
    assert body["error_rows"] == 1

    with Session(db) as session:
        ver_after = session.get(Company, cid_ver)
        assert ver_after.website == "https://www.torusdigital.com/" and ver_after.website_status == "verified"

        unk_after = session.get(Company, cid_unk)
        assert unk_after.website == "https://kineticrobotics.example/" and unk_after.website_status == "candidate"

        amb_after = session.get(Company, cid_amb)
        assert amb_after.website is None  # Ambiguous possible_match must NEVER auto-merge!

        new_co = session.scalar(select(Company).where(Company.name == "BHARAT QUANTUM LABS PRIVATE LIMITED"))
        assert new_co is not None and new_co.website_status == "candidate"
        # Public endpoint must NOT expose unverified seed URLs!
        new_id = new_co.id

    pub_new = await api.get(f"{P}/companies/{new_id}")
    assert pub_new.status_code == 200 and pub_new.json()["website"] is None

    # CSV/JSON report exports & manual resolve possible match
    rep_csv = await api.get(f"{A}/acquisition/seeds/jobs/{jid2}/export?fmt=csv")
    assert rep_csv.status_code == 200 and "MERIDIAN ANALYTICS" in rep_csv.text

    pm = (await api.get(f"{A}/acquisition/seed-matches?import_job_id={jid2}&match_category=possible_match")).json()["items"][0]
    dec = await api.post(f"{A}/acquisition/seed-matches/{pm['id']}/decision", json={"action": "approve", "note": "Verified Pune branch"})
    assert dec.status_code == 200 and dec.json()["review_status"] == "approved"

    # Rollback reverts newly inserted company & attached candidates safely without touching pre-existing verified Torus!
    rb = await api.post(f"{A}/acquisition/seeds/jobs/{jid2}/rollback", json={})
    assert rb.status_code == 200 and rb.json()["companies_reverted"] == 1 and rb.json()["candidates_removed"] >= 2
    with Session(db) as session:
        assert session.get(Company, cid_ver).website == "https://www.torusdigital.com/"
        assert session.get(Company, new_id) is None


async def test_input_queues_manual_seed_and_candidate_only_batches(db, api):
    with Session(db) as session:
        c_missing = Company(name="NO WEBSITE CORP PRIVATE LIMITED", country="IN", sector="private", priority_score=90.0, priority_tier="P0", website_status="unknown")
        c_ready = Company(name="HAS SEED CORP PRIVATE LIMITED", country="IN", sector="private", priority_score=70.0, priority_tier="P2", website="https://hasseed.example/", website_status="candidate")
        session.add_all([c_missing, c_ready])
        session.commit()
        miss_id, ready_id = c_missing.id, c_ready.id

    q_miss = await api.get(f"{A}/acquisition/queue?bucket=missing_website_seed")
    assert q_miss.status_code == 200 and q_miss.json()["counts"]["missing_website_seed"] == 1
    assert q_miss.json()["items"][0]["id"] == miss_id

    # Batch with require_candidate=True must NEVER queue missing_website_seed company!
    with Session(db) as session:
        batch = create_discovery_batch(session, name="Candidate Only", batch_size=25, max_requests=20, require_candidate=True)
        items = session.scalars(select(Company.id).where(Company.id == ready_id)).all()
        assert len(items) == 1
        b_item_cids = [r[0] for r in session.execute(text(f"SELECT company_id FROM discovery_batch_items WHERE batch_id={batch.id}")).fetchall()]
        assert b_item_cids == [ready_id]

    # Attach manual seed cleanly
    bad_ssrf = await api.post(f"{A}/acquisition/companies/{miss_id}/manual-seed", json={"candidate_url": "https://10.0.0.1/", "evidence_source": "Internal"})
    assert bad_ssrf.status_code == 422

    ok_seed = await api.post(
        f"{A}/acquisition/companies/{miss_id}/manual-seed",
        json={"candidate_url": "https://nowebsitecorp.example/", "evidence_source": "Corporate investor brochure"},
    )
    assert ok_seed.status_code == 200 and ok_seed.json()["website_status"] == "candidate"


async def test_expanded_ats_adapters_and_fixtures(db, api):
    def ats_handler(req: httpx.Request) -> httpx.Response:
        u = str(req.url)
        if u.endswith("/robots.txt"):
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        if "acmesoft.recruitee.com/api/offers/" in u:
            return httpx.Response(200, json={"offers": [{"id": 77, "title": "Python Data Engineer", "company_name": "AcmeSoft India", "careers_apply_url": "https://acmesoft.recruitee.com/o/python-data-engineer", "location": "Bengaluru, India", "city": "Bengaluru", "country_code": "IN", "remote": "false", "employment_type": "Full-time", "description": "<p>Build pipelines for BE / BTech graduates</p>", "published_at": "2026-12-10T09:00:00Z"}]})
        if "apply.workable.com/api/v1/widget/accounts/indiaminds" in u:
            return httpx.Response(200, json={"name": "IndiaMinds Corp", "jobs": [{"shortcode": "WK-10", "title": "Frontend Engineer", "apply_url": "https://apply.workable.com/indiaminds/j/WK-10/apply/", "city": "Pune", "state": "Maharashtra", "country_code": "IN", "telecommuting": False, "employment_type": "Full-time", "published_on": "2026-12-12T10:00:00Z", "description": "Next.js & TypeScript engineering"}]})
        if "globex.fa.us2.oraclecloud.com/hcmUI/" in u:
            return httpx.Response(200, text="""<script type="application/ld+json">
              {"@type":"JobPosting", "title":"Cloud Security Specialist", "datePosted":"2026-12-11",
               "hiringOrganization":{"name":"Globex"}, "jobLocation":{"address":{"addressLocality":"Hyderabad","addressCountry":"IN"}},
               "url":"https://globex.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX/job/OR-42"}
            </script>""")
        if "novacorp.teamtailor.com/jobs.rss" in u:
            return httpx.Response(200, headers={"content-type": "application/rss+xml"}, text="""<?xml version="1.0"?><rss version="2.0"><channel><title>NovaCorp Jobs</title><item><title>Backend Developer</title><link>https://novacorp.teamtailor.com/jobs/901-backend-developer</link><guid>901</guid><pubDate>Thu, 10 Dec 2026 10:00:00 GMT</pubDate><description>Mumbai India BTech preferred</description></item></channel></rss>""")
        return httpx.Response(404)

    client = SafeHttpClient(transport=httpx.MockTransport(ats_handler), enforce_rate_limit=False)
    for url, expected_cls, expected_title, expected_city in (
        ("https://acmesoft.recruitee.com/", RecruiteeAdapter, "Python Data Engineer", "Bengaluru"),
        ("https://apply.workable.com/indiaminds/", WorkableAdapter, "Frontend Engineer", "Pune"),
        ("https://globex.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX", OracleRecruitingAdapter, "Cloud Security Specialist", "Hyderabad"),
        ("https://novacorp.teamtailor.com/jobs", TeamtailorAdapter, "Backend Developer", "Mumbai"),
    ):
        adapter = match_ats_adapter(url)
        assert isinstance(adapter, expected_cls)
        jobs = await adapter.collect(url, client)
        assert len(jobs) == 1
        assert jobs[0].title == expected_title
        assert jobs[0].location_city == expected_city
        assert jobs[0].ats_provider == adapter.name

    with Session(db) as session:
        cat = supported_platform_catalog(session)
        assert len(cat) == 21
        by_key = {p["key"]: p for p in cat}
        assert by_key["recruitee"]["adapter_implemented"] is True and by_key["recruitee"]["fixture_tests_passed"] is True
        assert by_key["bamboohr"]["adapter_implemented"] is False and by_key["bamboohr"]["platform_detected"] is True
        assert by_key["recruitee"]["collection_authorized"] == 0 and by_key["recruitee"]["publication_authorized"] == 0


async def test_source_onboarding_checklist_and_permission_templates(db, api):
    with Session(db) as session:
        comp = Company(name="ACME INDIA PRIVATE LIMITED", display_name="Acme India", country="IN", sector="private", website="https://acme.example/", official_domain="acme.example", website_status="verified", company_status="verified")
        session.add(comp)
        session.flush()
        src = Source(name="Acme Careers", kind="official", url="https://acme.example/", host="acme.example", enabled=False, status="validated", permitted_method="html_permitted")
        session.add(src)
        session.flush()
        cs = CareerSite(company_id=comp.id, source_id=src.id, url="https://acme.example/careers", host="acme.example", enabled=False, page_type="career_page", verification_status="verified", employer_relationship="same_domain")
        # Robots-only grant must FAIL onboarding checklist!
        perm = Permission(source_id=src.id, collection_allowed=True, storage_allowed=True, reuse_allowed=True, republication_allowed=True, commercial_reuse_allowed=False, evidence_url="https://acme.example/robots.txt", notes="robots only", rate_limit_rpm=10, evidence_quality="robots_only")
        session.add_all([cs, perm])
        session.commit()
        cid, sid, pid = comp.id, src.id, perm.id

        chk_fail = evaluate_source_onboarding(session, sid)
        assert chk_fail["eligible_for_collection"] is False
        assert chk_fail["eligible_for_publication"] is False
        assert "Valid non-robots evidence URL" in chk_fail["missing_requirements"]
        assert "Commercial reuse permission" in chk_fail["missing_requirements"]

    # Close session before async HTTP write calls to avoid SQLite WAL snapshot contention
    draft = await api.post(
        f"{A}/acquisition/permission-requests",
        json={"company_id": cid, "source_id": sid, "template_key": "direct_employer_careers", "recipient_label": "Acme Legal", "proposed_rpm": 8},
    )
    assert draft.status_code == 201 and draft.json()["status"] == "draft"
    assert "commercial discovery" in draft.json()["body_text"].lower()
    assert "8 requests/minute" in draft.json()["body_text"]

    upd = await api.post(
        f"{A}/acquisition/permission-requests/{draft.json()['id']}/status",
        json={"status": "granted", "response_notes": "Signed written authorization", "evidence_url": "https://acme.example/open-careers-license"},
    )
    assert upd.status_code == 200 and upd.json()["status"] == "granted"

    with Session(db) as session:
        # Now update source/permission with full explicit evidence -> passes all 14 checks!
        src_row = session.get(Source, sid)
        perm_row = session.get(Permission, pid)
        comp_row = session.get(Company, cid)
        comp_row.verification_evidence = "Verified corporate website"
        comp_row.last_verified_at = now()
        site = session.scalar(select(CareerSite).where(CareerSite.source_id == sid))
        site.url = src_row.url
        site.enabled = True
        site.last_verified_at = now()
        src_row.enabled = True
        src_row.status = "approved"
        perm_row.commercial_reuse_allowed = True
        perm_row.evidence_url = "https://acme.example/open-careers-license"
        perm_row.attribution_requirements = "Direct attribution and link to Acme India"
        perm_row.evidence_quality = "official_employer"
        session.commit()

        chk_ok = evaluate_source_onboarding(session, sid)
        assert chk_ok["passed_count"] == 14 and chk_ok["eligible_for_collection"] is True and chk_ok["eligible_for_publication"] is True


def test_migration_a4c8_to_c2e4_and_backup_restore(tmp_path, monkeypatch):
    path = tmp_path / "mig_31d.sqlite3"
    engine = database.make_engine(path)
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "db_path", path)
    cfg = Config("alembic.ini")
    command.upgrade(cfg, "a4c8d1e2b709")

    with engine.begin() as conn:
        conn.execute(text("INSERT INTO company_import_jobs (filename, file_format, file_path, file_size_bytes, status, total_rows, processed_rows, inserted_rows, updated_rows, duplicate_rows, error_rows, cursor_offset, created_at) VALUES ('old.csv','csv','data/imports/old.csv',120,'completed',1,1,1,0,0,0,1,CURRENT_TIMESTAMP)"))

    command.upgrade(cfg, "c2e4f8a1d309")
    with engine.connect() as conn:
        assert conn.execute(text("SELECT import_kind FROM company_import_jobs WHERE filename='old.csv'")).scalar() == "company_bulk"

    bak = create_backup(path)
    with sqlite3.connect(bak.resolve().as_uri() + "?mode=ro", uri=True) as bcon:
        assert bcon.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert not bcon.execute("PRAGMA foreign_key_check").fetchall()

    command.downgrade(cfg, "a4c8d1e2b709")
    command.upgrade(cfg, "c2e4f8a1d309")
    command.upgrade(cfg, "head")
    command.check(cfg)
    engine.dispose()


async def test_xlsx_json_seed_imports_schema_and_batch_hard_limits(db, api):
    import io
    import openpyxl

    # 1. Dataset schema & SSRF validation
    bad_ds = await api.post(
        f"{A}/acquisition/datasets",
        json={
            "name": "Local Unsafe",
            "official_url": "https://127.0.0.1/data.csv",
            "license_name": "CC0",
            "commercial_reuse_conditions": "None",
        },
    )
    assert bad_ds.status_code == 422

    # 2. Batch hard limits enforcement (<= 50 batch, <= 200 reqs, <= 1800s, require_candidate=True)
    for payload in (
        {"name": "Too Large", "batch_size": 51, "max_requests": 100},
        {"name": "Too Many Reqs", "batch_size": 25, "max_requests": 201},
        {"name": "Too Long", "batch_size": 25, "max_requests": 100, "max_duration_seconds": 1801},
        {"name": "No Candidate Guard", "batch_size": 10, "max_requests": 20, "require_candidate": False},
    ):
        r_bad = await api.post(f"{A}/discovery/batches", json=payload)
        assert r_bad.status_code == 422, payload

    # 3. XLSX streaming upload, preview, license-verified execution & JSON export
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["company_name", "official_website", "career_website", "country", "state", "city"])
    ws.append(["DECCAN CLOUD COMPUTING PRIVATE LIMITED", "https://deccancloud.example/", "https://deccancloud.example/careers", "IN", "Telangana", "Hyderabad"])
    ws.append(["INVALID HOST PRIVATE LIMITED", "http://localhost:8000/", "", "IN", "Karnataka", "Bengaluru"])
    xlsx_buf = io.BytesIO()
    wb.save(xlsx_buf)
    wb.close()

    up_x = await api.post(
        f"{A}/acquisition/seeds/upload?filename=seeds.xlsx",
        content=xlsx_buf.getvalue(),
        headers={"content-type": "application/octet-stream"},
    )
    assert up_x.status_code == 201
    xid = up_x.json()["job"]["id"]
    exec_x = await api.post(
        f"{A}/acquisition/seeds/jobs/{xid}/execute",
        json={"license_name": "Creative Commons CC0 1.0", "license_verified": True, "max_rows": 500},
    )
    assert exec_x.status_code == 200
    assert exec_x.json()["inserted_rows"] == 1 and exec_x.json()["error_rows"] == 1

    # 4. JSON upload & JSON match report export
    json_bytes = json.dumps([
        {"company_name": "NARMADA SEMICONDUCTOR PRIVATE LIMITED", "official_website": "https://narmadasemi.example/", "country": "IN", "state": "Gujarat", "city": "Ahmedabad"}
    ]).encode("utf-8")
    up_j = await api.post(
        f"{A}/acquisition/seeds/upload?filename=seeds.json",
        content=json_bytes,
        headers={"content-type": "application/octet-stream"},
    )
    assert up_j.status_code == 201
    jid = up_j.json()["job"]["id"]
    exec_j = await api.post(
        f"{A}/acquisition/seeds/jobs/{jid}/execute",
        json={"license_name": "GODL-India", "license_verified": True, "max_rows": 500},
    )
    assert exec_j.status_code == 200 and exec_j.json()["inserted_rows"] == 1
    rep_json = await api.get(f"{A}/acquisition/seeds/jobs/{jid}/export?fmt=json")
    assert rep_json.status_code == 200 and "narmadasemi.example" in rep_json.text

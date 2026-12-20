"""Comprehensive Phase 2 tests: discovery, bulk import/export, SSRF, ATS adapters, scanner, dedup, scheduler."""
from __future__ import annotations

import io
import json
import socket

import httpx
import openpyxl
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.orm import Session

from backend.app import database
from backend.app.ats.adapters import (
    AshbyAdapter,
    GreenhouseAdapter,
    LeverAdapter,
    SmartRecruitersAdapter,
    WorkdayAdapter,
)
from backend.app.ats.feeds import extract_jsonld_jobs, extract_public_api_jobs, extract_rss_jobs
from backend.app.automation.scheduler import AutomationManager
from backend.app.data.candidate_sources import CANDIDATE_SOURCES, validate_candidate_source
from backend.app.discovery.career_finder import discover_career_pages
from backend.app.discovery.india_geo import INDIAN_STATES_AND_UTS, INDUSTRIES, normalize_indian_state
from backend.app.discovery.website_finder import verify_company_website
from backend.app.extraction.summary import generate_job_summary
from backend.app.main import app
from backend.app.models import Company, Job, JobSourceReference, Permission, Scan, ScanJob, ScheduledTask, Source, TaskExecution
from backend.app.net import (
    AccessRestrictedError,
    PinnedNetworkBackend,
    ResponseLimitError,
    SafeHttpClient,
    SSRFBlockedError,
)
from backend.app.scanner.service import run_scan_job

A = "/api/v1/admin"
P = "/api/v1"


@pytest.fixture
def db(tmp_path, monkeypatch):
    from backend.app.discovery import importer

    engine = database.make_engine(tmp_path / "phase2_tests.sqlite3")
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(importer, "IMPORTS_DIR", tmp_path / "imports")
    command.upgrade(Config("alembic.ini"), "head")
    yield engine
    engine.dispose()


@pytest.fixture
async def api(db):
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://localhost",
    ) as client:
        yield client


def test_india_taxonomy_complete():
    # 28 states + 8 union territories = 36
    assert len(INDIAN_STATES_AND_UTS) == 36
    assert len(INDUSTRIES) >= 10
    assert normalize_indian_state("Orissa") == "Odisha"
    assert normalize_indian_state("NCT of Delhi") == "Delhi"
    assert normalize_indian_state("TG") == "Telangana"


async def test_bulk_company_import_csv_xlsx_json_resume_and_export(api, tmp_path):
    # 1. CSV upload, mapping, preview, duplicate detection, error report, start
    csv_bytes = (
        "Organization,Sector,Country,State,City,Industry,Web\n"
        "Acme Tech India,Private,IN,Karnataka,Bengaluru,IT and Software,https://acme.example\n"
        "Acme Tech India,Private,IN,Karnataka,Bengaluru,IT and Software,https://acme.example\n"
        "Bharat Electronics,Government,IN,Karnataka,Bengaluru,Engineering,https://bel-india.example\n"
        "X,Private,IN,Delhi,Delhi,Startups,invalid-host-without-tld\n"
    ).encode("utf-8")

    up = await api.post(
        A + "/companies/imports/upload?filename=india.csv",
        content=csv_bytes,
        headers={"Content-Type": "application/octet-stream"},
    )
    assert up.status_code == 201, up.text
    job_id = up.json()["import_job"]["id"]
    assert up.json()["estimated_total_rows"] == 4

    started = await api.post(A + f"/companies/imports/{job_id}/start", json={})
    assert started.status_code == 200
    body = started.json()
    assert body["status"] == "completed"
    assert body["inserted_rows"] == 2
    assert body["duplicate_rows"] == 1
    assert body["error_rows"] == 1

    # Verify imported companies are discovered (never auto-verified websites!)
    comps = (await api.get(A + "/companies")).json()["items"]
    assert all(c["website_status"] == "candidate" for c in comps)
    assert all(c["company_status"] == "discovered" for c in comps)

    err_rep = (await api.get(A + f"/companies/imports/{job_id}/errors")).json()
    assert err_rep["error_rows"] == 1 and len(err_rep["errors"]) == 1

    # 2. XLSX upload + pause & resume cursor
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["name", "sector", "country", "state", "city", "industry", "website"])
    ws.append(["FinBank Corp", "private", "IN", "Maharashtra", "Mumbai", "Banking and Finance", "https://finbank.example"])
    ws.append(["HealthCare Labs", "private", "IN", "Telangana", "Hyderabad", "Healthcare", "https://hclabs.example"])
    xlsx_buf = io.BytesIO()
    wb.save(xlsx_buf)
    up_x = await api.post(
        A + "/companies/imports/upload?filename=batch.xlsx",
        content=xlsx_buf.getvalue(),
        headers={"Content-Type": "application/octet-stream"},
    )
    assert up_x.status_code == 201
    xid = up_x.json()["import_job"]["id"]
    assert (await api.post(A + f"/companies/imports/{xid}/pause", json={})).json()["status"] == "paused"
    resumed = (await api.post(A + f"/companies/imports/{xid}/resume", json={})).json()
    assert resumed["status"] == "completed" and resumed["inserted_rows"] == 2

    # 3. Streaming JSON array import
    json_bytes = json.dumps([
        {"name": "Retail Mart", "sector": "private", "country": "IN", "state": "Tamil Nadu", "city": "Chennai", "industry": "Retail"},
    ]).encode("utf-8")
    up_j = await api.post(
        A + "/companies/imports/upload?filename=more.json",
        content=json_bytes,
        headers={"Content-Type": "application/octet-stream"},
    )
    assert up_j.status_code == 201
    jid = up_j.json()["import_job"]["id"]
    assert (await api.post(A + f"/companies/imports/{jid}/start", json={})).json()["inserted_rows"] == 1

    # 4. Streaming exports (CSV, JSON, XLSX)
    for fmt in ("csv", "json", "xlsx"):
        exp = await api.get(A + f"/companies/export?fmt={fmt}")
        assert exp.status_code == 200
        assert len(exp.content) > 20

    # 5. Authorized dataset incremental discovery with cursor
    ds_file = tmp_path / "authorized_ds.csv"
    ds_file.write_text(
        "name,sector,country,state,city,industry\n"
        "MNC Global India,private,IN,Haryana,Gurugram,Multinational Companies\n"
        "BPO Connect,private,IN,Uttar Pradesh,Noida,BPO and Customer Support\n",
        encoding="utf-8",
    )
    with Session(database.engine) as session:
        from backend.app.discovery.engine import run_authorized_dataset_discovery

        run1 = run_authorized_dataset_discovery(session, dataset_path=ds_file, limit=1)
        assert run1.inserted_count == 1 and run1.cursor == "1"
        run2 = run_authorized_dataset_discovery(session, dataset_path=ds_file, cursor=run1.cursor, limit=5)
        assert run2.inserted_count == 1 and run2.cursor == "2"


async def test_ssrf_redirects_size_limits_and_antibot(db, monkeypatch):
    # Test PinnedNetworkBackend blocks non-443, IP literals, unpinned hosts, private IPs
    backend = PinnedNetworkBackend({"safe.example": ["127.0.0.1"]})
    with pytest.raises(Exception):
        await backend.connect_tcp("safe.example", 80)
    with pytest.raises(Exception):
        await backend.connect_tcp("127.0.0.1", 443)
    with pytest.raises(Exception):
        await backend.connect_tcp("unpinned.example", 443)
    with pytest.raises(Exception):
        await backend.connect_tcp("safe.example", 443)

    # Test redirect to private/loopback URL is blocked before connecting
    def redirect_handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "public.example":
            return httpx.Response(302, headers={"Location": "https://127.0.0.1/secret"})
        raise AssertionError("Should never connect to private redirect target")

    client = SafeHttpClient(transport=httpx.MockTransport(redirect_handler), enforce_rate_limit=False)
    with pytest.raises(SSRFBlockedError):
        await client.fetch("https://public.example/")

    # Test response byte limit enforcement
    def big_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, headers={"content-type": "text/html"}, content=b"A" * 2048)

    small_client = SafeHttpClient(transport=httpx.MockTransport(big_handler), max_bytes=512, enforce_rate_limit=False)
    with pytest.raises(ResponseLimitError):
        await small_client.fetch("https://public.example/")

    # Test anti-bot / CAPTCHA fail-closed detection (never bypasses)
    def captcha_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            403,
            headers={"content-type": "text/html", "cf-mitigated": "challenge"},
            text="<html><body>Verify you are human <div class='cf-turnstile'></div></body></html>",
        )

    bot_client = SafeHttpClient(transport=httpx.MockTransport(captcha_handler), enforce_rate_limit=False)
    with pytest.raises(AccessRestrictedError):
        await bot_client.fetch("https://public.example/")

    # Test DNS private IP blocking
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [(2, 1, 6, "", ("10.0.0.5", 443))])
    live_client = SafeHttpClient(enforce_rate_limit=False)
    with pytest.raises(SSRFBlockedError):
        await live_client.fetch("https://rebind.example/")


async def test_official_website_finder_and_career_discovery(db):
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == "https://acme-india.example/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\nSitemap: https://acme-india.example/sitemap.xml\n")
        if url == "https://acme-india.example/sitemap.xml":
            return httpx.Response(
                200,
                headers={"content-type": "application/xml"},
                text="<urlset><url><loc>https://acme-india.example/careers</loc></url></urlset>",
            )
        if url == "https://acme-india.example/":
            return httpx.Response(
                200,
                headers={"content-type": "text/html"},
                text=(
                    "<html><head><title>Acme India Technologies</title>"
                    '<link rel="canonical" href="https://acme-india.example/">'
                    '<script type="application/ld+json">{"@type":"Organization","name":"Acme India Technologies"}</script>'
                    "</head><body>"
                    '<a href="/careers">Careers</a>'
                    '<a href="https://boards.greenhouse.io/acmeindia">Open Roles</a>'
                    "</body></html>"
                ),
            )
        if url == "https://acme-india.example/careers":
            return httpx.Response(
                200,
                headers={"content-type": "text/html"},
                text="<html><title>Careers at Acme India</title><body>Open positions</body></html>",
            )
        if "boards.greenhouse.io" in url:
            if url.endswith("robots.txt"):
                return httpx.Response(404)
            return httpx.Response(200, headers={"content-type": "text/html"}, text="<html><title>Acme Greenhouse</title></html>")
        return httpx.Response(404)

    client = SafeHttpClient(transport=httpx.MockTransport(handler), enforce_rate_limit=False)
    with Session(db) as session:
        comp = Company(
            name="Acme India Technologies",
            sector="private",
            country="IN",
            state="Karnataka",
            city="Bengaluru",
            industry="it_software",
            website="https://acme-india.example/",
        )
        session.add(comp)
        session.commit()

        res = await verify_company_website(session, comp, client)
        assert res["website_status"] == "verified"
        assert res["confidence"] >= 0.6
        assert comp.company_status == "verified"

        pages = await discover_career_pages(session, comp.website, client, company=comp, save=True)
        urls = {p["url"] for p in pages}
        assert "https://acme-india.example/careers" in urls
        assert "https://boards.greenhouse.io/acmeindia" in urls
        assert any(p["ats_provider"] == "greenhouse" for p in pages)


async def test_ats_adapters_and_feeds():
    def ats_handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.endswith("/robots.txt"):
            return httpx.Response(404)
        if "boards-api.greenhouse.io" in url:
            return httpx.Response(
                200,
                json={
                    "jobs": [
                        {
                            "id": 101,
                            "internal_job_id": 9001,
                            "title": "Backend Engineer (Python)",
                            "absolute_url": "https://boards.greenhouse.io/acme/jobs/101",
                            "location": {"name": "Bengaluru, India"},
                            "updated_at": "2026-12-01T10:00:00Z",
                            "content": "<p>Build FastAPI services with Python and SQLite. 2-4 years experience.</p>",
                            "departments": [{"name": "Platform"}],
                        }
                    ]
                },
            )
        if "api.lever.co" in url:
            return httpx.Response(
                200,
                json=[
                    {
                        "id": "lev-1",
                        "text": "Frontend Developer",
                        "applyUrl": "https://jobs.lever.co/acme/lev-1/apply",
                        "categories": {"location": "Remote, India", "commitment": "Full-time"},
                        "workplaceType": "remote",
                        "descriptionPlain": "React TypeScript Next.js engineer. 0-1 year fresher welcome.",
                        "createdAt": 1765000000000,
                    }
                ],
            )
        if "api.ashbyhq.com" in url:
            return httpx.Response(
                200,
                json={
                    "jobs": [
                        {
                            "id": "ash-1",
                            "title": "Data Engineer",
                            "location": "Hyderabad, India",
                            "employmentType": "FullTime",
                            "isRemote": False,
                            "publishedAt": "2026-12-02T09:00:00Z",
                            "applyUrl": "https://jobs.ashbyhq.com/acme/ash-1/application",
                            "descriptionPlain": "SQL, Python, Docker pipelines. B.Tech required.",
                        }
                    ]
                },
            )
        if "api.smartrecruiters.com" in url:
            return httpx.Response(
                200,
                json={
                    "company": {"name": "SmartCorp"},
                    "content": [
                        {
                            "id": "sr-1",
                            "uuid": "uuid-sr-1",
                            "name": "QA Automation Engineer",
                            "releasedDate": "2026-12-03T12:00:00Z",
                            "location": {"city": "Pune", "region": "Maharashtra", "country": "IN", "remote": False},
                            "typeOfEmployment": {"label": "Full-time"},
                            "experienceLevel": {"label": "Mid-Senior level"},
                        }
                    ],
                },
            )
        if "myworkdayjobs.com" in url:
            return httpx.Response(
                200,
                json={
                    "jobPostings": [
                        {
                            "title": "Cloud Architect",
                            "externalPath": "/job/Bengaluru/Cloud-Architect_JR100",
                            "locationsText": "Bengaluru, India",
                            "postedOn": "2026-12-04",
                            "bulletFields": ["JR100"],
                        }
                    ]
                },
            )
        return httpx.Response(404)

    client = SafeHttpClient(transport=httpx.MockTransport(ats_handler), enforce_rate_limit=False)
    gh = await GreenhouseAdapter().collect("https://boards.greenhouse.io/acme", client)
    lv = await LeverAdapter().collect("https://jobs.lever.co/acme", client)
    ab = await AshbyAdapter().collect("https://jobs.ashbyhq.com/acme", client)
    sr = await SmartRecruitersAdapter().collect("https://jobs.smartrecruiters.com/SmartCorp", client)
    wd = await WorkdayAdapter().collect("https://acme.wd1.myworkdayjobs.com/External", client)

    assert len(gh) == 1 and gh[0].requisition_id == "9001" and "Python" in gh[0].skills
    assert len(lv) == 1 and lv[0].work_mode == "remote" and lv[0].is_fresher is True
    assert len(ab) == 1 and ab[0].location_city == "Hyderabad" and ab[0].location_state == "Telangana"
    assert len(sr) == 1 and sr[0].requisition_id == "uuid-sr-1" and sr[0].location_city == "Pune"
    assert len(wd) == 1 and wd[0].requisition_id == "JR100"

    # Test JSON-LD, RSS, and Public API extractors
    html_ld = '<script type="application/ld+json">{"@type":"JobPosting","title":"Support Engineer","hiringOrganization":{"name":"HelpDesk"},"jobLocation":{"address":{"addressLocality":"Mumbai","addressRegion":"MH","addressCountry":"IN"}},"description":"SQL and Linux support role."}</script>'
    ld_jobs = extract_jsonld_jobs(html_ld, "https://helpdesk.example/careers")
    assert len(ld_jobs) == 1 and ld_jobs[0].company_name == "HelpDesk"

    rss_xml = """<?xml version="1.0"?><rss version="2.0"><channel><title>Jobs</title><item><title>Acme: DevOps Intern</title><link>https://acme.example/jobs/devops</link><description>Docker and Kubernetes internship</description></item></channel></rss>"""
    rss_jobs = extract_rss_jobs(rss_xml, "https://acme.example/feed")
    assert len(rss_jobs) == 1 and rss_jobs[0].employment_type == "Internship" and rss_jobs[0].is_fresher

    api_json = json.dumps({"jobs": [{"id": 55, "title": "Remote Python Dev", "company_name": "RemoteCo", "url": "https://remoteco.example/jobs/55", "candidate_required_location": "Worldwide", "description": "Python FastAPI"}]})
    api_jobs = extract_public_api_jobs(api_json, "https://remotive.com/api/remote-jobs")
    assert len(api_jobs) == 1 and api_jobs[0].work_mode == "remote"


async def test_55_candidate_sources_permissions_and_external_links(api, db):
    assert len(CANDIDATE_SOURCES) == 55
    res = await api.post(A + "/sources/import-candidates", json={})
    assert res.status_code == 200
    assert res.json()["total_catalog"] == 55
    assert res.json()["inserted"] == 55

    # Idempotent re-import
    res2 = await api.post(A + "/sources/import-candidates", json={})
    assert res2.json()["inserted"] == 0 and res2.json()["skipped"] == 55

    # All candidate sources default to disabled automated collection
    sources = (await api.get(A + "/sources?size=100")).json()["items"]
    assert len(sources) == 55
    assert all(s["enabled"] is False for s in sources)

    # Restricted platform cannot be enabled for scraping
    linkedin = next(s for s in sources if s["host"] == "www.linkedin.com")
    assert linkedin["permitted_method"] == "external_search_link"
    assert (await api.post(A + f"/sources/{linkedin['id']}/toggle", json={"enabled": True})).status_code == 409

    # External search links work and respect domain blocks
    ext = (await api.get(P + "/external-search-links?q=python&location=bengaluru")).json()["items"]
    assert any("linkedin.com" in item["url"] and "python" in item["url"] for item in ext)
    blk = (await api.post(A + "/blocks", json={"host": "linkedin.com", "reason": "Test block"})).json()
    ext_after = (await api.get(P + "/external-search-links?q=python")).json()["items"]
    assert not any("linkedin.com" in item["url"] for item in ext_after)
    await api.delete(A + f"/blocks/{blk['id']}")

    # Validation checks robots.txt & availability without enabling scraping
    def val_handler(request: httpx.Request) -> httpx.Response:
        if str(request.url).endswith("/robots.txt"):
            return httpx.Response(200, text="User-agent: *\nDisallow: /\n")
        return httpx.Response(200, text="OK")

    with Session(db) as session:
        src = session.get(Source, 1)
        out = await validate_candidate_source(
            session,
            src,
            SafeHttpClient(transport=httpx.MockTransport(val_handler), enforce_rate_limit=False),
        )
        assert out["robots_status"] == "disallowed"
        assert src.enabled is False


async def test_scanner_preview_dedup_summary_and_public_filters(api, db, authorized_endpoint):
    def scan_handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.endswith("/robots.txt"):
            return httpx.Response(404)
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text="""
            <html><head><title>TechCorp Careers</title>
            <script type="application/ld+json">
            {
              "@type": "JobPosting",
              "title": "Software Engineer - Python",
              "identifier": {"value": "REQ-2026-42"},
              "datePosted": "TODAY", "qualifications": "B.Tech",
              "hiringOrganization": {"name": "TechCorp India"},
              "jobLocation": {"address": {"addressLocality": "Bengaluru", "addressRegion": "Karnataka", "addressCountry": "IN"}},
              "employmentType": "FULL_TIME",
              "baseSalary": {"currency": "INR", "value": {"minValue": 1200000, "maxValue": 1800000, "unitText": "YEAR"}},
              "url": "https://careers.techcorp.example/apply/42?utm_source=portal",
              "description": "<p>Fresher and 0-2 years Python FastAPI SQL developer needed for 2026 batch. 3 vacancies.</p>"
            }
            </script></head><body>TechCorp Careers</body></html>
            """.replace("TODAY", database.now().date().isoformat()),
        )

    with Session(db) as session:
        authorized_endpoint(session, "TechCorp India", "https://careers.techcorp.example/jobs")
        sj = ScanJob(
            mode="single",
            target_urls_json=json.dumps(["https://careers.techcorp.example/jobs"]),
            status="queued",
            total_urls=1,
            operator_confirmed_permission=True,
        )
        session.add(sj)
        session.commit()
        sj_id = sj.id

    client_factory = lambda: SafeHttpClient(transport=httpx.MockTransport(scan_handler), enforce_rate_limit=False)
    done = await run_scan_job(sj_id, client_factory=client_factory, auto_stage_drafts=False)
    assert done.status == "completed" and done.jobs_extracted == 1 and done.jobs_saved == 0

    # Extracted item is in preview, NOT published and NOT even in jobs table until approved!
    assert (await api.get(A + "/jobs")).json()["total"] == 0
    preview = (await api.get(A + f"/scanner/jobs/{sj_id}/extracted")).json()["items"]
    assert len(preview) == 1
    assert preview[0]["requisition_id"] == "REQ-2026-42"
    assert preview[0]["location_city"] == "Bengaluru"
    assert preview[0]["location_state"] == "Karnataka"
    assert preview[0]["vacancy_count"] == 3
    assert "TechCorp India" in preview[0]["generated_summary"]

    # Manual approve & save into pending verification queue
    save_res = (await api.post(A + f"/scanner/jobs/{sj_id}/save", json={"extracted_ids": [preview[0]["id"]]})).json()
    assert save_res["saved"] == 1
    jobs_list = (await api.get(A + "/jobs")).json()["items"]
    assert len(jobs_list) == 1 and jobs_list[0]["state"] == "pending"

    # Re-scan via different tracking URL + same requisition ID -> must NOT create duplicate job!
    with Session(db) as session:
        sj2 = ScanJob(
            mode="single",
            target_urls_json=json.dumps(["https://careers.techcorp.example/jobs?ref=mirror"]),
            status="queued",
            total_urls=1,
            operator_confirmed_permission=True,
        )
        session.add(sj2)
        session.commit()
        sj2_id = sj2.id
    await run_scan_job(sj2_id, client_factory=client_factory, auto_stage_drafts=False)
    prev2 = (await api.get(A + f"/scanner/jobs/{sj2_id}/extracted")).json()["items"]
    assert prev2[0]["duplicate_of_job_id"] == jobs_list[0]["id"]

    # Recheck the existing grant, verify, enqueue, publish, check public filters
    job_row = jobs_list[0]
    assert (await api.post(A + f"/sources/{job_row['source_id']}/toggle", json={"enabled": True})).status_code == 200
    updated = await api.put(
        A + "/permissions/1",
        json={
            "source_id": job_row["source_id"],
            "collection_allowed": True,
            "storage_allowed": True,
            "reuse_allowed": True,
            "republication_allowed": True,
            "evidence_url": "https://careers.techcorp.example/terms",
            "notes": "Official employer career page", "commercial_reuse_allowed": True,
            "attribution_requirements": "Direct link",
        },
    )
    assert updated.status_code == 200
    assert (await api.post(A + f"/jobs/{job_row['id']}/verify", json={})).status_code == 200
    assert (await api.post(A + f"/jobs/{job_row['id']}/enqueue", json={})).status_code == 200
    assert (await api.post(A + f"/jobs/{job_row['id']}/publish", json={})).status_code == 200

    # Test all public filters
    assert (await api.get(P + "/jobs?state=Karnataka&city=Bengaluru&fresher_only=true&recent_days=1")).json()["total"] == 1
    assert (await api.get(P + "/jobs?exp_min=10")).json()["total"] == 0
    assert (await api.get(P + f"/jobs?company_id={job_row['company_id']}")).json()["total"] == 1

    # Summary omits undisclosed details
    minimal_sum = generate_job_summary(
        title="Clerk",
        company_name="Gov Org",
        location="Delhi",
        country="IN",
        work_mode="onsite",
        employment_type="Full-time",
        apply_url="https://gov.example/apply",
        source_name="Gov Portal",
    )
    assert "Compensation:" not in minimal_sum and "Experience:" not in minimal_sum


async def test_scheduler_retries_crash_recovery_and_emergency_stop(api, db):
    # Automation is disabled by default
    status = (await api.get(A + "/automation/status")).json()
    assert status["automation_enabled"] is False
    assert status["http_worker_limit"] == 4
    assert status["browser_worker_limit"] == 1

    # Create source without permission so scheduled scan fails and triggers retry backoff
    src = (await api.post(A + "/sources", json={"name": "RetrySrc", "kind": "api", "url": "https://retry.example/", "enabled": False})).json()
    task = (
        await api.post(
            A + "/automation/tasks",
            json={
                "name": "Scan RetrySrc",
                "task_type": "source_scan",
                "source_id": src["id"],
                "interval_minutes": 15,
                "enabled": True,
                "max_retries": 2,
                "backoff_seconds": 30,
            },
        )
    ).json()

    manager = AutomationManager()
    ex = await manager.execute_task(task["id"])
    assert ex.status == "retrying"

    # Pause, resume and cancel task lifecycle
    assert (await api.post(A + f"/automation/tasks/{task['id']}/pause", json={})).json()["status"] == "paused"
    assert (await api.post(A + f"/automation/tasks/{task['id']}/resume", json={})).json()["status"] == "idle"

    # Crash recovery resets stale 'running' records
    with Session(db) as session:
        t = session.get(ScheduledTask, task["id"])
        t.status = "running"
        session.add(TaskExecution(task_id=task["id"], task_type="source_scan", status="running", worker_kind="http"))
        session.commit()

    rec = (await api.post(A + "/automation/recover", json={})).json()
    assert rec["recovered_tasks"] >= 1 and rec["recovered_executions"] >= 1

    # Enable automation then trigger Emergency Stop
    assert (await api.post(A + "/automation/toggle", json={"automation_enabled": True, "http_worker_limit": 4, "browser_worker_limit": 1})).json()["automation_enabled"] is True
    stop = (await api.post(A + "/automation/emergency-stop", json={})).json()
    assert stop["emergency_stop"] is True and stop["automation_enabled"] is False
    assert (await api.get("/health")).json()["automation_enabled"] is False

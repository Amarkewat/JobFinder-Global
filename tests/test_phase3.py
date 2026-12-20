"""Phase 3 tests. All database writes go to unique temporary SQLite files."""
from datetime import timedelta
import json
import socket

import httpx
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from backend.app import database
from backend.app.automation.scheduler import AutomationManager
from backend.app.database import now
from backend.app.discovery.career_finder import _is_career_candidate, detect_ats_provider
from backend.app.discovery.website_finder import verify_company_website
from backend.app.main import app
from backend.app.models import AppSettings, CareerSite, Company, Job, Permission, QueueItem, ReviewEvent, ScheduledTask, Source
from backend.app.net import SafeHttpClient, SSRFBlockedError
from backend.app.review import auto_publish, checks, review
from backend.app.safety import resolve_public
from scripts.india_directory import project

ADMIN = "/api/v1/admin"
JOBS = "/api/v1/jobs"


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "phase3.sqlite3"
    engine = database.make_engine(path)
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "db_path", path)
    command.upgrade(Config("alembic.ini"), "head")
    with Session(engine, expire_on_commit=False) as session:
        session.add(Company(name="Test Studio", country="IN", sector="private", industry="it_software",
                    website="https://studio.example/", official_domain="studio.example", website_status="verified",
                    company_status="verified", verification_evidence="Test legal name match", last_verified_at=now()))
        session.add(Source(name="Test Studio", url="https://studio.example/jobs", host="studio.example",
                           kind="official", status="approved", enabled=True, permitted_method="html_permitted"))
        session.flush()
        session.add(CareerSite(company_id=1, source_id=1, url="https://studio.example/jobs",
                    host="studio.example", enabled=True, verification_status="verified",
                    employer_relationship="same_domain", last_verified_at=now()))
        session.add(Permission(source_id=1, commercial_reuse_allowed=True, evidence_quality="explicit_written",
                    attribution_requirements="Direct link", collection_allowed=True, reuse_allowed=True, storage_allowed=True,
                    republication_allowed=True, evidence_url="https://studio.example/terms", notes="Test-only grant"))
        session.add(Job(company_id=1, source_id=1, title="Python Engineer", location="Pune", country="IN",
                    employment_type="Full-time", work_mode="remote", is_fresher=True, description="Fixture only",
                    apply_url="https://studio.example/role/42", apply_host="studio.example",
                    source_url="https://studio.example/jobs", posted_at=now(), skills="SQL",
                    qualification="Degree", requisition_id="REF42", salary_min=30000, salary_max=70000,
                    salary_currency="INR"))
        session.commit()
        yield session
    engine.dispose()


@pytest.fixture
async def api(db):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://localhost") as client:
        yield client


def fixture_client(code=200, body="Test Studio Python Engineer Pune REF42 Degree 30000 70000 INR", headers=None):
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if body.startswith("Test Studio"):
            return httpx.Response(code, text=body+" "+now().date().isoformat(), headers=headers or {"content-type":"text/html"})
        return httpx.Response(code, text=body, headers=headers or {"content-type": "text/html"})
    return SafeHttpClient(transport=httpx.MockTransport(handler))


def answer(monkeypatch, *addresses):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *args, **kw: [
        (None, None, None, None, (addr, 443)) for addr in addresses])
    return resolve_public("https://test.example/")


def test_dns64_matches_and_only_native_addresses_are_pinned(monkeypatch):
    assert answer(monkeypatch, "64:ff9b::808:808", "8.8.8.8") == {"8.8.8.8"}


@pytest.mark.parametrize("addresses", [
    ("64:ff9b::808:808",), ("64:ff9b::808:808","1.1.1.1"),
    ("64:ff9b::7f00:1", "127.0.0.1"), ("64:ff9b::a9fe:a9fe", "169.254.169.254"),
    ("64:ff9b:1::808:808", "8.8.8.8"), ("::ffff:8.8.8.8","8.8.8.8"),
    ("64:ff9b::808:808","8.8.8.8","10.0.0.1"), ("2002:0808:0808::1","8.8.8.8"),
    ("fe80::1",), ("224.0.0.1",), (),
])
def test_ambiguous_and_non_public_answers_fail(monkeypatch, addresses):
    with pytest.raises(ValueError):
        answer(monkeypatch, *addresses)


async def test_robots_fail_closed_even_from_cache_and_redirect_scope():
    client = SafeHttpClient(transport=httpx.MockTransport(lambda req: httpx.Response(503)))
    for _ in range(2):
        assert not (await client.check_robots("https://studio.example/")).allowed
    with pytest.raises(SSRFBlockedError):
        await fixture_client(302, headers={"location": "https://outside.example/"}).fetch(
            "https://studio.example/", same_host=True)


async def test_review_needs_evidence_and_live_grant(db):
    job = db.get(Job, 1)
    assert not checks(db, job)
    assert (await review(db, job, fixture_client(200, "Generic homepage")))["state"] == "pending"
    job.description = "Pay a registration fee"
    assert "scam_indicator" in checks(db, job)
    job.description = "Fixture"
    job.posted_at = now() - timedelta(days=60)
    assert "missing_or_stale_posting" in checks(db, job)
    job.posted_at = now()
    job.salary_max = 1
    assert "inconsistent_salary" in checks(db, job)
    job.salary_max = 70000
    job.company.website_status = "candidate"
    assert "unconfirmed_employer_or_application" in checks(db, job)
    job.company.website_status = "verified"
    assert (await review(db, job, fixture_client()))["state"] == "verified"
    flags = db.get(AppSettings, 1)
    assert not flags.auto_publish and not flags.automation_enabled
    assert not auto_publish(db, job)
    flags.auto_publish = flags.automation_enabled = flags.publishing_enabled = True
    flags.emergency_stop = True
    assert not auto_publish(db, job)
    flags.emergency_stop = False
    job.source.permission.republication_allowed = False
    assert not auto_publish(db, job)
    job.source.permission.republication_allowed = True
    assert auto_publish(db, job)
    assert not auto_publish(db, job)
    assert not db.scalar(select(QueueItem))
    assert job.state == "published"
    assert {"auto_enqueue","auto_publish"} <= set(db.scalars(select(ReviewEvent.action)))


@pytest.mark.parametrize("code,body,expired", [(404,"",True),(410,"",True),
    (200,"This position has been filled",True), (200,'{"id":"REF42","status":"withdrawn"}',True),
    (500,"",False), (429,"",False), (200,"Nothing to show",False)])
async def test_expiry_vs_outage(db, code, body, expired):
    job = db.get(Job, 1)
    job.state = "queued"
    db.add(QueueItem(job_id=job.id))
    db.commit()
    client = fixture_client(code, body, {"content-type":"application/json" if body.startswith("{") else "text/html"})
    result = await review(db, job, client, monitor=True)
    assert result["state"] == ("expired" if expired else "queued")
    assert bool(db.scalar(select(QueueItem))) is not expired


async def test_rights_revocation_deadline_and_public_reads(db, api):
    job = db.get(Job, 1)
    job.state, job.published_at, job.verified_at = "published", now(), now()
    db.commit()
    assert (await api.get(JOBS + "/1")).status_code == 200
    job.source.permission.republication_allowed = False
    db.commit()
    assert (await api.get(JOBS)).json()["total"] == 0
    assert (await api.get(JOBS + "/1")).status_code == 404
    assert (await review(db, job, monitor=True))["reason"] == "rights_withdrawn"
    job.state = "pending"
    job.deadline = now().date() - timedelta(days=1)
    assert (await review(db, job))["reason"] == "deadline_passed"


async def test_incremental_index_and_keyset(db, api):
    job = db.get(Job, 1)
    job.state, job.published_at, job.verified_at = "published", now(), now()
    for key in range(2, 5):
        db.add(Job(company_id=1, source_id=1, title=f"Analyst {key}", location="Pune", country="IN",
                employment_type="Full-time", work_mode="remote", is_fresher=False, description="Fixture",
                apply_url=f"https://studio.example/{key}", apply_host="studio.example",
                posted_at=now(), source_url=job.source_url, qualification="Degree", requisition_id=f"FX{key}",
                state="published", published_at=job.published_at, verified_at=now()))
    db.commit()
    for q in ("python sql deg", "studio", "Pune", "software"):
        assert (await api.get(JOBS, params={"q":q})).json()["total"] >= 1
    for q in ('" OR *', 'NOT*', '(x:)'):
        assert (await api.get(JOBS, params={"q":q})).status_code == 200
    filters = {"salary_min":60000,"currency":"inr","industry":"it_software","posted_since":str(now().date())}
    assert (await api.get(JOBS, params=filters)).json()["total"] == 1
    assert (await api.get(JOBS, params=filters | {"salary_min":80000})).json()["total"] == 0
    first = (await api.get(JOBS, params={"cursor":"start","size":2})).json()
    second = (await api.get(JOBS, params={"cursor":first["next_cursor"],"size":2})).json()
    assert [r["id"] for r in first["items"]+second["items"]] == [4,3,2,1]
    assert second["next_cursor"] is None
    assert (await api.get(JOBS, params={"cursor":"bad"})).status_code == 422
    job.title = "Designer"
    job.company.name = "Renamed Employer"
    db.commit()
    assert (await api.get(JOBS+"?q=python")).json()["total"] == 0
    assert (await api.get(JOBS+"?q=designer+renamed")).json()["total"] == 1
    db.delete(job)
    db.commit()
    assert not db.scalar(text("SELECT rowid FROM job_fts WHERE rowid=1"))


async def test_manual_rollback_and_review_history(api):
    for action in ("verify", "enqueue", "publish", "rollback"):
        assert (await api.post(ADMIN+"/jobs/1/"+action,json={})).status_code == 200
    assert (await api.get(ADMIN+"/publishing-queue")).json()["total"] == 1
    assert (await api.get(JOBS)).json()["total"] == 0
    assert (await api.get(ADMIN+"/history/job/1")).json()["total"] == 4
    assert (await api.get(ADMIN+"/control")).json()["automatic_publishing"] is False


async def test_conflict_queue_and_career_false_positive(db, api):
    company = db.get(Company,1)
    body = '<title>Test Studio</title><meta property="og:site_name" content="Another Corporation">'
    result = await verify_company_website(db, company, fixture_client(200,body))
    assert result["website_status"] == "candidate"
    assert (await api.get(ADMIN+"/website-review")).json()["total"] == 1
    assert (await api.post(ADMIN+"/website-review/1",json={"approve":True,"evidence":"Example evidence"})).status_code == 409
    assert not _is_career_candidate("https://studio.example/funds/growth-opportunities","Opportunities Fund","studio.example")[0]
    assert not _is_career_candidate("https://other.co.in/jobs","Jobs","studio.co.in")[0]
    assert not detect_ats_provider("https://jobs.lever.co.outside.example/jobs")


async def test_due_tasks_disabled_recovery_limits_and_backup(db, tmp_path):
    manager = AutomationManager()
    for task_type in ("backup","job_verify","expiry_check","publish","career_discovery"):
        db.add(ScheduledTask(name=task_type, task_type=task_type, enabled=True,
                             next_run_at=now()-timedelta(days=1)))
    db.commit()
    assert await manager.dispatch_due_tasks() == []
    settings = db.get(AppSettings, 1)
    settings.automation_enabled = True
    settings.http_worker_limit = 1
    db.commit()
    ids = await manager.dispatch_due_tasks()
    assert len(ids) == 1
    result = await manager._active_tasks[ids[0]]
    assert result.status == "completed" and list((tmp_path / "backups").glob("*.sqlite3"))
    db.expire_all()
    assert db.get(ScheduledTask, 1).next_run_at > now()
    db.commit()
    assert (await manager.execute_task(2, client_factory=fixture_client)).status == "completed"
    assert (await manager.execute_task(4)).items_succeeded == 0


def test_directory_provenance_and_exclusions():
    record = {"id":"TEST"*5,"attributes":{"entity":{"legalName":{"name":"Fixture Private Limited"},
              "status":"ACTIVE","jurisdiction":"IN","legalAddress":{"country":"IN","region":"IN-KA",
              "city":"BANGALORE","addressLines":["Private field"]},"legalForm":{"id":"YSP9"}}}}
    row = project(record, "test")
    assert row["city"] == "Bengaluru" and row["state"] == "Karnataka"
    assert "Private field" not in str(row) and json.loads(row["discovery_metadata"])["license"] == "CC0-1.0"
    record["attributes"]["entity"]["status"] = "INACTIVE"
    assert project(record,"test") is None


async def test_career_application_links_are_candidates_only():
    from backend.app.discovery.career_finder import verify_career_url
    body = """<title>Careers</title><h1>Open positions</h1>
        <a href="/apply/42">Apply</a><a href="https://other.example/7">Apply</a>"""
    found = await verify_career_url("https://studio.example/careers", "html_navigation", fixture_client(200,body))
    assert found.application_links == ["https://studio.example/apply/42"]
    body = "<title>Investment opportunities</title><footer>Careers and apply now</footer>"
    assert not await verify_career_url("https://studio.example/fund", "html_navigation", fixture_client(200,body))


async def test_robots_alone_is_not_an_automatic_grant(db):
    job = db.get(Job,1)
    job.source.permission.evidence_url = "https://studio.example/robots.txt"
    assert "permission_or_block" in checks(db, job)
    assert (await review(db, job, fixture_client()))["state"] == "pending"


async def test_scope_registry_and_missed_run_retry(db):
    from backend.app.scanner.service import _ensure_url_allowed
    job = db.get(Job,1)
    with pytest.raises(PermissionError):
        _ensure_url_allowed(db, "https://other.example/path", source_id=1, operator_confirmed=True)
    job.source.permission.storage_allowed = False
    with pytest.raises(PermissionError):
        _ensure_url_allowed(db, job.apply_url, source_id=None, operator_confirmed=True)
    settings = db.get(AppSettings,1)
    settings.automation_enabled = True
    task = ScheduledTask(name="Disabled grant",task_type="source_scan",source_id=1,enabled=True,max_retries=1)
    db.add(task)
    db.commit()
    manager = AutomationManager()
    assert (await manager.execute_task(task.id)).status == "retrying"
    assert (await manager.execute_task(task.id)).status == "failed"
    db.expire_all()
    assert db.get(ScheduledTask, task.id).status == "failed"
    assert not await manager.dispatch_due_tasks()


async def test_duplicate_fails_rules_and_manual_publish(db,api):
    db.add(Job(company_id=1, source_id=1, title="Another title", location="Pune", country="IN",
               employment_type="Full-time", work_mode="remote", is_fresher=True, description="Fixture",
               apply_url="https://studio.example/role/43", apply_host="studio.example", requisition_id="REF42"))
    db.commit()
    assert "duplicate" in checks(db,db.get(Job,1))
    assert (await api.post(ADMIN+"/jobs/1/verify",json={})).status_code == 409

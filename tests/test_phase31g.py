"""Only isolated SQLite and intercepted provider requests. No workspace or external writes."""
from datetime import timedelta

import httpx
import pytest
from sqlalchemy import select, text

from backend.app.ats.adapters import USAJOBSAdapter, USAJOBS_URL
from backend.app.automation import local
from backend.app.automation.feeds import REMOTIVE, HIMALAYAS, enroll, valid_destination
from backend.app.automation.scheduler import AutomationManager
from backend.app.database import now, open_session
from backend.app.extraction.normalizer import extract_qualification, classify_location
from backend.app.models import AppSettings, Job, LocalSchedule, ScanJob, Source
from backend.app.net import SafeHttpClient
from backend.app.safety import can_automate_source
from test_phase31f import api, _seed_local_api_source

BASE = "/api/v1/admin/automation"
JOBS = "/api/v1/jobs"


def setup_feed(db):
    sid, _ = _seed_local_api_source(db)
    src = db.get(Source, sid)
    src.enabled, src.status = True, "approved"
    enroll(db, src)
    db.commit()
    return sid


def payload():
    row = dict(id=4501, title="Fixture Quasar Engineer", company_name="Test Fixture",
               url="https://remotive.com/remote-jobs/engineering/quasar-4501",
               candidate_required_location="Bengaluru, India",
               publication_date=(now() - timedelta(days=2)).isoformat(),
               description="Entry-level, 3+ years experience. Scrum Master certification.")
    return {"jobs": [row, row, row | {"url": "https://unreviewed.example/jobs/4501"},
                     row | {"publication_date": None}, row | {"url": row["url"]+"1",
                           "publication_date": (now() - timedelta(days=40)).isoformat()}]}


def fixture_client(code=200, callback=None):
    def reply(req):
        if req.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        assert str(req.url) == REMOTIVE
        if callback:
            callback()
        return httpx.Response(code, json=payload(), headers={"retry-after": "24000"})
    return SafeHttpClient(transport=httpx.MockTransport(reply))


async def test_local_queue_to_search_and_revocation(api):
    with open_session() as db:
        sid = setup_feed(db)
        assert not local.claim(db)
        with pytest.raises(PermissionError):
            can_automate_source(db, sid)
    assert (await api.post(BASE+"/local/start", json={})).is_success
    with open_session() as db:
        task = local.claim(db)
        assert task and not local.claim(db)
    await local.run(*task, client_factory=fixture_client)
    with open_session() as db:
        scan = db.get(ScanJob, task[1])
        assert (scan.status, scan.jobs_saved, scan.jobs_duplicates, scan.jobs_rejected) == ("completed", 1, 1, 3)
        assert db.scalar(text("select count(*) from job_fts where job_fts match 'Quasar'")) == 1
        assert not db.get(AppSettings, 1).automation_enabled
        assert not db.get(AppSettings, 1).auto_publish
    home = (await api.get(JOBS+"?size=6")).json()
    assert home["items"][0]["title"] == "Fixture Quasar Engineer"
    job_id = home["items"][0]["id"]
    for query, expected in [("q=Quasar",1), ("scope=public",0), ("recent_days=1",0),
                            ("date_basis=discovered&recent_days=1",1), ("experienced_only=true",1),
                            ("fresher_only=true",0), ("country=IN",1), ("category=international",0)]:
        assert (await api.get(JOBS+"?"+query)).json()["total"] == expected
    assert (await api.get(f"{JOBS}/{job_id}?scope=public")).status_code == 404
    assert (await api.get("/api/v1/public-export/jobs")).json()["total"] == 0
    assert (await api.get(JOBS,headers={"x-forwarded-host":"outside.example"})).json()["total"] == 0
    assert (await api.put(f"{BASE}/local/interval/{sid}",json={"minutes":5})).status_code == 422
    assert (await api.put(f"{BASE}/local/interval/{sid}",json={"minutes":500})).is_success
    assert (await api.post(BASE+"/local/scan",json={})).is_success
    with open_session() as db:
        assert not local.claim(db)
        item, src = db.get(LocalSchedule, sid), db.get(Source, sid)
        item.next_run_at = item.blocked_until = src.last_scanned_at = now() - timedelta(days=2)
        db.commit()
        repeat = local.claim(db)
    await local.run(*repeat, client_factory=fixture_client)
    with open_session() as db:
        assert db.get(ScanJob, repeat[1]).jobs_saved == 0
        job = db.get(Job, job_id)
        job.expires_at = now() - timedelta(seconds=1)
        db.commit()
        assert (await api.get(JOBS)).json()["total"] == 0
        local.expire(db)
        db.commit()
        assert job.state == "expired"


async def test_retry_emergency_and_missed_schedule(api):
    with open_session() as db:
        sid = setup_feed(db)
    for action in ("start", "pause", "resume", "stop", "start"):
        assert (await api.post(BASE+"/local/"+action,json={})).is_success
        with open_session() as db:
            if action in ("pause", "stop"):
                assert local.claim(db) is None
    with open_session() as db:
        task = local.claim(db)
        local.recover(db)
        db.commit()
        assert db.get(ScanJob, task[1]).status == "cancelled" and not local.claim(db)
        row = db.get(LocalSchedule, sid)
        row.next_run_at = row.blocked_until = now() - timedelta(days=3)
        db.commit()
        task = local.claim(db)
    await local.run(*task, client_factory=lambda: fixture_client(429))
    with open_session() as db:
        item = db.get(LocalSchedule, sid)
        assert item.retry_count == 1 and item.next_run_at > now() + timedelta(seconds=23900)
        assert not item.suspended and not local.claim(db)
    assert (await api.post(BASE+"/emergency-stop",json={})).is_success
    assert (await api.post(BASE+"/local/start",json={})).status_code == 409
    assert (await api.post(BASE+"/local/reset",json={})).json()["local"]["state"] == "stopped"


async def test_in_flight_grant_change(api):
    with open_session() as db:
        sid = setup_feed(db)
        db.get(AppSettings, 1).local_automation = "running"
        task = local.claim(db)
    def revoke():
        with open_session() as db:
            db.get(Source, sid).permission.local_display_allowed = False
            db.commit()
    await local.run(*task, client_factory=lambda: fixture_client(callback=revoke))
    with open_session() as db:
        assert db.get(LocalSchedule,sid).suspended and not db.scalar(select(Job.id))


async def test_one_owner_and_reopen(api):
    first, second = AutomationManager(), AutomationManager()
    await first.start_background_loop()
    try:
        with pytest.raises(BlockingIOError):
            await second.start_background_loop()
    finally:
        await first.stop_background_loop()
    await second.start_background_loop()
    await second.stop_background_loop()


async def test_usajobs_header_scope(monkeypatch):
    monkeypatch.setenv("USAJOBS_USER_AGENT","fixture@example.org")
    monkeypatch.setenv("USAJOBS_API_KEY","test")
    def reply(req):
        if req.url.path == "/robots.txt":
            assert "Authorization-Key" not in req.headers
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        assert req.url.host == "data.usajobs.gov" and req.headers["Authorization-Key"] == "test"
        return httpx.Response(302, headers={"location": "https://data.usajobs.gov/other"})
    client = SafeHttpClient(transport=httpx.MockTransport(reply))
    with pytest.raises(PermissionError, match="redirect"):
        await USAJOBSAdapter().collect(USAJOBS_URL, client)
    with pytest.raises(PermissionError, match="restricted"):
        await USAJOBSAdapter().collect(USAJOBS_URL+"?other=1", client)
    assert client.request_count == 2


def test_fields_and_destinations():
    assert extract_qualification("Skilled Scrum Master responsible for master data.") is None
    assert extract_qualification("Master's degree required") == "Postgraduate"
    assert classify_location(location_text="Zürich")["country"] == "CH"
    assert classify_location(location_text="Worldwide")["country"] == "ZZ"
    for link in ["http://himalayas.app/companies/a/jobs/b", "https://himalayas.app.example/companies/a/jobs/b",
                 "https://himalayas.app/companies/a/jobs/b?next=https://outside.example", "https://127.0.0.1/"]:
        assert not valid_destination(HIMALAYAS, link)

async def test_country_eligibility_and_exact_degree_filters(api):
    with open_session() as db:
        setup_feed(db)
        db.get(AppSettings, 1).local_automation = "running"
        task = local.claim(db)
    await local.run(*task, client_factory=fixture_client)
    with open_session() as db:
        item = db.scalar(select(Job))
        item.qualification = "Postgraduate, B.Sc."
        item.eligibility_countries = "IN, SA"
        db.commit()
    for query, count in [("eligible_in=SA", 1), ("country=SA", 0), ("eligible_in=US", 0),
                         ("qualification=Graduate", 0), ("qualification=BSc", 1),
                         ("qualification=Postgraduate", 1)]:
        assert (await api.get(JOBS+"?"+query)).json()["total"] == count

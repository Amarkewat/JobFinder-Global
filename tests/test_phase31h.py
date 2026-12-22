"""Isolated checks for the reviewed provider catalog and private discovery."""
from datetime import timedelta

import httpx
from sqlalchemy import select
from backend.app.automation import local
from backend.app.automation.catalog import INDIA, GLOBAL, SWEDEN, JOBICY, extract, next_page
from backend.app.automation.feeds import valid_destination
from backend.app.database import open_session, now
from backend.app.models import Job, ScanJob, LocalSchedule
from backend.app.net import SafeHttpClient
from scripts.expand_feeds import install
from test_phase31f import api

BASE = "/api/v1"
AUTO = BASE + "/admin/automation"


async def test_private_india_feed(api):
    with open_session() as db:
        install(db, {INDIA: "partial"})
        db.commit()
    result = await api.post(AUTO + '/local/start', json={})
    assert result.is_success
    with open_session() as db:
        task = local.claim(db)
    def transport(req):
        if req.url.path == '/robots.txt':
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        assert str(req.url) == INDIA
        row = dict(id=1, title="Isolated Finance Assistant", organization="Example Fixture",
                   location="Delhi", country="IN", descriptionExcerpt="Banking internship in Delhi",
                   jobType="Internship", postedAt=(now()-timedelta(days=1)).isoformat(),
                   closingDate=(now()+timedelta(days=3)).isoformat(),
                   url="https://devglobaljobs.com/jobs/detail/fixture-1")
        return httpx.Response(200, json={"jobs": [row, row, {}, row | {"url":"https://fake.example/jobs/1"}]})
    await local.run(*task, client_factory=lambda: SafeHttpClient(transport=httpx.MockTransport(transport)))
    with open_session() as db:
        scan = db.get(ScanJob, task[1])
        assert (scan.jobs_saved, scan.jobs_duplicates, scan.jobs_rejected) == (1,1,2)
        assert db.scalar(select(Job.country)) == "IN"
        assert db.get(LocalSchedule, task[0]).successes == 1
    home = (await api.get(BASE + "/home")).json()
    assert home["counts"]["india"] == home["counts"]["closing"] == home["counts"]["internships"] == 1
    assert home["counts"]["posted"] == 0 and home["counts"]["discovered"] == 1
    for headers in ({}, {"x-forwarded-for": "203.0.113.2"}):
        result = await api.get(BASE + ("/home" if headers else "/home?scope=public"), headers=headers)
        assert not any(result.json()["facets"].values()) and not result.json()["counts"]
    assert (await api.get(BASE + "/jobs?closing_soon=true")).json()["total"] == 1
    assert (await api.get(BASE + '/jobs?q=Finance')).json()['total'] == 1
    assert (await api.get(BASE + '/public-export/jobs')).json()['total'] == 0


def test_pagination_never_follows_foreign_urls():
    assert not next_page(JOBICY, 1, dict(nextCursor='&redirect=foo'))
    assert next_page(JOBICY, 1, dict(nextCursor='abc+2=')) == JOBICY + '&cursor=abc%2B2%3D'
    assert not next_page(JOBICY, 2, dict(nextCursor='next'))
    assert next_page(GLOBAL, 1, dict(jobs=[{}]*100)) == GLOBAL+'&offset=100'
    assert not next_page(SWEDEN, 1, dict(hits=[]))
    assert not valid_destination(INDIA, "https://devglobaljobs.com/jobs/detail/1?next=foo")
    assert not list(extract(SWEDEN, [dict(removed=True)]))


async def test_tenant_structured_board_only():
    from backend.app.ats.registry import collect_from_url, match_ats_adapter
    import pytest
    for host, key in [("fixture.keka.com", "keka"), ("fixture.darwinbox.in", "darwinbox"),
                      ("fixture.successfactors.com", "sap_successfactors")]:
        url = 'https://' + host + '/careers'
        def answer(req):
            if req.url.path == '/robots.txt':
                return httpx.Response(200, text='User-agent: *\nAllow: /')
            assert str(req.url) == url
            return httpx.Response(200, text=f"""<script type="application/ld+json">
                {{"@type":"JobPosting", "title":"Fixture Specialist", "datePosted":"2026-12-11",
                 "hiringOrganization":{{"name":"Fixture"}}, "url":"{url}/1"}}
                </script>""")
        adapter = match_ats_adapter(url)
        client = SafeHttpClient(transport=httpx.MockTransport(answer))
        rows = await adapter.collect(url, client, company_name="Fixture")
        assert len(rows) == 1 and rows[0].ats_provider == key
    internal = "https://tenant.fa.us2.oraclecloud.com/hcmRestApi/resources/latest/recruitingCEJobRequisitions"
    with pytest.raises(PermissionError):
        await collect_from_url(internal, client)


async def test_jobicy_closure_and_registry(api):
    from backend.app.automation.catalog import STATUS
    with open_session() as db:
        install(db, {JOBICY:"partial"})
        db.commit()
    await api.post(AUTO + '/local/start', json={})
    def answer(req):
        if req.url.path == '/robots.txt':
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if str(req.url) == STATUS+"55":
            return httpx.Response(200, json={"jobs":[{"id":55,"status":"closed"}]})
        assert str(req.url) == JOBICY
        row = dict(id=55, companyName="Example Fixture", jobTitle="Analytics Specialist",
                   jobDescription="Isolated reporting fixture", jobGeo="Canada",
                   pubDate=(now()-timedelta(days=1)).isoformat(), expiryDate=(now()+timedelta(days=4)).isoformat(),
                   url="https://jobicy.com/jobs/55-example")
        return httpx.Response(200, json={"jobs":[row]})
    for turn in range(2):
        with open_session() as db:
            task = local.claim(db)
        await local.run(*task, client_factory=lambda: SafeHttpClient(transport=httpx.MockTransport(answer)))
        with open_session() as db:
            j = db.scalar(select(Job))
            assert j and j.state == ("expired" if turn else "verified")
            assert (await api.get(BASE+f'/companies/{j.company_id}?scope=public')).status_code == 404
            assert not (await api.get(BASE + '/companies?scope=public')).json()['items']
            db.get(LocalSchedule, task[0]).blocked_until = None
            db.get(LocalSchedule, task[0]).next_run_at = now()
            j.source.last_scanned_at = None
            db.commit()
    result = (await api.get(AUTO+'/registry')).json()
    assert len(result["history"]) == 2
    assert result["sources"][0]["decision"] == "Scheduled"


def test_role_classification():
    from backend.app.extraction.normalizer import classify_job_category, normalize_employment_type
    assert normalize_employment_type("International sales") != "Internship"
    assert normalize_employment_type("Apprentice") == "Apprenticeship"
    assert classify_job_category("Banking associate") == "finance_hr"
    assert classify_job_category("Manufacturing operator") == "manufacturing"


async def test_transient_dns_and_unsafe_answer_have_different_recovery(api):
    from backend.app.net import DNSLookupUnavailable, SSRFBlockedError
    from backend.app.models import AppSettings
    from scripts.review_schedules import reviewed
    import pytest
    with open_session() as db:
        install(db, {INDIA: "partial", GLOBAL: "partial"})
        db.get(AppSettings, 1).local_automation = "running"
        db.commit()
    for failure, expected in [(OSError("unavailable"),DNSLookupUnavailable), (ValueError("unsafe"), SSRFBlockedError)]:
        def lookup(_):
            raise failure
        with open_session() as db:
            task = local.claim(db)
        await local.run(*task, client_factory=lambda:SafeHttpClient(resolver=lookup))
        with open_session() as db:
            item = db.get(LocalSchedule,task[0])
            assert item.last_error == expected.__name__
            assert item.suspended == (expected is SSRFBlockedError)
            assert item.next_run_at > now()
            if item.suspended:
                db.get(AppSettings, 1).local_automation = "paused"
                src = reviewed(db, item)
                assert item.suspended
                src.permission.revoked_at = now()
                db.flush()
                with pytest.raises(PermissionError):
                    reviewed(db,item)

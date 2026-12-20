"""Employer acquisition and permission regressions. Network access is never needed."""
from datetime import timedelta
import json

from alembic import command
from alembic.config import Config
import httpx
import pytest
from sqlalchemy import select

from backend.app import database
from backend.app.ats.registry import collect_from_url
from backend.app.database import now, open_session
from backend.app.discovery.career_finder import detect_ats_provider, verify_career_url
from backend.app.discovery.onboarding import evaluate_source_onboarding
from backend.app.discovery.seed_importer import match_company_seed, normalize_seed_row
from backend.app.discovery.website_finder import verify_company_website
from backend.app.main import app
from backend.app.models import CareerSite, Company, CompanyWebsiteCandidate, Job, Permission, Source
from backend.app.net import SafeHttpClient
from backend.app.safety import can_automate_source

ADMIN = "/api/v1/admin"
URL = "https://studio.example/jobs"


@pytest.fixture
async def api(tmp_path, monkeypatch):
    path = tmp_path / "pilot.sqlite3"
    engine = database.make_engine(path)
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "db_path", path)
    monkeypatch.setattr("backend.app.discovery.importer.IMPORTS_DIR", tmp_path / "imports")
    command.upgrade(Config("alembic.ini"), "head")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://localhost") as client:
        yield client
    engine.dispose()


async def test_no_grant_or_checkbox_activation(api, monkeypatch):
    async def unexpected(*args, **kwargs):
        pytest.fail("Unauthorized network request")

    monkeypatch.setattr(SafeHttpClient, "fetch", unexpected)
    source = dict(name="Studio", url=URL, kind="official", permitted_method="html_permitted")
    for extra in ({"enabled": True}, {"status": "approved"}):
        assert (await api.post(ADMIN + "/sources", json=source | extra)).status_code == 409
    assert (await api.post(ADMIN + "/sources", json=source)).status_code == 201
    assert (await api.put(ADMIN + "/sources/1", json=source | {"enabled": True})).status_code == 409
    assert (await api.post(ADMIN + "/sources/1/toggle", json={"enabled": True})).status_code == 409
    assert (await api.post(ADMIN + "/sources/1/scan-now", json={})).status_code == 409
    for url in (URL, "https://unknown.example/jobs"):
        result = await api.post(ADMIN + "/scanner/scan", json={"urls": [url], "operator_confirmed_permission": True})
        assert result.status_code == 409
    grant = dict(source_id=1, collection_allowed=True, reuse_allowed=True,
                 evidence_url="https://studio.example/terms", notes="Incomplete evidence")
    perm = (await api.post(ADMIN + "/permissions", json=grant)).json()
    assert not perm["storage_allowed"] and not perm["republication_allowed"]


async def test_permission_and_ownership_are_independent(api, authorized_endpoint):
    with open_session() as db:
        company, source = authorized_endpoint(db, "Studio", URL)
        grant = source.permission
        site = db.scalar(select(CareerSite))
        assert can_automate_source(db, source.id) == source
        for obj, attr, bad in (
            (grant, "commercial_reuse_allowed", False), (grant, "collection_allowed", False),
            (grant, "reuse_allowed", False), (grant, "storage_allowed", False),
            (grant, "evidence_quality", "unverified"), (grant, "expires_on", now().date() - timedelta(days=1)),
            (grant, "evidence_url", "https://studio.example/robots.txt?read=1"), (grant, "revoked_at", now()),
            (company, "website_status", "candidate"), (site, "verification_status", "candidate"),
            (site, "employer_relationship", "unconfirmed_third_party"), (site, "url", URL + "/other"),
        ):
            old = getattr(obj, attr)
            setattr(obj, attr, bad)
            with pytest.raises(PermissionError):
                can_automate_source(db, source.id)
            assert not evaluate_source_onboarding(db, source.id)["eligible_for_collection"]
            setattr(obj, attr, old)
        grant.republication_allowed = False
        assert can_automate_source(db, source.id) == source
        assert not evaluate_source_onboarding(db, source.id)["eligible_for_publication"]
        db.commit()
    for url in ("https://studio.example/sensitive", URL + "?tenant=other"):
        res = await api.post(ADMIN + "/scanner/scan", json={"source_id": 1, "urls": [url]})
        assert res.status_code == 409


async def test_manual_and_public_recheck_after_changes(api, authorized_endpoint):
    with open_session() as db:
        comp, source = authorized_endpoint(db, "Studio", URL)
        db.add(Job(company_id=comp.id, source_id=source.id, source_url=URL,
                   title="Platform engineer", description="Isolated fixture", location="Pune", country="IN",
                   work_mode="onsite", employment_type="Full-time", is_fresher=False,
                   apply_host="other.example", apply_url="https://other.example/42",
                   qualification="Degree", requisition_id="REQ42", posted_at=now()))
        db.commit()

    async def transition(action, expected):
        r = await api.post(ADMIN + "/jobs/1/" + action, json={})
        assert r.status_code == expected, r.text

    await transition("verify", 409)
    with open_session() as db:
        job = db.get(Job, 1)
        job.apply_url, job.apply_host = "https://studio.example/42", "studio.example"
        job.posted_at = now() - timedelta(days=90)
        db.commit()
    await transition("verify", 409)
    with open_session() as db:
        db.get(Job, 1).posted_at = now()
        db.commit()
    await transition("verify", 200)
    await transition("enqueue", 200)
    with open_session() as db:
        db.get(Permission, 1).commercial_reuse_allowed = False
        db.commit()
    await transition("publish", 409)
    with open_session() as db:
        db.get(Permission, 1).commercial_reuse_allowed = True
        db.commit()
    await transition("publish", 200)
    assert (await api.get("/api/v1/jobs/1")).status_code == 200
    with open_session() as db:
        db.get(Job, 1).posted_at = now() - timedelta(days=90)
        db.commit()
    assert (await api.get("/api/v1/jobs/1")).status_code == 404
    assert (await api.get("/api/v1/jobs")).json()["total"] == 0


async def test_provenance_survives_verification_and_domain_collision(api):
    body = (b"company_name,official_website,legal_name,country,evidence,source_url\n"
            b"Studio,https://studio.example/,,IN,First party navigation,https://studio.example/about\n")
    base = ADMIN + "/acquisition"
    r = await api.post(base + "/seeds/upload?filename=pilot.csv", headers={"content-type": "text/csv"}, content=body)
    key = r.json()["job"]["id"]
    r = await api.post(base + f"/seeds/jobs/{key}/execute", json={"license_name": "Fixture permission", "license_verified": True})
    assert r.json()["inserted_rows"] == 1
    with open_session() as db:
        candidate = db.scalar(select(CompanyWebsiteCandidate))
        assert candidate.last_verified_at is None and db.get(Company, 1).legal_name is None
    r = await api.post(ADMIN + "/companies/1/candidates/1/decide?approve=true&reason=pretend", json={})
    assert r.status_code == 409
    with open_session() as db:
        client = SafeHttpClient(transport=httpx.MockTransport(lambda req: httpx.Response(404)
            if req.url.path == "/robots.txt" else httpx.Response(200, headers={"content-type": "text/html"},
            text='<title>Studio</title><link rel="canonical" href="https://studio.example/"><p>Studio</p>')))
        assert (await verify_company_website(db, db.get(Company, 1), client))["website_status"] == "verified"
        row = db.scalar(select(CompanyWebsiteCandidate))
        assert row.discovery_method == "seed_import"
        assert json.loads(row.evidence_details_json)["source_url"] == "https://studio.example/about"
        mismatch = normalize_seed_row(dict(company_name="Other", official_website="https://studio.example/"), {})
        assert match_company_seed(db, mismatch)["match_category"] == "conflicting_match"
    metrics = (await api.get(base + "/overview")).json()["metrics"]
    assert metrics["website_seeds_imported"] == metrics["newly_verified_websites"] == 1
    assert metrics["companies_matched"] == metrics["authorized_endpoints"] == metrics["genuine_vacancies_collected"] == 0


async def test_embedded_vendor_is_not_a_grant_or_a_tenant():
    assert detect_ats_provider("https://job-boards.eu.greenhouse.io/studio") == "greenhouse"
    assert detect_ats_provider("https://studio.keka.com/careers") == "keka"
    assert detect_ats_provider("https://studio.darwinbox.in/careers/allJobs") == "darwinbox"
    assert not detect_ats_provider("https://studio.keka.com.other.example/careers")
    seen = []

    def handler(request):
        seen.append(str(request.url))
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(200, headers={"content-type": "text/html"}, text=(
            '<title>Studio careers</title><h1>Jobs at Studio</h1><a href="https://jobs.lever.co/studio">Careers</a>'
            '<link rel="alternate" type="application/rss+xml" href="https://external.example/feed">'))

    client = SafeHttpClient(transport=httpx.MockTransport(handler))
    page = await verify_career_url(URL, "html_navigation", client, origin_host="studio.example")
    assert page.ats_provider == "lever" and page.page_type == "career_page" and page.board_identifier is None
    await collect_from_url(URL, client)
    assert seen == ["https://studio.example/robots.txt", URL, URL]


async def test_vendor_name_fragment_and_draft_status_do_not_grant_rights(api, authorized_endpoint):
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(200, headers={"content-type": "text/html"},
                              text="<title>Studio Abroad</title><h1>Jobs at Studio Abroad</h1>")

    page = await verify_career_url("https://jobs.lever.co/studio", "html_ats_link:lever",
        SafeHttpClient(transport=httpx.MockTransport(handler)), origin_host="studio.example", company_name="Studio India")
    assert page.verification_status == "candidate" and page.employer_relationship == "unconfirmed_third_party"
    with open_session() as db:
        _, source = authorized_endpoint(db, "Studio India", URL)
        source.enabled = False
        source.permission.commercial_reuse_allowed = False
        db.commit()
    base = ADMIN + "/acquisition/permission-requests"
    draft = (await api.post(base, json={"company_id": 1, "source_id": 1})).json()
    assert draft["status"] == "draft" and "refresh frequency" in draft["body_text"]
    path = base + f"/{draft['id']}/status"
    assert (await api.post(path, json={"status": "granted"})).status_code == 422
    assert (await api.post(path, json={"status": "granted", "evidence_url": "https://studio.example/consent"})).status_code == 200
    assert (await api.post(ADMIN + "/sources/1/toggle", json={"enabled": True})).status_code == 409
    stats = (await api.get(ADMIN + "/acquisition/overview")).json()["metrics"]
    assert stats["pending_permission_requests"] == stats["authorized_endpoints"] == 0

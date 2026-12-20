import socket
from urllib.parse import urlunsplit

import httpx
import pytest
from alembic import command
from alembic.config import Config

from backend.app import database
from backend.app.main import app
from backend.app.models import Company, CareerSite
from backend.app.database import now
from backend.app.safety import resolve_public

A = "/api/v1/admin"
P = "/api/v1"
COMPANY = dict(name="Test fixture", sector="government", country="in", website="https://work.example")
SOURCE = dict(name="Source fixture", url="https://apply.work.example/jobs", kind="official", enabled=False, permitted_method="html_permitted")
PERMIT = dict(source_id=1, collection_allowed=True, reuse_allowed=True,
              storage_allowed=True, republication_allowed=True, commercial_reuse_allowed=True,
              attribution_requirements="Direct link", evidence_url="https://work.example/license", notes="Fixture for isolated tests")
JOB = dict(company_id=1, source_id=1, title="Example vacancy", location="Berlin",
           country="DE", work_mode="remote", employment_type="Full-time", is_fresher=True,
           description="Isolated test description", apply_url="https://apply.work.example/1",
           qualification="Degree", source_url=SOURCE["url"], requisition_id="FX1", posted_at=now().isoformat())


@pytest.fixture
def db(tmp_path, monkeypatch):
    engine = database.make_engine(tmp_path / "tests.sqlite3")
    monkeypatch.setattr(database, "engine", engine)
    command.upgrade(Config("alembic.ini"), "head")
    yield engine
    engine.dispose()


@pytest.fixture
async def api(db):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                 base_url="http://localhost") as client:
        yield client


async def create(c, path, data):
    result = await c.post(f"{A}/{path}", json=data)
    assert result.status_code == 201, result.text
    return result.json()


async def prepare(c):
    assert (await create(c, "companies", COMPANY))["country"] == "IN"
    await create(c, "sources", SOURCE)
    await create(c, "jobs", JOB)


async def action(c, name, code=200):
    result = await c.post(f"{A}/jobs/1/{name}", json={})
    assert result.status_code == code, result.text


async def enable_verified_endpoint(api, *, existing_site=False):
    with database.open_session() as session:
        comp = session.get(Company, 1)
        comp.company_status = comp.website_status = "verified"
        comp.last_verified_at = now()
        comp.verification_evidence = "Confirmed employer identity"
        if existing_site:
            site = session.get(CareerSite, 1)
        else:
            site = CareerSite(company_id=1, source_id=1, url=SOURCE["url"], host="apply.work.example", enabled=True)
            session.add(site)
        site.verification_status = "verified"
        site.employer_relationship = "official_subdomain"
        site.last_verified_at = now()
        session.commit()
    assert (await api.post(A + "/sources/1/toggle", json={"enabled": True})).status_code == 200


async def test_publication_and_search(api):
    await prepare(api)
    assert (await api.get(P + "/jobs/1")).status_code == 404
    await action(api, "publish", 409)
    await action(api, "verify", 409)
    await create(api, "permissions", PERMIT | {"reuse_allowed": False})
    await action(api, "verify", 409)
    await api.put(A + "/permissions/1", json=PERMIT | {"expires_on": "2000-01-01"})
    await action(api, "verify", 409)
    assert (await api.put(A + "/permissions/1", json=PERMIT)).status_code == 200
    assert (await api.get(A + "/sources/1/policy")).json()["documented"]
    await enable_verified_endpoint(api)
    await action(api, "verify")
    await action(api, "enqueue")
    await action(api, "enqueue", 409)
    assert (await api.get(A + "/publishing-queue")).json()["items"][0]["job"]["id"] == 1
    settings = dict(publishing_enabled=False, page_size=5)
    await api.put(A + "/settings", json=settings)
    await action(api, "publish", 409)
    await api.put(A + "/settings", json=settings | {"publishing_enabled": True})
    await action(api, "publish")
    for category in ["remote", "international", "government", "fresher"]:
        data = (await api.get(P + f"/jobs?category={category}&q=fixture&location=ber&ids=1")).json()
        assert data["total"] == 1 and data["size"] == 5
    assert (await api.get(P + "/jobs?category=private")).json()["total"] == 0
    assert (await api.get(P + "/jobs/1")).json()["company_name"] == COMPANY["name"]
    for host in ["apply.work.example", "work.example"]:
        block = await create(api, "blocks", {"host": host, "reason": "test block"})
        assert (await api.get(P + "/jobs/1")).status_code == 404
        assert (await api.get(A + "/stats")).json()["published"] == 0
        assert (await api.delete(f"{A}/blocks/{block['id']}")).status_code == 204
        assert (await api.get(P + "/jobs/1")).status_code == 200
    await api.delete(A + "/permissions/1")
    assert (await api.get(P + "/jobs")).json()["total"] == 0


async def test_edit_and_archive(api):
    await prepare(api)
    await create(api, "permissions", PERMIT)
    await enable_verified_endpoint(api)
    await action(api, "verify")
    await action(api, "enqueue")
    edit = await api.put(A + "/jobs/1", json=JOB | {"deadline": "2022-01-01"})
    assert edit.json()["state"] == "pending" and edit.json()["verified_at"] is None
    assert (await api.get(A + "/publishing-queue")).json()["total"] == 0
    await action(api, "verify", 409)
    await action(api, "reject")
    await action(api, "reopen")
    await action(api, "archive")
    assert (await api.get(A + "/jobs?state=archived")).json()["total"] == 1


async def test_management(api):
    assert (await api.get("/")).json()["docs"] == "/docs"
    assert (await api.get("/health")).json()["status"] == "ok"
    assert (await api.get("/openapi.json")).status_code == 200
    assert (await api.get(A + "/stats")).json()["jobs"] == 0
    await prepare(api)
    assert (await api.post(A + "/companies", json=COMPANY)).status_code == 409
    assert (await api.delete(A + "/companies/1")).status_code == 409
    await create(api, "companies", COMPANY | {"name": "Another", "website": "https://another.example"})
    assert (await api.get(P + "/companies?page=2&size=1")).json()["items"][0]["id"] == 1
    assert (await api.get(P + "/companies/2")).json()["name"] == "Another"
    assert (await api.delete(A + "/companies/2")).status_code == 204
    site = dict(company_id=1, source_id=1, url="https://apply.work.example/careers")
    await create(api, "career-sites", site)
    assert (await api.put(A + "/career-sites/1", json=site | {"url": "https://other.example"})).status_code == 422
    assert (await api.put(A + "/sources/1", json=SOURCE | {"kind": "third_party"})).status_code == 409
    await create(api, "scans", dict(source_id=1, found=0, result="skipped", notes="Test only"))
    assert (await api.get(A + "/scans")).json()["total"] == 1
    assert (await api.post(P + "/contact", json=dict(message="Test", email="user@test.example"))).status_code == 201
    assert (await api.get(A + "/messages")).json()["total"] == 1
    assert (await api.get(P + "/jobs?size=101")).status_code == 422
    assert (await api.get(P + "/jobs?size=0")).json()["error"]["code"] == "validation"


@pytest.mark.parametrize("url", ["http://bad.example", "https://localhost", "https://127.0.0.1",
                                 "https://[::1]", "https://x.local",
                                 # Synthetic userinfo tests rejection and redaction on the reserved example domain.
                                 urlunsplit(("https", "user:pass@test.example", "", "", "")),
                                 "https://0x7f000001", "https://test.example:9999", "https://x.example\\@evil.example"])
async def test_urls(api, url):
    r = await api.post(A + "/sources", json=SOURCE | {"url": url})
    assert r.status_code == 422 and "user:pass" not in r.text


async def test_origin(api):
    for header in [{"origin": "https://unrelated.example"}, {"host": "evil.example"},
                   {"sec-fetch-site": "cross-site"}]:
        assert (await api.get(A + "/stats", headers=header)).status_code == 403
    assert (await api.post(A + "/sources", content="{}")).status_code == 415


def test_dns(monkeypatch):
    answers = [(2, 1, 6, "", ("8.8.8.8", 443))]
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: answers)
    assert resolve_public("https://test.example") == {"8.8.8.8"}
    answers.append((2, 1, 6, "", ("169.254.169.254", 443)))
    with pytest.raises(ValueError):
        resolve_public("https://test.example")


def test_migration_roundtrip(db):
    config = Config("alembic.ini")
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    command.check(config)


async def test_scanner_requires_documentation_even_for_official_sites(db, api):
    from sqlalchemy.orm import Session

    from backend.app.safety import review_target

    def preflight():
        with Session(db) as session:
            return review_target(session, 1)

    await create(api, "companies", COMPANY)
    await create(api, "sources", SOURCE | {"kind": "official"})
    url = SOURCE["url"]
    await create(api, "career-sites", dict(company_id=1, source_id=1, url=url, enabled=True))
    with pytest.raises(PermissionError):
        preflight()
    await create(api, "permissions", PERMIT)
    await enable_verified_endpoint(api, existing_site=True)
    assert preflight() == url
    await create(api, "blocks", dict(host="work.example", reason="Withdraw access"))
    with pytest.raises(PermissionError):
        preflight()
    assert (await api.get(A + "/sources/1/policy")).json()["blocked"]


async def test_large_ids_are_rejected(api):
    for path in [A + "/sources/", P + "/jobs/", P + "/companies/", P + "/jobs?ids="]:
        assert (await api.get(path + "9" * 30)).status_code == 422

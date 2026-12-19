"""Phase 3.1C regression suite: offline enrichment, priority engine, multi-signal verification, ATS & batches."""
from __future__ import annotations

from datetime import timedelta
import json
import sqlite3

from alembic import command
from alembic.config import Config
import httpx
import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from backend.app import database
from backend.app.ats.registry import supported_platform_catalog
from backend.app.database import now
from backend.app.discovery.batch import (
    create_discovery_batch,
    execute_discovery_batch,
    export_batch_report,
    retry_failed_batch_items,
)
from backend.app.discovery.career_finder import (
    _is_career_candidate,
    detect_ats_provider,
    discover_career_pages,
    extract_board_identifier,
    identify_ats_platforms,
)
from backend.app.discovery.enrichment import run_offline_enrichment
from backend.app.discovery.india_geo import infer_industry_from_evidence, infer_state_from_postal_code
from backend.app.discovery.permissions_finder import discover_source_permission_evidence
from backend.app.discovery.priority import (
    DEFAULT_PRIORITY_WEIGHTS,
    recompute_all_company_priorities,
    tier_for_score,
)
from backend.app.discovery.website_finder import verify_company_website
from backend.app.main import app
from backend.app.models import (
    CareerSite,
    Company,
    CompanyWebsiteCandidate,
    DiscoveryBatch,
    DiscoveryBatchItem,
    Permission,
    Source,
)
from backend.app.net import SafeHttpClient
from backend.backup import create_backup

A = "/api/v1/admin"
P = "/api/v1"


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "phase31c.sqlite3"
    engine = database.make_engine(path)
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "db_path", path)
    command.upgrade(Config("alembic.ini"), "head")
    yield engine
    engine.dispose()


@pytest.fixture
async def api(db):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://localhost") as client:
        yield client


def test_offline_enrichment_and_priority_scoring(db):
    assert infer_state_from_postal_code("400001") == "Maharashtra"
    assert infer_state_from_postal_code("560001") == "Karnataka"
    assert infer_state_from_postal_code("110001") == "Delhi"
    assert infer_industry_from_evidence("VUNET SYSTEMS PRIVATE LIMITED")[0] == "it_software"
    assert infer_industry_from_evidence("TORUS CAPITAL FINTECH PRIVATE LIMITED")[0] == "banking_finance"
    assert infer_industry_from_evidence("SUN PHARMA BIOTECH LIMITED")[0] == "healthcare"

    with Session(db) as session:
        c1 = Company(
            name="PERCEPTYNE TECHNOLOGIES PRIVATE LIMITED",
            country="IN",
            sector="private",
            city="Serilingampally",
            state=None,
            industry="other",
            discovery_source="GLEIF CC0",
            discovery_metadata=json.dumps({"lei": "648800H334H69U76MQ94"}),
        )
        c2 = Company(
            name="AMBIGUOUS TRADELINK PRIVATE LIMITED",
            country="IN",
            sector="private",
            city="Aurangabad",  # Ambiguous across Maharashtra/Bihar -> must remain None!
            state=None,
            industry="other",
            discovery_source="GLEIF CC0",
            discovery_metadata=json.dumps({"lei": "648800AAAA1111BBBB22", "postal_code": "431001"}),
        )
        c3 = Company(
            name="BETA BIOTECH INNOVATIONS PRIVATE LIMITED",
            country="IN",
            sector="private",
            city="Mumbai",
            state=None,
            industry="other",
            website_status="quarantined" if False else "unknown",
            company_status="quarantined",
        )
        session.add_all([c1, c2, c3])
        session.commit()

        # First confirm Aurangabad WITHOUT postal_code is never guessed
        c2.postal_code = None
        c2.discovery_metadata = json.dumps({"lei": "648800AAAA1111BBBB22"})
        session.commit()

        stats = run_offline_enrichment(session)
        assert stats["states_filled"] == 2  # Serilingampally -> Telangana, Mumbai -> Maharashtra
        assert stats["ambiguous_skipped"] >= 1
        session.expire_all()

        r1, r2, r3 = session.get(Company, c1.id), session.get(Company, c2.id), session.get(Company, c3.id)
        assert r1.state == "Telangana" and r1.industry == "it_software" and r1.registration_id == "648800H334H69U76MQ94"
        assert r1.display_name == "Perceptyne Technologies" and r1.legal_name == "PERCEPTYNE TECHNOLOGIES PRIVATE LIMITED"
        assert r2.state is None  # Ambiguous city NOT guessed!
        assert r3.state == "Maharashtra" and r3.industry == "healthcare"
        assert r3.priority_score == 0.0 and r3.priority_tier == "P4"  # Quarantined company stays P4 / 0
        assert r1.priority_score > r2.priority_score
        assert r1.priority_tier == tier_for_score(r1.priority_score)
        reasons = json.loads(r1.priority_reasons_json)
        assert len(reasons) >= 7 and r1.priority_version == "v1.0"


async def test_configurable_priority_weights_api(db, api):
    with Session(db) as s:
        s.add(Company(name="PUNE CLOUD SYSTEMS PRIVATE LIMITED", country="IN", sector="private", city="Pune", state="Maharashtra", industry="it_software"))
        s.commit()

    w_res = await api.get(f"{A}/priority/weights")
    assert w_res.status_code == 200 and w_res.json() == DEFAULT_PRIORITY_WEIGHTS
    updated = {**DEFAULT_PRIORITY_WEIGHTS, "country_india": 28.0, "priority_state_city": 25.0}
    put_res = await api.put(f"{A}/priority/weights", json=updated)
    assert put_res.status_code == 200 and put_res.json()["country_india"] == 28.0
    rec = await api.post(f"{A}/priority/recompute", json={})
    assert rec.status_code == 200 and rec.json()["scored"] == 1


async def test_multi_signal_website_verification_edge_cases(db, api):
    with Session(db) as session:
        c_ok = Company(
            name="BENGALURU CYBER DEFENCE PRIVATE LIMITED",
            legal_name="BENGALURU CYBER DEFENCE PRIVATE LIMITED",
            country="IN",
            sector="private",
            city="Bengaluru",
            state="Karnataka",
            registration_id="U72900KA2020PTC123456",
            website="https://bengalurucyber.example/",
        )
        c_weak = Company(
            name="DELTA MANUFACTURING PRIVATE LIMITED",
            country="IN",
            sector="private",
            website="https://delta.example/",
        )
        c_parked = Company(
            name="ORION TEXTILES PRIVATE LIMITED",
            country="IN",
            sector="private",
            website="https://oriontextiles.example/",
        )
        c_inactive = Company(
            name="SUNRISE MOTORS PRIVATE LIMITED",
            country="IN",
            sector="private",
            website="https://sunrisemotors.example/",
        )
        c_other_org = Company(
            name="VERTEX HEALTH PRIVATE LIMITED",
            country="IN",
            sector="private",
            website="https://vertex.example/",
        )
        c_dup = Company(
            name="BENGALURU CYBER DEFENCE SUBSIDIARY PRIVATE LIMITED",
            country="IN",
            sector="private",
            city="Bengaluru",
            state="Karnataka",
            website=None,
        )
        session.add_all([c_ok, c_weak, c_parked, c_inactive, c_other_org, c_dup])
        session.commit()
        ids = (c_ok.id, c_weak.id, c_parked.id, c_inactive.id, c_other_org.id, c_dup.id)

    def handler(req: httpx.Request) -> httpx.Response:
        u = str(req.url)
        if u.endswith("/robots.txt"):
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        if "bengalurucyber.example" in u:
            return httpx.Response(
                200,
                headers={"content-type": "text/html"},
                text=(
                    "<html><head><title>Bengaluru Cyber Defence Private Limited</title>"
                    '<link rel="canonical" href="https://bengalurucyber.example/">'
                    '<script type="application/ld+json">{"@type":"Organization","name":"Bengaluru Cyber Defence Private Limited"}</script>'
                    "</head><body><p>CIN: U72900KA2020PTC123456 · Bengaluru, Karnataka · security@bengalurucyber.example</p>"
                    '<a href="/about">About</a><a href="/privacy">Privacy</a><a href="/terms">Terms</a></body></html>'
                ),
            )
        if "delta.example" in u:
            # Weak name similarity only without legal match, org match, or corroboration -> must NOT verify!
            return httpx.Response(
                200,
                headers={"content-type": "text/html"},
                text="<html><head><title>Delta Consulting</title></head><body><p>Advisory team</p></body></html>",
            )
        if "oriontextiles.example" in u:
            return httpx.Response(
                200,
                headers={"content-type": "text/html"},
                text="<html><head><title>Buy this domain - GoDaddy Parking</title></head><body>Domain is for sale at dan.com</body></html>",
            )
        if "sunrisemotors.example" in u:
            return httpx.Response(404, headers={"content-type": "text/html"}, text="<html><title>Not Found</title></html>")
        if "vertex.example" in u:
            return httpx.Response(
                200,
                headers={"content-type": "text/html"},
                text='<html><head><title>Zeta Retail International</title><meta property="og:site_name" content="Zeta Retail Corp"></head><body>Worldwide shopping</body></html>',
            )
        return httpx.Response(404)

    client = SafeHttpClient(transport=httpx.MockTransport(handler), enforce_rate_limit=False)
    with Session(db) as session:
        r_ok = await verify_company_website(session, session.get(Company, ids[0]), client)
        assert r_ok["website_status"] == "verified" and r_ok["confidence"] >= 0.85

        r_weak = await verify_company_website(session, session.get(Company, ids[1]), client)
        assert r_weak["website_status"] in ("under_review", "candidate") and r_weak["official_domain"] is None

        r_parked = await verify_company_website(session, session.get(Company, ids[2]), client)
        assert r_parked["website_status"] == "suspicious"

        r_inact = await verify_company_website(session, session.get(Company, ids[3]), client)
        assert r_inact["website_status"] == "inactive"

        r_other = await verify_company_website(session, session.get(Company, ids[4]), client)
        assert r_other["website_status"] == "rejected"

        r_dup = await verify_company_website(
            session,
            session.get(Company, ids[5]),
            client,
            candidate_url="https://bengalurucyber.example/",
        )
        assert r_dup["website_status"] == "invalid"  # Collided with c_ok verified domain

        # Verify CompanyWebsiteCandidate records stored cleanly
        cand_rows = session.scalars(select(CompanyWebsiteCandidate).where(CompanyWebsiteCandidate.company_id == ids[0])).all()
        assert len(cand_rows) == 1 and cand_rows[0].verification_status == "verified"

    # Unverified company must NOT leak website publicly; verified hides nothing real
    pub_weak = await api.get(f"{P}/companies/{ids[1]}")
    assert pub_weak.status_code == 200 and pub_weak.json()["website"] is None and pub_weak.json()["company_status"] == "discovered"
    pub_ok = await api.get(f"{P}/companies/{ids[0]}")
    assert pub_ok.status_code == 200 and pub_ok.json()["website"] == "https://bengalurucyber.example/"
    assert pub_ok.json()["company_status"] == "verified"  # Not actively_hiring when 0 visible jobs!

    # Candidate evidence viewer & SSRF refusal check
    ev = await api.get(f"{A}/companies/{ids[1]}/candidates")
    assert ev.status_code == 200 and len(ev.json()["candidates"]) == 1
    bad_ssrf = await api.post(f"{A}/companies/{ids[1]}/candidates", json={"candidate_url": "https://127.0.0.1/admin"})
    assert bad_ssrf.status_code == 422


def test_expanded_ats_detection_matrix_and_career_filtering():
    # Verify all requested 18+ ATS & career detectors
    samples = [
        ("https://boards.greenhouse.io/acmecorp", "greenhouse", "acmecorp"),
        ("https://jobs.lever.co/acmecorp", "lever", "acmecorp"),
        ("https://jobs.ashbyhq.com/acmecorp", "ashby", "acmecorp"),
        ("https://jobs.smartrecruiters.com/AcmeCorp", "smartrecruiters", "AcmeCorp"),
        ("https://acme.wd5.myworkdayjobs.com/External", "workday", "acme"),
        ("https://acme.recruitee.com/", "recruitee", "acme"),
        ("https://acme.teamtailor.com/jobs", "teamtailor", "acme"),
        ("https://acme.bamboohr.com/careers", "bamboohr", "acme"),
        ("https://apply.workable.com/acmecorp/", "workable", "acmecorp"),
        ("https://acme.applytojob.com/apply", "jazzhr", "acme"),
        ("https://acme.zohorecruit.in/jobs/Careers", "zoho_recruit", "acme"),
        ("https://careers-acme.icims.com/jobs", "icims", "careers-acme"),
        ("https://acme.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX", "oracle_recruiting", None),
        ("https://careers.acme.successfactors.com/", "sap_successfactors", None),
        ("https://jobs.phenompeople.com/acme", "phenom", None),
    ]
    for url, expected_ats, expected_id in samples:
        assert detect_ats_provider(url) == expected_ats, url
        if expected_id:
            assert extract_board_identifier(expected_ats, url) == expected_id
        assert _is_career_candidate(url, "Careers", "acme.example")[0]

    # Embedded ATS in HTML
    html = '<iframe src="https://boards.greenhouse.io/embed/acmeindia"></iframe><script src="https://cdn.phenompeople.com/txm.js"></script>'
    detected = {item["provider"] for item in identify_ats_platforms("https://acme.example/careers", html)}
    assert {"greenhouse", "phenom"}.issubset(detected)
    assert len(supported_platform_catalog()) >= 18

    # Reject non-career marketing/contact/investment/stock/category URLs cleanly
    for bad_url in (
        "https://acme.example/blog/culture",
        "https://acme.example/mutual-funds/growth",
        "https://acme.example/stocks/career-point-edutech-ltd-share-price",
        "https://acme.example/mutual-funds/sbi-automotive-opportunities-fund-direct-growth",
        "https://acme.example/contact-us",
        "https://acme.example/pricing",
        "https://otherboard.example/jobs/categories",
    ):
        assert not _is_career_candidate(bad_url, "Opportunities", "acme.example")[0], bad_url


async def test_career_prerequisite_and_permission_evidence_engine(db):
    with Session(db) as session:
        unverified = Company(name="Unverified Corp", country="IN", sector="private", website="https://unv.example/", website_status="candidate")
        verified = Company(name="Torus Digital Private Limited", country="IN", sector="private", website="https://torus.example/", official_domain="torus.example", website_status="verified", company_status="verified")
        src = Source(name="Torus Site", kind="official", url="https://torus.example/", host="torus.example", enabled=False, status="validated", permitted_method="manual_only")
        session.add_all([unverified, verified, src])
        session.commit()

        # Career discovery refuse saving when website_status != verified
        with pytest.raises(PermissionError):
            await discover_career_pages(
                session,
                unverified.website,
                SafeHttpClient(transport=httpx.MockTransport(lambda r: httpx.Response(404)), enforce_rate_limit=False),
                company=unverified,
                save=True,
            )

        def perm_handler(req: httpx.Request) -> httpx.Response:
            u = str(req.url)
            if u == "https://torus.example/robots.txt":
                return httpx.Response(200, text="User-agent: *\nAllow: /\n")
            if u == "https://torus.example/":
                return httpx.Response(
                    200,
                    headers={"content-type": "text/html"},
                    text='<html><title>Torus Digital</title><body><a href="/blogs/new-upi-api-rules">API Rules</a><a href="/platform/api-trading-platform">API Trading</a><a href="/careers">Careers</a><a href="/terms">Terms of Use</a><a href="/privacy">Privacy</a></body></html>',
                )
            if u == "https://torus.example/careers":
                return httpx.Response(
                    200,
                    headers={"content-type": "text/html"},
                    text="<html><title>Careers at Torus Digital</title><body><h1>Join us - Current openings</h1></body></html>",
                )
            if u == "https://torus.example/terms":
                return httpx.Response(
                    200,
                    headers={"content-type": "text/html"},
                    text="<html><body>Copyright © 2026 Torus Digital Private Limited. All rights reserved. Automated scraping is prohibited without prior written consent.</body></html>",
                )
            return httpx.Response(404)

        client = SafeHttpClient(transport=httpx.MockTransport(perm_handler), enforce_rate_limit=False)
        pages = await discover_career_pages(session, verified.website, client, company=verified, save=True, max_candidates=4)
        assert len(pages) == 1 and pages[0]["verification_status"] == "verified"
        cs = session.scalar(select(CareerSite).where(CareerSite.company_id == verified.id))
        assert cs is not None and cs.enabled is False and cs.employer_relationship == "same_domain"

        res = await discover_source_permission_evidence(session, src, client, homepage_html=perm_handler(httpx.Request("GET", "https://torus.example/")).text)
        assert res["evidence_quality"] == "terms_documented"
        assert res["prohibition_detected"] is True
        perm = session.scalar(select(Permission).where(Permission.source_id == src.id))
        # Must remain completely non-republishable / non-commercial even though homepage/careers were accessible
        assert perm.collection_allowed is False and perm.republication_allowed is False and perm.commercial_reuse_allowed is False
        assert perm.discovered_policy_url == "https://torus.example/terms"


async def test_controlled_batch_pause_resume_budget_retry_duplicate_and_export(db, api):
    with Session(db) as session:
        comps = [
            Company(
                name=f"ALPHA CORP {i} PRIVATE LIMITED",
                country="IN",
                sector="private",
                city="Bengaluru",
                state="Karnataka",
                industry="it_software",
                priority_score=80.0 - i,
                priority_tier="P1",
                website=f"https://alpha{i}.example/",
            )
            for i in range(1, 5)
        ]
        # Set company 3 already on cooldown & company 4 duplicate name
        comps[2].discovery_cooldown_until = now() + timedelta(hours=12)
        comps.append(Company(name="ALPHA CORP 1 PVT LTD", display_name="Alpha Corp 1", country="IN", sector="private"))
        session.add_all(comps)
        session.commit()
        ids = [c.id for c in comps[:4]]
        dup_id = comps[4].id

    # 1. Create batch with tight request budget (max_requests=2) to test budget stop & clean resume
    batch = None
    with Session(db) as session:
        batch = create_discovery_batch(session, name="Budget Stop Test", batch_size=25, max_requests=2, company_ids=ids)
        assert batch.status == "queued"

    def ok_handler(req: httpx.Request) -> httpx.Response:
        u = str(req.url)
        if u.endswith("/robots.txt"):
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text='<html><head><title>Alpha Corp 1 Private Limited</title></head><body>Alpha Corp 1 Private Limited Bengaluru</body></html>',
        )

    client_budget = SafeHttpClient(transport=httpx.MockTransport(ok_handler), enforce_rate_limit=False, max_requests=2)
    with Session(db) as session:
        res_b = await execute_discovery_batch(session, batch.id, client=client_budget)
        assert res_b.status == "stopped_budget" and res_b.requests_made == 2
        items = session.scalars(select(DiscoveryBatchItem).where(DiscoveryBatchItem.batch_id == batch.id).order_by(DiscoveryBatchItem.sequence_no)).all()
        assert any(i.status == "pending" for i in items)

        # Resume after increasing budget to finish remaining items
        res_b.max_requests = 40
        session.commit()
        client_resume = SafeHttpClient(transport=httpx.MockTransport(ok_handler), enforce_rate_limit=False, max_requests=35)
        res_done = await execute_discovery_batch(session, batch.id, client=client_resume)
        assert res_done.status == "completed"
        items2 = session.scalars(select(DiscoveryBatchItem).where(DiscoveryBatchItem.batch_id == batch.id).order_by(DiscoveryBatchItem.sequence_no)).all()
        assert items2[2].status == "skipped"  # Cooldown item cleanly skipped!

        # Test failed item retry & export
        items2[1].status = "failed"
        items2[1].attempt_count = 1
        session.commit()
        retried = retry_failed_batch_items(session, batch.id)
        assert retried.status == "paused"
        mime_c, body_c = export_batch_report(session, batch.id, "csv")
        assert "text/csv" in mime_c and "ALPHA CORP 1 PRIVATE LIMITED" in body_c

    # Pause/Cancel & API filters/duplicates/backup test
    post_b = await api.post(f"{A}/discovery/batches", json={"name": "API Cancel Test", "batch_size": 10, "max_requests": 20, "run_immediately": False})
    assert post_b.status_code == 201
    bid = post_b.json()["id"]
    assert (await api.post(f"{A}/discovery/batches/{bid}/pause", json={})).json()["status"] == "paused"
    assert (await api.post(f"{A}/discovery/batches/{bid}/cancel", json={})).json()["status"] == "cancelled"
    assert (await api.get(f"{A}/discovery/overview")).json()["total_companies"] == 5
    assert (await api.get(f"{A}/companies?priority_tier=P1&sort=priority_desc")).json()["total"] >= 1
    dups = (await api.get(f"{A}/companies/duplicates")).json()
    assert dups["total"] >= 1

    # Merge duplicate & verify backup integrity
    merged = await api.post(f"{A}/companies/{dup_id}/merge", json={"canonical_company_id": ids[0], "reason": "Confirmed identical corporate entity"})
    assert merged.status_code == 200 and merged.json()["company_status"] == "quarantined"
    bak = create_backup(database.db_path)
    with sqlite3.connect(bak.resolve().as_uri() + "?mode=ro", uri=True) as bcon:
        assert bcon.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert not bcon.execute("PRAGMA foreign_key_check").fetchall()

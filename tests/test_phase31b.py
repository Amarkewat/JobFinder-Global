"""Phase 3.1B regression suite: extraction quality, fake-job defense, governance, manual gates, remediation & backups."""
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
from backend.app.ats.feeds import extract_html_jobs_with_diagnostics, extract_rss_jobs
from backend.app.database import now
from backend.app.extraction.dedup import save_candidate_to_drafts
from backend.app.extraction.normalizer import (
    UNKNOWN_COUNTRY,
    classify_location,
    classify_non_vacancy_candidate,
    extract_qualification,
    extract_qualifications_structured,
    has_suspicious_qualification,
    normalize_extracted_job,
)
from backend.app.main import app
from backend.app.models import CareerSite, Company, Job, Permission, QueueItem, ReviewEvent, ScanExtractedJob, ScanJob, Source
from backend.app.net import SafeHttpClient
from backend.app.remediation import apply_phase31b_remediation
from backend.app.review import checks, review
from backend.app.scanner.service import approve_and_save_extracted_jobs, run_scan_job
from backend.backup import create_backup

A = "/api/v1/admin"
P = "/api/v1"


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "phase31b.sqlite3"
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


def test_qualification_extraction_positive_negative_and_required_vs_preferred():
    positive_cases = [
        ("Must have B.E. or B.Tech in Computer Science", ("B.Tech, B.E.", "B.Tech, B.E.", None)),
        ("Requires ME / M.Tech. Preferred: Ph.D.", ("M.Tech, M.E., PhD", "M.Tech, M.E.", "PhD")),
        ("Required: BCA, MCA, BSc, MSc, MBA, BCom, MCom", ("BCA, MCA, B.Sc., M.Sc., MBA", "BCA, MCA, B.Sc., M.Sc., MBA", None)),
        ("Minimum qualification: ITI electrician or Diploma", ("ITI, Diploma", "ITI, Diploma", None)),
        ("Open to 10th pass and 12th pass candidates", ("10th Pass, 12th Pass", "10th Pass, 12th Pass", None)),
        ("Any Graduate required; Postgraduate preferred", ("Graduate, Postgraduate", "Graduate", "Postgraduate")),
        ("B.E./B.Tech required. M.Tech is nice to have.", ("B.Tech, B.E., M.Tech", "B.Tech, B.E.", "M.Tech")),
    ]
    for text_in, expected in positive_cases:
        out = extract_qualifications_structured(text_in)
        for token in (expected[1] or "").split(", "):
            if token:
                assert token in (out[1] or ""), (text_in, out)
        for token in (expected[2] or "").split(", "):
            if token:
                assert token in (out[2] or ""), (text_in, out)

    # Negative regression cases: ordinary English prose must NOT emit 'be', 'me', 'iti', or 'Graduate'
    negative_texts = [
        "You will be responsible for building competitive abilities and great opportunities with me.",
        "To be considered, contact me. Activities include exciting competitions and critical initiatives.",
        "Students will graduate after the summer internship program and be able to mentor peers.",
        "Must be willing to work flexible shifts; prior initiatives and utilities experience helps.",
        "Come join our team and be the best engineer you can be while mentoring communities.",
    ]
    for text_in in negative_texts:
        assert extract_qualification(text_in) is None, (text_in, extract_qualification(text_in))
        assert extract_qualifications_structured(text_in) == (None, None, None)

    assert has_suspicious_qualification("be, iti")
    assert has_suspicious_qualification("Be, iti, Master's")
    assert not has_suspicious_qualification("B.Tech, MBA")
    assert not has_suspicious_qualification(None)


def test_country_location_and_remote_classification():
    # Implicit IN fallback removed for bare Remote / Worldwide / Not specified
    assert classify_location(location_text="Remote", title="Software Engineer")["country"] == UNKNOWN_COUNTRY
    assert classify_location(location_text="Worldwide", title="Backend Dev")["remote_scope"] == "worldwide"
    assert classify_location(location_text="Not specified")["country"] == UNKNOWN_COUNTRY

    # Country-restricted remote in titles & explicit locations
    us_rem = classify_location(location_text="Remote", title="US ONLY! REMOTE- Customer Service!")
    assert us_rem["country"] == "US" and us_rem["remote_scope"] == "country_restricted"
    ca_rem = classify_location(location_text="Remote", title="Customer Happiness Advocate (Remote - Canada)")
    assert ca_rem["country"] == "CA" and ca_rem["eligibility_countries"] == "CA"

    # Audited Brazil & France bug fixes
    br = classify_location(location_text="Brazil", title="Engenheiro(a) de Dados Sênior")
    assert br["country"] == "BR" and br["eligibility_countries"] == "BR"
    fr = classify_location(location_text="France", title="Business Analyst")
    assert fr["country"] == "FR" and fr["eligibility_countries"] == "FR"

    # Multi-country & Indian state/city vs foreign ambiguity
    mc = classify_location(location_text="Germany, United Kingdom", explicit_country="GB")
    assert mc["remote_scope"] == "multi_country" and "DE" in (mc["eligibility_countries"] or "")
    blr = classify_location(location_text="Bengaluru, Karnataka, India")
    assert blr["country"] == "IN" and blr["location_city"] == "Bengaluru" and blr["location_state"] == "Karnataka"
    la = classify_location(location_text="Los Angeles, LA, US")
    assert la["country"] == "US" and la["location_state"] is None  # LA != Ladakh!
    hyd_pk = classify_location(location_text="Hyderabad, Pakistan")
    assert hyd_pk["country"] == "PK" and hyd_pk["location_state"] is None  # Not Telangana!


def test_company_hq_separated_from_job_location(db):
    with Session(db) as session:
        src = Source(name="FeedSrc", kind="api", url="https://feed.example/", host="feed.example", enabled=False)
        session.add(src)
        session.commit()
        item = normalize_extracted_job(
            company_name="Remote Employer Corp",
            title="Senior Python Dev",
            apply_url="https://feed.example/jobs/rem-1",
            source_url="https://feed.example/jobs",
            location="Brazil",
            work_mode="remote",
            description="Fully remote role open in Brazil.",
        )
        assert item.country == "BR"
        job, created = save_candidate_to_drafts(session, data=item, source_id=src.id)
        assert created is True
        # Company HQ must NOT inherit job country 'BR' or default 'IN'!
        assert job.company.country == UNKNOWN_COUNTRY
        assert job.company.state is None and job.company.city is None


async def test_fake_vacancy_html_rejection_and_diagnostics(db, authorized_endpoint):
    fake_html = """
    <html>
      <head><title>Remote Job Board and Free AI Job Search Tools | Explorer</title></head>
      <body>
        <nav>
          <a href="/login">Sign In</a>
          <a href="/jobs/search?q=python">Search Jobs</a>
          <a href="/blog/career-advice">Career Advice</a>
        </nav>
        <main>
          <a href="/jobs/matches">AI job matching</a>
          <a href="/jobs/ai-training">AI training jobs</a>
          <a href="/remote-work-statistics/jobs/categories">Top remote job categories</a>
          <a href="/remote-work-statistics/jobs/skills">Top remote job skills</a>
          <a href="/remote-work-statistics/jobs/countries">Top countries for remote jobs</a>
          <a href="/careers">Careers</a>
        </main>
      </body>
    </html>
    """
    jobs_out, rejected = extract_html_jobs_with_diagnostics(fake_html, "https://explorer.example/")
    assert jobs_out == []
    codes = {r["code"] for r in rejected}
    titles_rej = {r["title"] for r in rejected}
    assert {"AI job matching", "AI training jobs", "Top remote job categories", "Top remote job skills", "Top countries for remote jobs"} <= titles_rej
    assert "AI_TOOL_PAGE" in codes and "CATEGORY_OR_DIRECTORY_PAGE" in codes

    # Ensure even manually staged fake ScanExtractedJob gets blocked on save/approve
    def handler(req):
        if req.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        return httpx.Response(200, headers={"content-type": "text/html"}, text=fake_html)

    with Session(db) as session:
        authorized_endpoint(session, "Explorer", "https://explorer.example/")
        sj = ScanJob(mode="single", target_urls_json=json.dumps(["https://explorer.example/"]), status="queued", total_urls=1, operator_confirmed_permission=True)
        session.add(sj)
        session.commit()
        sj_id = sj.id

    done = await run_scan_job(sj_id, client_factory=lambda: SafeHttpClient(transport=httpx.MockTransport(handler), enforce_rate_limit=False))
    assert done.jobs_extracted == 0
    assert done.jobs_rejected >= 5
    diag = json.loads(done.rejection_diagnostics_json or "[]")
    assert len(diag) >= 5

    # Even if an old ScanExtractedJob row exists directly, approve_and_save rejects it cleanly
    with Session(db) as session:
        bad = classify_non_vacancy_candidate(
            title="AI job matching",
            apply_url="https://himalayas.app/jobs/matches",
            company_name="Remote Job Board and Free AI Job Search Tools",
            location="Not specified",
            has_job_signals=False,
        )
        assert bad is not None and bad[0] == "AI_TOOL_PAGE"
        ext = ScanExtractedJob(
            scan_job_id=sj_id, source_url="https://himalayas.app/", page_type="html",
            company_name="Remote Job Board and Free AI Job Search Tools",
            title="AI job matching", location="Not specified", country="IN", work_mode="onsite",
            employment_type="Full-time", apply_url="https://himalayas.app/jobs/matches",
            canonical_apply_url="https://himalayas.app/jobs/matches", dedup_fingerprint="x" * 64,
            review_status="preview",
        )
        session.add(ext)
        session.commit()
        res = approve_and_save_extracted_jobs(session, sj_id)
        assert res["saved"] == 0
        session.refresh(ext)
        assert ext.review_status == "rejected" and ext.rejection_code == "NON_VACANCY"


async def test_manual_gates_revocation_quarantine_rss_and_fts(db, api):
    with Session(db) as session:
        comp = Company(
            name="Acme Corp", country="IN", sector="private", industry="it_software",
            website="https://acme.example/", official_domain="acme.example", website_status="verified",
            company_status="verified", verification_evidence="HTTP 200 match", last_verified_at=now(),
        )
        src = Source(
            name="Acme RSS", kind="rss", url="https://acme.example/jobs.rss", host="acme.example",
            enabled=True, status="approved", permitted_method="rss",
        )
        session.add_all([comp, src])
        session.flush()
        perm = Permission(
            source_id=src.id, collection_allowed=True, reuse_allowed=True, storage_allowed=True,
            republication_allowed=True, evidence_url="https://acme.example/terms", notes="Official RSS feed terms",
            evidence_quality="official_employer", commercial_reuse_allowed=True, attribution_requirements="Direct link",
        )
        session.add(CareerSite(company_id=comp.id, source_id=src.id, url=src.url, host=src.host, enabled=True,
                    page_type="rss_feed", verification_status="verified", employer_relationship="same_domain",
                    last_verified_at=now()))
        session.add(perm)
        job = Job(
            company_id=comp.id, source_id=src.id, title="Backend Python Engineer", location="Bengaluru",
            country="IN", work_mode="remote", employment_type="Full-time", is_fresher=False,
            description="Official RSS job posting", apply_url="https://acme.example/careers/py-1",
            apply_host="acme.example", source_url="https://acme.example/jobs.rss",
            requisition_id="PY-1", qualification="B.Tech", posted_at=now(), deadline=now().date() + timedelta(days=15),
        )
        session.add(job)
        session.commit()

        # Third-party RSS without matching verified employer domain must still fail verification checks
        unverified_rss = Source(
            name="Unverified Board RSS", kind="rss", url="https://thirdparty-board.example/feed", host="thirdparty-board.example",
            enabled=True, status="approved", permitted_method="rss",
        )
        session.add(unverified_rss)
        session.flush()
        session.add(Permission(
            source_id=unverified_rss.id, collection_allowed=True, reuse_allowed=True, storage_allowed=True,
            republication_allowed=True, evidence_url="https://thirdparty-board.example/terms", notes="Aggregator feed",
            evidence_quality="terms_documented",
        ))
        unverified_comp = Company(
            name="Unverified RSS Employer", country="IN", sector="private", company_status="discovered", website_status="unknown",
        )
        session.add(unverified_comp)
        session.flush()
        bad_rss_job = Job(
            company_id=unverified_comp.id, source_id=unverified_rss.id, title="Aggregator Role", location="Bengaluru",
            country="IN", work_mode="onsite", employment_type="Full-time", is_fresher=False,
            description="Aggregator RSS record", apply_url="https://thirdparty-board.example/jobs/9",
            apply_host="thirdparty-board.example", source_url="https://thirdparty-board.example/feed",
        )
        session.add(bad_rss_job)
        session.flush()
        assert "unconfirmed_employer_or_application" in checks(session, bad_rss_job)

        # Verify RSS verification now works for official documented RSS
        def rss_client_handler(req):
            if req.url.path == "/robots.txt":
                return httpx.Response(200, text="User-agent: *\nAllow: /")
            return httpx.Response(
                200,
                headers={"content-type": "text/html"},
                text=(
                    f"Acme Corp Backend Python Engineer Bengaluru PY-1 B.Tech "
                    f"{now().date().isoformat()} {(now().date() + timedelta(days=15)).isoformat()}"
                ),
            )

        assert not checks(session, job)
        res = await review(session, job, SafeHttpClient(transport=httpx.MockTransport(rss_client_handler), enforce_rate_limit=False))
        assert res["state"] == "verified"
        comp_id, src_id, perm_id, job_id = comp.id, src.id, perm.id, job.id

    # Publish via admin API and check FTS & public API
    assert (await api.post(f"{A}/jobs/{job_id}/enqueue", json={})).status_code == 200
    assert (await api.post(f"{A}/jobs/{job_id}/publish", json={})).status_code == 200
    assert (await api.get(f"{P}/jobs?q=Backend")).json()["total"] == 1
    assert (await api.get(f"{P}/jobs/{job_id}")).status_code == 200

    # Quarantine removes from public visibility & search immediately and demotes actively_hiring
    q_res = await api.post(f"{A}/jobs/{job_id}/quarantine", json={"reason": "Audit check"})
    assert q_res.status_code == 200 and q_res.json()["state"] == "quarantined"
    assert (await api.get(f"{P}/jobs?q=Backend")).json()["total"] == 0
    assert (await api.get(f"{P}/jobs/{job_id}")).status_code == 404
    assert (await api.get(f"{A}/companies/{comp_id}")).json()["company_status"] == "verified"

    # Cannot verify or publish a quarantined job
    assert (await api.post(f"{A}/jobs/{job_id}/verify", json={})).status_code == 409

    # Reopen, re-verify, republish, then test Permission revocation hides live job
    assert (await api.post(f"{A}/jobs/{job_id}/reopen", json={})).status_code == 200
    assert (await api.post(f"{A}/jobs/{job_id}/verify", json={})).status_code == 200
    assert (await api.post(f"{A}/jobs/{job_id}/enqueue", json={})).status_code == 200
    assert (await api.post(f"{A}/jobs/{job_id}/publish", json={})).status_code == 200
    assert (await api.get(f"{P}/jobs/{job_id}")).status_code == 200

    rev = await api.post(f"{A}/permissions/{perm_id}/revoke", json={"reason": "License revoked"})
    assert rev.status_code == 200
    assert (await api.get(f"{P}/jobs/{job_id}")).status_code == 404
    assert (await api.get(f"{P}/jobs?q=Backend")).json()["total"] == 0

    # Reject robots.txt as commercial/republication grant on API
    bad_perm = await api.put(
        f"{A}/permissions/{perm_id}",
        json={
            "source_id": src_id, "collection_allowed": True, "reuse_allowed": True,
            "storage_allowed": True, "republication_allowed": True, "commercial_reuse_allowed": True,
            "evidence_url": "https://acme.example/robots.txt", "notes": "robots check",
        },
    )
    assert bad_perm.status_code == 422

    # Cannot verify/publish with corrupted qualification or unknown location
    with Session(db) as session:
        job2 = Job(
            company_id=comp_id, source_id=src_id, title="Broken Draft", location="Not specified",
            country=UNKNOWN_COUNTRY, work_mode="onsite", employment_type="Full-time", is_fresher=False,
            description="Draft missing location", apply_url="https://acme.example/careers/bad-1",
            apply_host="acme.example", qualification="be, iti", state="pending",
        )
        session.add(job2)
        session.commit()
        job2_id = job2.id

    # Filter endpoints work on admin jobs (null/unknown qualification is valid unknown, not corrupted)
    unk_rows = (await api.get(f"{A}/jobs?unknown_location=true")).json()
    inv_rows = (await api.get(f"{A}/jobs?invalid_qualification=true")).json()
    assert unk_rows["total"] == 1 and inv_rows["total"] == 1
    assert inv_rows["items"][0]["id"] == job2_id and inv_rows["items"][0]["quality"]["invalid_qualification"] is True
    # Update perm to clean terms before testing job2 gate (should STILL fail due to location/qualification!)
    await api.put(
        f"{A}/permissions/{perm_id}",
        json={
            "source_id": src_id, "collection_allowed": True, "reuse_allowed": True,
            "storage_allowed": True, "republication_allowed": True, "commercial_reuse_allowed": True,
            "attribution_requirements": "Direct link", "evidence_url": "https://acme.example/terms", "notes": "Restored terms",
        },
    )
    assert (await api.post(f"{A}/sources/{src_id}/toggle", json={"enabled": True})).status_code == 409
    assert (await api.post(f"{A}/permissions/{perm_id}/restore", json={})).status_code == 200
    assert (await api.post(f"{A}/sources/{src_id}/toggle", json={"enabled": True})).status_code == 200
    assert (await api.post(f"{A}/jobs/{job2_id}/verify", json={})).status_code == 409

    # Company quarantine hides company publicly and blocks job approval
    assert (await api.post(f"{A}/companies/{comp_id}/quarantine", json={"reason": "Synthetic check"})).status_code == 200
    assert (await api.get(f"{P}/companies/{comp_id}")).status_code == 404
    assert (await api.post(f"{A}/jobs/{job2_id}/verify", json={})).status_code == 409
    assert (await api.post(f"{A}/companies/{comp_id}/restore", json={"reason": "Verified"})).status_code == 200
    assert (await api.get(f"{P}/companies/{comp_id}")).status_code == 200


def test_idempotent_remediation_and_backup_restore(db, tmp_path):
    # Reconstruct audited precondition records in disposable DB
    with Session(db, expire_on_commit=False) as session:
        comps = {}
        for cid, name, country, cstatus in [
            (1, "Fisher Agencies American Income", "US", "discovered"),
            (2, "Salesfive Consulting GmbH", "GB", "actively_hiring"),
            (3, "K2 Space", "US", "actively_hiring"),
            (4, "Magazine Luiza", "IN", "discovered"),
            (6, "SEIDOR", "IN", "discovered"),
            (53, "Remote Job Board and Free AI Job Search Tools", "IN", "discovered"),
        ]:
            c = Company(id=cid, name=name, sector="private", country=country, company_status=cstatus, website_status="unknown", discovery_source="job_extraction")
            session.add(c)
            comps[cid] = c
        s32 = Source(id=32, name="We Work Remotely", kind="rss", url="https://weworkremotely.com/", host="weworkremotely.com", enabled=True, status="approved", permitted_method="rss")
        s37 = Source(id=37, name="Himalayas", kind="api", url="https://himalayas.app/", host="himalayas.app", enabled=True, status="approved", permitted_method="api")
        s56 = Source(id=56, name="wellfound", kind="official", url="https://www.wellfound.com/", host="www.wellfound.com", enabled=True, status="candidate", permitted_method="manual_only")
        session.add_all([s32, s37, s56])
        session.flush()
        session.add(Permission(source_id=32, collection_allowed=True, reuse_allowed=True, storage_allowed=True, republication_allowed=True, evidence_url="https://weworkremotely.com/robots.txt", notes="robots only"))
        session.add(Permission(source_id=37, collection_allowed=True, reuse_allowed=True, storage_allowed=True, republication_allowed=True, evidence_url="https://himalayas.app/robots.txt", notes="robots only"))

        session.add(Job(id=1, company_id=1, source_id=37, title="Entry Level Leadership", location="United States", country="US", work_mode="remote", employment_type="Full-time", is_fresher=True, description="Must be great at skills", apply_url="https://himalayas.app/jobs/1", apply_host="himalayas.app", qualification="iti, be", state="verified"))
        session.add(Job(id=3, company_id=2, source_id=37, title="Salesforce Consultant", location="Germany, United Kingdom", country="GB", work_mode="remote", employment_type="Full-time", is_fresher=False, description="Opportunities available", apply_url="https://himalayas.app/jobs/3", apply_host="himalayas.app", qualification="be, iti", state="published", published_at=now()))
        session.add(Job(id=4, company_id=3, source_id=37, title="Principal Engineer", location="United States", country="US", work_mode="onsite", employment_type="Full-time", is_fresher=False, description="Master's degree required to be successful", apply_url="https://himalayas.app/jobs/4", apply_host="himalayas.app", qualification="be, iti", state="published", published_at=now()))
        session.add(Job(id=5, company_id=4, source_id=37, title="Engenheiro de Dados", location="Brazil", country="IN", work_mode="onsite", employment_type="Full-time", is_fresher=False, description="Work in Brazil", apply_url="https://himalayas.app/jobs/5", apply_host="himalayas.app", qualification="be", state="pending"))
        session.add(Job(id=8, company_id=6, source_id=37, title="Business Analyst", location="France", country="IN", work_mode="onsite", employment_type="Full-time", is_fresher=False, description="Bachelor's degree required", apply_url="https://himalayas.app/jobs/8", apply_host="himalayas.app", qualification="iti", state="pending"))
        session.add(Job(id=16, company_id=2, source_id=32, title="US ONLY! REMOTE- Customer Support", location="Remote", country="IN", work_mode="remote", employment_type="Full-time", is_fresher=False, description="Work remotely", apply_url="https://weworkremotely.com/jobs/16", apply_host="weworkremotely.com", qualification="be, iti", state="pending"))
        for jid, t, u in [(60, "AI job matching", "https://himalayas.app/jobs/matches"), (61, "AI training jobs", "https://himalayas.app/jobs/ai-training"), (62, "Top remote job categories", "https://himalayas.app/remote-work-statistics/jobs/categories"), (63, "Top remote job skills", "https://himalayas.app/remote-work-statistics/jobs/skills"), (64, "Top countries for remote jobs", "https://himalayas.app/remote-work-statistics/jobs/countries")]:
            session.add(Job(id=jid, company_id=53, source_id=37, title=t, location="Not specified", country="IN", work_mode="onsite", employment_type="Full-time", is_fresher=False, description="Nav page", apply_url=u, apply_host="himalayas.app", state="pending"))
        session.commit()

        first = apply_phase31b_remediation(session)
        assert first["jobs_quarantined"] == 3 and first["jobs_rejected"] == 5
        assert first["companies_quarantined"] == 1 and first["companies_hiring_demoted"] == 2
        assert first["sources_governed"] == 3 and first["permissions_revoked_or_classified"] == 2
        assert session.get(Job, 5).country == "BR" and session.get(Job, 8).country == "FR"
        assert session.get(Job, 16).country == "US"
        assert session.get(Job, 1).qualification is None
        assert session.get(Job, 4).qualification == "Postgraduate"
        assert session.get(Job, 8).qualification == "Graduate"
        assert session.get(Company, 53).company_status == "quarantined"
        assert session.get(Company, 2).company_status == "discovered"

        # Second run must be completely idempotent
        second = apply_phase31b_remediation(session)
        assert all(v == 0 for v in second.values()), second

        # Verify audit events written cleanly for quarantine & permission revocation
        audit_subjects = {ev.subject for ev in session.scalars(select(ReviewEvent)).all()}
        assert {"job", "company", "source"}.issubset(audit_subjects)

        # Backup & restore integrity check
        backup_file = create_backup(database.db_path)
        assert backup_file.is_file()
        with sqlite3.connect(backup_file.as_uri() + "?mode=ro", uri=True) as bak:
            assert bak.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            assert not bak.execute("PRAGMA foreign_key_check").fetchall()
            assert bak.execute("SELECT count(*) FROM jobs WHERE state='quarantined'").fetchone()[0] == 3
            assert bak.execute("SELECT (SELECT count(*) FROM job_fts) = (SELECT count(*) FROM jobs)").fetchone()[0]


def test_migration_compatibility_c0326_to_f3b19(tmp_path, monkeypatch):
    """Verify upgrading existing c0326 data through f3b19c4d2e10 preserves rows, FTS triggers, and reversible downgrade."""
    path = tmp_path / "mig_compat.sqlite3"
    engine = database.make_engine(path)
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "db_path", path)
    cfg = Config("alembic.ini")
    command.upgrade(cfg, "c0326b7d3aa1")

    with engine.begin() as conn:
        conn.execute(text(
            "INSERT INTO companies (id, name, sector, country, description, industry, is_mnc, company_status, website_status, verification_confidence, created_at, updated_at) "
            "VALUES (10, 'Legacy Corp', 'private', 'IN', '', 'other', 0, 'discovered', 'unknown', 0.0, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
        ))
        conn.execute(text(
            "INSERT INTO sources (id, name, kind, url, host, enabled, priority, scan_frequency_minutes, status, created_at) "
            "VALUES (10, 'Legacy Feed', 'rss', 'https://legacy.example/rss', 'legacy.example', 0, 100, 1440, 'candidate', CURRENT_TIMESTAMP)"
        ))
        conn.execute(text(
            "INSERT INTO jobs (id, company_id, source_id, title, location, country, work_mode, employment_type, is_fresher, description, apply_url, apply_host, state, created_at) "
            "VALUES (10, 10, 10, 'Legacy Engineer', 'Mumbai', 'IN', 'onsite', 'Full-time', 0, 'Existing pre-upgrade row', 'https://legacy.example/jobs/10', 'legacy.example', 'pending', CURRENT_TIMESTAMP)"
        ))

    command.upgrade(cfg, "f3b19c4d2e10")

    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM jobs")).scalar() == 1
        assert conn.execute(text("SELECT count(*) FROM job_fts")).scalar() == 1
        triggers = {r[0] for r in conn.execute(text("SELECT name FROM sqlite_master WHERE type='trigger'")).fetchall()}
        assert {"jobs_fts_add", "jobs_fts_change", "jobs_fts_remove", "companies_fts_change"}.issubset(triggers)

    command.downgrade(cfg, "c0326b7d3aa1")
    command.upgrade(cfg, "f3b19c4d2e10")
    command.upgrade(cfg, "head")
    command.check(cfg)
    engine.dispose()

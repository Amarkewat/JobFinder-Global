"""No external requests or workspace records. Exercise grants, queue and visibility together."""
from datetime import timedelta

import httpx
import pytest
from sqlalchemy import select, func

from backend.app.automation import local
from backend.app.automation.feeds import enroll
from backend.app.database import open_session, now
from backend.app.government.engine import drain, expire_at, submit
from backend.app.government.feeds import read_rss
from backend.app.government.parser import parse
from backend.app.government.registry import (candidates, install, PIB, PIB_RSS, PIB_FEEDS, TAX, TAX_TARGET,
                                              TAX_CANONICAL, TAX_ROBOTS, TAX_POLICY, REGIONS, ROBOTS_HANDOFFS)
from backend.app.models import AppSettings, Block, GovernmentReview, Job, Permission, Source, LocalSchedule, ScanJob
from backend.app.net import SafeHttpClient, SSRFBlockedError
from backend.app.safety import website
from test_government import ADMIN, BASE, sample, setup, day
from test_members import signup, P
from test_phase31f import api


async def test_candidates_are_inert_and_repeatable(api):
    directory = list(candidates())
    assert len(directory) == len({website(row[1]) for row in directory}) >= 500
    assert len(REGIONS) == 36
    assert len([row for row in directory if row[0].startswith("RRB ")]) == 21
    with open_session() as db:
        install(db)
        install(db,reviewed_pib=True)
        assert not db.scalar(select(Source).where(Source.url == PIB)).permission
        assert not db.scalar(select(LocalSchedule.source_id))
        assert db.scalar(select(func.count(Source.id))) == len(directory)
        db.commit()
    stats = (await api.get(ADMIN)).json()
    assert stats["registry"] == len(directory) and not stats["indian_automated"]
    assert len(stats["coverage"]) == 36 and not sum(x["listings"] for x in stats["coverage"])


async def test_domain_impact_retains_all_other_blocks_and_freshness(api):
    with open_session() as db:
        src = setup(db)
        submit(db, src, sample())
        drain(db)
        db.add_all([Block(host="cbes.goa.gov.in", reason="Application review"),
                    Block(host="goa.gov.in", reason="Parent review")])
        db.commit()
    path = ADMIN+"/block-impact"
    assert (await api.get(path,headers={"x-forwarded-for":"192.0.2.12"})).status_code == 403
    impact = (await api.get(path)).json()
    assert impact["visible"] == 0 and impact["hidden"] == 1
    assert len(impact["domains"]) == 2 and all(x["matched"] == 1 and x["hidden"] == 0 for x in impact["domains"])
    assert impact["domains"][0]["sources"][0]["grant"]["display"]
    with open_session() as db:
        assert db.scalar(select(func.count(Block.id))) == 2
        db.delete(db.scalar(select(Block).where(Block.host=="goa.gov.in")))
        db.commit()
    assert (await api.get(path)).json()["domains"][0]["hidden"] == 1
    with open_session() as db:
        db.scalar(select(Job)).expires_at = now() - timedelta(minutes=1)
        db.commit()
    assert (await api.get(path)).json()["hidden"] == 0


async def test_district_alert_and_counts_follow_revocation(api, monkeypatch):
    # This isolated account has a separate rate-limit window from the other member suites.
    from collections import deque
    monkeypatch.setattr("backend.app.routers.members._attempts", deque())
    await signup(api)
    with open_session() as db:
        src = setup(db)
        doc = sample(district="North Goa")
        doc.posts[1].name = doc.posts[0].name.lower()
        doc.posts[1].department = "Another office"
        submit(db,src,doc)
        drain(db)
        db.commit()
    summary = (await api.get(BASE+"/government?country=IN")).json()
    assert summary["districts"] == {"North Goa":1}
    assert summary["counts"]["posts"] == 2 and summary["counts"]["unique_posts"] == 1
    assert summary["counts"]["organizations"] == 1 and summary["counts"]["vacancies"] == 6
    for district,n in [("North Goa",1),("South Goa",0)]:
        assert (await api.get(BASE+"/jobs",params={"district":district})).json()["total"] == n
        assert (await api.put(P+"/profile", json=dict(notify=True,government_alerts=True,alert_district=district))).is_success
        assert len((await api.get(P+"/me")).json()["alerts"]) == n
    await api.put(P+"/profile",json=dict(notify=True,government_alerts=True))
    assert (await api.get(P+"/me")).json()["alerts"]
    with open_session() as db:
        db.scalar(select(Job)).source.permission.revoked_at=now()
        db.commit()
    assert not (await api.get(P+"/me")).json()["alerts"]
    assert not (await api.get(BASE+"/government")).json()["districts"]


async def test_press_bulletin_unknown_count_and_close_time(api):
    with open_session() as db:
        install(db,reviewed_pib=True)
        db.get(AppSettings,1).local_automation="running"
        src=db.scalar(select(Source).where(Source.url==PIB))
        doc=sample(posts=[],state=None,issuer="Union Public Service Commission",tags=["upsc","central"],
                   website="https://upsc.gov.in/",application="https://upsconline.nic.in/",
                   pdf=PIB+"PressReleasePage.aspx?PRID=123456&lang=1&reg=48",closes_ist="18:00",
                   field_evidence={"title":"p1"})
        assert expire_at(doc).hour == 12 and expire_at(doc).minute == 30
        with pytest.raises(ValueError):
            submit(db,src,doc.model_copy(update={"pdf":doc.pdf+"&redirect=evil"}))
        submit(db,src,doc)
        drain(db)
        db.commit()
    counts = (await api.get(BASE+"/government")).json()["counts"]
    assert counts["notices"]==counts["undisclosed"]==1 and not counts.get("vacancies")
    item=(await api.get(BASE+"/jobs?recruitment=upsc")).json()["items"][0]
    assert not item["vacancy_count"] and "field_evidence" not in item["recruitment"]
    assert not (await api.get(BASE+"/jobs?recruitment=upsc&scope=public")).json()["total"]


def test_ocr_labels_provenance_dates_and_amendments():
    doc=parse("""जाहिरात क्र. १२/२०२६
जाहिरात दिनांक: १२ डिसेंबर २०२६
अर्ज शुल्क: ५००
अंतिम तारीख: ०५ जानेवारी २०२७
जिल्हा: पुणे
अधिकृत जाहिरात: https://example.org/notice.pdf
अर्ज करण्याची लिंक: https://example.org/apply
\f
पदाचे नाव: नमुना
पदांची संख्या: १०
आरक्षण: खुला-७, SC-३
वय मर्यादा: १८ ते ३५
शैक्षणिक पात्रता: पदव्युत्तर
वेतनश्रेणी: स्तर ५""")
    post=doc["posts"][0]
    assert doc["advertisement"]=="12/2026" and doc["posted"]=="2026-12-12" and doc["deadline"]=="2027-01-05"
    assert doc["total"]==10 and doc["fees"]=="500" and post["categories"]=={"खुला":7,"SC":3}
    assert post["max_age"]==35 and post["qualifications"]==["Postgraduate"] and post["pay"]=="स्तर 5"
    assert doc["field_evidence"]["posts.0.name"].startswith("p2") and doc["field_evidence"]["deadline"].startswith("p1")
    assert doc["application"].endswith("/apply") and doc["pdf"].endswith(".pdf")
    update=parse("तिथि में विस्तार\nअंतिम तिथि: १५ जनवरी २०२७\nनई अंतिम तिथि: २२ जनवरी २०२७")
    assert update["action"]=="extension" and update["deadline"]=="2027-01-22"
    assert parse("विज्ञापन निरस्त")["action"]=="cancelled"
    assert parse("Corrigendum\nLast date: 31st February, 2027")["deadline"] is None


async def test_precise_redirect_only_no_headers_no_extra_hop(api):
    seen=[]
    def reply(req):
        seen.append(str(req.url))
        if str(req.url)==TAX_ROBOTS:
            return httpx.Response(302,headers={"Location":TAX_TARGET})
        return httpx.Response(200,text="User-agent: *\nAllow: /")
    def client(handler=reply):
        return SafeHttpClient(transport=httpx.MockTransport(handler),
                              redirect_edges=frozenset({(TAX_ROBOTS,TAX_TARGET)}))
    assert (await client().check_robots(TAX)).allowed
    assert seen == [TAX_ROBOTS,TAX_TARGET]
    with pytest.raises(SSRFBlockedError):
        await SafeHttpClient(transport=httpx.MockTransport(reply)).check_robots(TAX)
    with pytest.raises(SSRFBlockedError):
        await client().fetch(TAX_ROBOTS,extra_headers={"X-Private":"fixture"})
    for dest in (TAX_TARGET+"?next=a","https://127.0.0.1/robots.txt", TAX_TARGET):
        def redirect(req):
            return httpx.Response(302,headers={"Location":dest})
        with pytest.raises(SSRFBlockedError):
            await client(redirect).check_robots(TAX)
    def denied(req):
        assert str(req.url)==TAX_CANONICAL
        return httpx.Response(403)
    with pytest.raises(PermissionError):
        await local.fetch_page(TAX,2,client(denied),set())


@pytest.mark.parametrize("endpoint,evidence", [(PIB_RSS,PIB_FEEDS),(TAX,TAX_POLICY)])
async def test_authorized_schedule_redirect_fts_amendment_and_public_isolation(api,endpoint,evidence):
    with open_session() as db:
        install(db)
        src=db.scalar(select(Source).where(Source.url==endpoint))
        src.permission=Permission(evidence_url=evidence,collection_allowed=True,storage_allowed=True,
            reuse_allowed=True,local_display_allowed=True,robots_status="allowed",notes="Only isolated tests",
            evidence_quality="terms_documented",rss_available=True,attribution_requirements="Fixture")
        src.enabled,src.status,src.permitted_method=True,"approved","rss"
        db.flush()
        enroll(db,src)
        db.get(AppSettings,1).local_automation="running"
        db.commit()
    origin,target,canonical=ROBOTS_HANDOFFS[endpoint]
    is_pib=endpoint==PIB_RSS
    prefix="UPSC " if is_pib else ""
    issuer="Union Public Service Commission" if is_pib else "Income Tax Department"
    application="https://upsconline.nic.in/" if is_pib else "https://www.incometaxindia.gov.in/recruitment/form"
    link=PIB+"PressReleasePage.aspx?PRID=654321&amp;lang=1&amp;reg=48" if is_pib else "https://www.incometaxindia.gov.in/recruitment/fixture.pdf"
    title=prefix+"Recruitment for Nimbus"
    def respond(req):
        url=str(req.url)
        if url==origin:
            return httpx.Response(301,headers={"Location":target})
        if url in (target,canonical):
            return httpx.Response(200,text="User-agent: *\nAllow: /")
        assert url==endpoint
        body=f"""<rss version="2.0"><channel><title>Fixture</title><item><title>{title}</title><link>{link}</link>
        <description><![CDATA[Department: {issuer}
Advertisement No. MOCK-12
Dated: {day(-1)}
Opening date: {day(-1)}
Last date: {day(6)}
Apply online: {application}
Post name: Nimbus
Vacancies: 4
Qualification: Diploma]]></description></item></channel></rss>"""
        return httpx.Response(200,text=body,headers={"content-type":"application/rss+xml"})
    def factory():
        return SafeHttpClient(transport=httpx.MockTransport(respond),max_requests=4,
                              redirect_edges=frozenset({(origin,target)}))
    async def run_fixture():
        with open_session() as db:
            task=local.claim(db)
        await local.run(*task,client_factory=factory)
        with open_session() as db:
            scan=db.get(ScanJob,task[1])
            assert scan.status=="completed",scan.notes
            assert not local.claim(db)
            item=db.get(LocalSchedule,task[0])
            item.next_run_at=item.blocked_until=now()-timedelta(days=1)
            db.get(Source,task[0]).last_scanned_at=now()-timedelta(days=2)
            db.commit()
            return scan.jobs_duplicates
    assert await run_fixture()==0
    assert (await api.get(BASE+"/jobs?q=Nimbus&category=government")).json()["total"]==1
    assert (await api.get(BASE+"/home")).json()["counts"]["government"]==1
    assert not (await api.get(BASE+"/public-export/jobs?q=Nimbus")).json()["total"]
    assert await run_fixture()==1
    title="Cancellation of recruitment "+prefix+"Nimbus"
    await run_fixture()
    assert not (await api.get(BASE+"/jobs?q=Nimbus")).json()["total"]
    with open_session() as db:
        assert db.scalar(select(GovernmentReview).order_by(GovernmentReview.id.desc())).stage=="cancelled"


def test_reject_unrelated_and_unsafe_xml():
    assert read_rss(b'<rss version="2.0"><channel><item><title>General news</title></item></channel></rss>',PIB_RSS)==[]
    with pytest.raises(ValueError):
        read_rss(b'<!DOCTYPE data><rss/>')


async def test_ssb_official_board_multiple_advertisements_and_no_fabricated_counts(api):
    from backend.app.government.registry import SSB, SSB_APPLICATION
    with open_session() as db:
        install(db, reviewed_ssb=True)
        db.get(AppSettings,1).local_automation="running"
        src = db.scalar(select(Source).where(Source.url==SSB))
        assert src.enabled and not src.permission.collection_allowed
        doc = sample(issuer="Sashastra Seema Bal",state=None,website="https://recruitment.ssb.gov.in/",
                     tags=["central"],advertisement="1/SSB/FIXTURE-1",pdf=SSB,application=SSB_APPLICATION,
                     posts=[dict(name="Fixture post")])
        with pytest.raises(ValueError):
            submit(db,src,doc.model_copy(update={"application":SSB_APPLICATION+"?to=another"}))
        submit(db,src,doc)
        submit(db,src,doc.model_copy(update={"advertisement":"2/SSB/FIXTURE-2", "title":"Second test"}))
        drain(db)
        db.commit()
    result=(await api.get(BASE+"/government?country=IN")).json()
    assert result["counts"]["central"]==result["counts"]["undisclosed"]==2
    assert not result["states"] and result["counts"]["unique_posts"]==1
    assert not (await api.get(BASE+"/government?scope=public")).json()["counts"]


def test_fragmented_advertisement_heading_and_deadline():
    data = parse("ADVERTISEMENT NO.\nOnline applications\nADVERTISEMENT NO.9 OF YEAR 2026\n"
                 "Last date for submitting the\n04/01/2027.")
    assert data["advertisement"] == "9 OF YEAR 2026"
    assert data["deadline"] == "2027-01-04" and not data["posted"]
    assert data["field_evidence"]["advertisement"] == "p1 · line 3"
    assert data["field_evidence"]["deadline"] == "p1 · line 4"


def test_scanned_split_month_is_not_a_license_to_join_numbers():
    assert parse("अंतिम तिथि: १४/० १/२०२७")["deadline"] == "2027-01-14"
    assert parse("अंतिम तिथि: १४/१ ६/२०२७")["deadline"] is None
    assert parse("पद का नाम: नमूना\nआयु सीमा: १८ A ३०")["posts"][0]["max_age"] is None

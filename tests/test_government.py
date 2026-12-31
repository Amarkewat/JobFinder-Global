"""Only isolated, synthetic recruitment inputs. No contact with live issuers."""
from datetime import datetime, timedelta
import httpx
import pytest
from sqlalchemy import select, func
from test_phase31f import api

from backend.app.automation import local
from backend.app.automation.feeds import enroll
from backend.app.database import now, open_session
from backend.app.extraction.dedup import infer_company_sector
from backend.app.government.engine import IST, Notice, PROFILES, drain, submit
from backend.app.government.parser import parse
from backend.app.government.registry import GOA, TAX, TAX_POLICY, REGIONS, install
from backend.app.models import AppSettings, GovernmentNotice, GovernmentReview, Job, Permission, ScanJob, Source
from backend.app.net import SafeHttpClient

BASE = "/api/v1"
ADMIN = BASE + "/admin/government"


def day(delta):
    return (now().date() + timedelta(days=delta)).isoformat()


def sample(**values):
    data = dict(title="Isolated recruitment fixture", advertisement="TEST-100/2026", country="IN",
                state="Goa", issuer=PROFILES[GOA][0], website=PROFILES[GOA][4], tags=["state", "teaching"],
                posted=day(-2), deadline=day(2), application="https://cbes.goa.gov.in/advertisement",
                pdf="https://gssc.goa.gov.in/docs/recruitment/fixture.pdf", evidence="Fixture for tests only",
                posts=[dict(name="Fixture Librarian", vacancies=2, min_age=18, max_age=30,
                            qualifications=["Graduate"], categories={"UR":2}),
                       dict(name="Fixture Clerk", vacancies=4, min_age=32, max_age=45, qualifications=["Diploma"])])
    return Notice.model_validate(data | values)


def setup(db):
    install(db)
    db.get(AppSettings,1).local_automation="running"
    return db.scalar(select(Source).where(Source.url == GOA))


async def test_local_lifecycle_and_isolation(api):
    with open_session() as db:
        src = setup(db)
        install(db)
        assert len(REGIONS) == 36
        assert not src.permission.collection_allowed
        assert not db.scalar(select(Source.id).where(Source.enabled, Source.url != GOA))
        key=src.id
        db.commit()
    payload = dict(verified=True, source_id=key, notice=sample().model_dump(mode="json"))
    res = await api.post(ADMIN+"/entry",json=payload)
    assert res.status_code == 200, res.text
    with open_session() as db:
        src=db.get(Source,key)
        cfg=db.get(AppSettings,1)
        cfg.emergency_stop=True
        drain(db)
        assert db.scalar(select(Job.id)) is None
        cfg.emergency_stop=False
        submit(db,src,sample())
        drain(db)
        assert db.scalar(select(GovernmentReview.id).where(GovernmentReview.stage=="duplicate"))
        job=db.scalar(select(Job))
        assert job.vacancy_count == 6 and job.apply_url == sample().application
        job_id=job.id
        db.commit()
    assert (await api.get(BASE+"/home")).json()["counts"]["government"]==1
    for filters, expected in [("eligible_in=IN",1),("country=IN&state=Maharashtra",0),("state=Goa",1),
        ("age=30&qualification=Graduate",1),("age=45&qualification=Graduate",0),("age=31",0),("age=18",1),
        ("recruitment=teaching",1),("age=45&qualification=Diploma",1),("q=Librarian",1),("scope=public",0)]:
        r=await api.get(BASE+"/jobs?category=government&"+filters)
        assert r.json()["total"]==expected,(filters,r.text[:120])
    assert (await api.get(BASE+f"/jobs/{job_id}")).json()["recruitment"]["total"]==6
    assert (await api.get(BASE+"/public-export/jobs")).json()["total"]==0
    assert (await api.get(BASE+f"/public-export/jobs/{job_id}")).status_code==404
    assert not (await api.get(BASE+"/government?scope=public")).json()["counts"]
    company_id = (await api.get(BASE+f"/jobs/{job_id}")).json()["company_id"]
    assert (await api.get(BASE+f"/companies/{company_id}?scope=public")).status_code==404
    assert (await api.get(BASE+"/companies?q=Goa&scope=public")).json()["total"]==0
    forwarded={"x-forwarded-for":"203.0.113.40"}
    assert not (await api.get(BASE+"/government",headers=forwarded)).json()["counts"]
    assert (await api.get(ADMIN,headers=forwarded)).status_code==403
    with open_session() as db:
        src=db.get(Source,key)
        submit(db,src,sample(action="extension",deadline=day(5)))
        drain(db)
        assert db.get(Job,job_id).deadline.isoformat()==day(5)
        submit(db,src,sample(action="corrigendum",deadline=day(5),title="Corrected fixture"))
        drain(db)
        assert db.get(Job,job_id).title=="Corrected fixture"
        submit(db,src,sample(action="cancelled"))
        drain(db)
        db.commit()
    assert (await api.get(BASE+f"/jobs/{job_id}")).status_code==404
    assert not (await api.get(BASE+"/government")).json()["counts"]


async def test_rights_duplicate_and_expiry(api):
    with open_session() as db:
        src=setup(db)
        for kwargs in (dict(application="https://unrelated.example/apply"),dict(issuer="Private fixture"),
                       dict(pdf="https://gssc.goa.gov.in/docs/recruitment/../escape.pdf")):
            with pytest.raises(ValueError):
                submit(db,src,sample(**kwargs))
        submit(db,src,sample())
        drain(db)
        submit(db,src,sample(title="Changed PDF",document_hash="a"*64))
        submit(db,src,sample(advertisement="TEST-200",pdf=sample().pdf.replace("fixture","expired"),deadline=day(-1)))
        drain(db)
        assert db.scalar(select(func.count(GovernmentReview.id)).where(GovernmentReview.stage=="review"))==2
        src.permission.local_display_allowed=False
        db.commit()
    assert (await api.get(BASE+"/jobs")).json()["total"]==0
    with open_session() as db:
        db.scalar(select(Source).where(Source.url==GOA)).permission.local_display_allowed=True
        db.scalar(select(Job)).expires_at=now()-timedelta(seconds=1)
        local.expire(db)
        db.commit()
    assert (await api.get(BASE+"/jobs")).json()["total"]==0


async def test_tax_rss_scheduled_mh(api):
    with open_session() as db:
        install(db)
        src = db.scalar(select(Source).where(Source.url == TAX))
        src.permission=Permission(evidence_url=TAX_POLICY, collection_allowed=True, storage_allowed=True,
          reuse_allowed=True, local_display_allowed=True, robots_status="allowed", notes="Isolated feed rights",
          evidence_quality="terms_documented", rss_available=True, attribution_requirements="Test only")
        src.enabled,src.status,src.permitted_method=True,"approved","rss"
        db.flush()
        enroll(db,src)
        db.get(AppSettings,1).local_automation="running"
        db.commit()
    def respond(req):
        if req.url.path=="/robots.txt":
            return httpx.Response(200,text="User-agent: *\nAllow: /")
        assert str(req.url)==TAX
        body=f"""<rss version="2.0"><channel><title>Fixture</title><item><title>Example analyst</title>
        <description><![CDATA[Department: Income Tax Department
Advertisement No. T-12/2026
Dated: {day(-1)}
Last date: {day(5)}
State: Maharashtra
Official notification: https://www.incometaxindia.gov.in/recruitment/test.pdf
Apply online: https://www.incometaxindia.gov.in/recruitment/test
Post name: Example analyst
Vacancies: 7
Qualification: Diploma
Age limit: 18-32]]></description></item></channel></rss>"""
        return httpx.Response(200,text=body,headers={"content-type":"application/rss+xml"})
    with open_session() as db:
        task=local.claim(db)
    await local.run(*task,client_factory=lambda:SafeHttpClient(transport=httpx.MockTransport(respond)))
    with open_session() as db:
        scan=db.get(ScanJob,task[1])
        assert scan.status=="completed" and scan.jobs_saved==1,scan.notes
        assert not local.claim(db)
    assert (await api.get(BASE+"/jobs?category=government&eligible_in=IN&state=Maharashtra")).json()["total"]==1
    assert (await api.get(BASE+"/government")).json()["states"]=={"Maharashtra":1}
    assert (await api.get(BASE+"/home")).json()["counts"]["government"]==1
    assert (await api.get(BASE+"/public-export/jobs")).json()["total"]==0


def test_multilingual_and_ownership():
    assert infer_company_sector(apply_url="https://www.ncs.gov.in/")!="government"
    for text in ["पदाचे नाव: शिक्षक\nपदसंख्या: १०\nवयोमर्यादा: १८ ते ३०\nअंतिम दिनांक: २५/०१/२०२७",
                 "पद का नाम: शिक्षक\nकुल पद: १०\nआयु सीमा: १८ से ३०\nअंतिम तिथि: २५/०१/२०२७"]:
        doc=parse(text)
        assert doc["deadline"]=="2027-01-25" and doc["posted"] is None
        assert doc["posts"][0]["vacancies"]==10 and doc["posts"][0]["max_age"]==30
    assert parse("भरती रद्द")["action"]=="cancelled"
    assert parse("Corrigendum")["action"]=="corrigendum"
    assert parse("Extension of last date")["action"]=="extension"


async def test_inbox_no_trust_and_no_duplicates(api,monkeypatch):
    import os
    from backend.app.government import inbox
    with open_session() as db:
        setup(db)
        db.commit()
    path=inbox.directory()
    path.mkdir(parents=True)
    doc=path/"fixture.pdf"
    def place(content):
        doc.write_bytes(content)
        os.utime(doc,(1,1))
    def fixture(blob,ocr):
        return {"text":"Advertisement No. 12/2026\nPost Name: Fixture\nVacancies: 3","weak_pages":[]}
    monkeypatch.setattr(inbox,"extract_pdf",fixture)
    monkeypatch.setattr(inbox,"_seen",{})
    place(b"fixture")
    await inbox.scan()
    inbox._seen.clear()
    await inbox.scan()
    place(b"version two")
    await inbox.scan()
    with open_session() as db:
        events=db.scalars(select(GovernmentReview).order_by(GovernmentReview.id)).all()
        assert len(events)==2 and all(e.stage=="review" for e in events)
        assert "Changed" in events[-1].reason
        assert db.scalar(select(Job.id)) is None
    assert (await api.post(ADMIN+"/preview",content=b"invalid",headers={"Content-Type":"application/octet-stream"})).status_code==422


def test_industry_is_not_employer_ownership():
    from backend.app.discovery.importer import normalize_company_row
    row={"name":"Isolated fixture","country":"IN","sector":"private","industry":"government outsourcing"}
    assert normalize_company_row(row,{})["sector"]=="private"
    assert normalize_company_row(row | {"sector":"PSU"},{})["sector"]=="government"


async def test_duplicate_document_changed_and_gate(api):
    from backend.app.models import Block
    with open_session() as db:
        src=setup(db)
        original=sample(document_hash="a"*64)
        submit(db,src,original)
        drain(db)
        submit(db,src,original.model_copy(update={"advertisement":"OTHER-123"}))
        # The queue opens at midnight in India, which can be a day ahead of UTC.
        tomorrow = datetime.now(IST).date() + timedelta(days=1)
        submit(db,src,sample(start=tomorrow,deadline=day(5),advertisement="NEXT-123",
                             pdf="https://gssc.goa.gov.in/docs/recruitment/second.pdf"))
        drain(db)
        assert db.scalar(select(GovernmentReview).where(GovernmentReview.stage=="queued")).due>now()
        assert db.scalar(select(GovernmentReview.stage).where(GovernmentReview.stage=="review"))
        db.add(Block(host="cbes.goa.gov.in",reason="Isolated test"))
        db.commit()
    assert (await api.get(BASE+"/jobs?category=government")).json()["total"]==0
    assert (await api.get(BASE+"/home")).json()["counts"].get("government",0)==0


async def test_pdf_preview_isolated(api):
    from pypdf import PdfWriter
    from pypdf.generic import NameObject,DictionaryObject,DecodedStreamObject
    from io import BytesIO
    writer=PdfWriter()
    page=writer.add_blank_page(width=500,height=500)
    font=DictionaryObject({NameObject("/Type"):NameObject("/Font"), NameObject("/Subtype"):NameObject("/Type1"),
                           NameObject("/BaseFont"):NameObject("/Helvetica")})
    page[NameObject("/Resources")]=DictionaryObject({NameObject("/Font"):DictionaryObject({NameObject("/F"):font})})
    stream=DecodedStreamObject()
    stream.set_data(b"BT /F 12 Tf 20 400 Td (Advertisement No. TEST-321) Tj 0 -20 Td (Post Name: Fixture Post) Tj 0 -20 Td (Vacancies: 12) Tj ET")
    page[NameObject("/Contents")]=writer._add_object(stream)
    data=BytesIO()
    writer.write(data)
    res=await api.post(ADMIN+"/preview",content=data.getvalue(),headers={"Content-Type":"application/octet-stream"})
    assert res.status_code==200,res.text
    assert res.json()["notice"]["posts"][0]["vacancies"]==12
    assert not res.json()["notice"]["deadline"]
    assert (await api.get(BASE+"/jobs")).json()["total"]==0

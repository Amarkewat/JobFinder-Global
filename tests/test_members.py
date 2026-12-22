"""Disposable account, content, sandbox and isolation checks."""
from datetime import timedelta
from io import BytesIO
from secrets import token_urlsafe
from zipfile import ZipFile
import xml.etree.ElementTree as ET

from sqlalchemy import select
from backend.app.database import now, open_session
from backend.app.models import Member, MemberSession, SandboxOrder, SupportCase
from backend.app.routers.members import COOKIE
from test_phase31f import api

P = '/api/v1/member'


async def signup(api, name="reader"):
    data = dict(email=name+"@example.org",passphrase=token_urlsafe(20))
    r = await api.post(P+'/auth/register',json=data)
    assert r.status_code == 200 and 'HttpOnly' in r.headers['set-cookie'] and 'SameSite=strict' in r.headers['set-cookie']
    with open_session() as db:
        assert db.scalar(select(Member).where(Member.email == data['email'])).verifier != data['passphrase']
        assert not db.scalar(select(MemberSession).where(MemberSession.digest == api.cookies[COOKIE]))
    return data


async def test_session_profile_and_erasure(api):
    assert (await api.get(P+'/me')).status_code == 401
    credentials = await signup(api)
    assert (await api.get(P+'/office')).status_code == 403
    assert (await api.get(P+'/me',headers={"x-forwarded-for":"198.51.100.3"})).status_code == 403
    assert (await api.put(P+'/profile',json={"operator":True})).status_code == 422
    assert (await api.put(P+'/profile',json={"skills":"Isolated C++ & SQL", "name":"Example"})).is_success
    doc = (await api.get(P+'/resume.docx')).content
    body = ET.fromstring(ZipFile(BytesIO(doc)).read("word/document.xml"))
    assert "C++ & SQL" in "".join(body.itertext())
    assert (await api.post(P+'/support',json={"subject":"Help","message":"Isolated test"})).is_success
    assert (await api.post(P+'/logout',json={})).is_success
    assert (await api.get(P+'/me')).status_code == 401
    await signup(api,'guest')
    assert not (await api.get(P+'/me')).json()['cases']
    assert (await api.post(P+'/auth/login',json=credentials)).is_success
    assert len((await api.get(P+'/me')).json()['cases']) == 1
    assert (await api.post(P+'/erase',json=credentials)).is_success
    assert (await api.get(P+'/me')).status_code == 401
    with open_session() as db:
        assert not db.scalar(select(SupportCase))


async def test_quota_trial_expiry_and_refund(api,monkeypatch):
    monkeypatch.setenv("JOBFINDER_LIMIT_FREE","1")
    credentials = await signup(api)
    await api.put(P+'/profile',json={"skills":"python"})
    query = dict(role="Analyst",description="Python analysis automation")
    assert (await api.post(P+'/analysis',json=query)).json()["matched"] == ["python"]
    assert (await api.post(P+'/analysis',json=query)).status_code == 429
    assert (await api.post(P+'/trial',json={})).json()["plan"] == "premium"
    with open_session() as db:
        user = db.scalar(select(Member))
        assert user.until-user.trial_at == timedelta(hours=24)
        user.until=now()-timedelta(minutes=1)
        db.commit()
    assert (await api.post(P+'/trial',json={})).status_code == 409
    data = dict(reference="isolated-checkout",plan="pro",coupon="LOCAL10")
    r = (await api.post(P+'/sandbox',json=data)).json()
    assert r["amount"] == 44910 and (await api.post(P+'/sandbox',json=data)).json()["id"] == r["id"]
    other = await signup(api,"guest")
    path = P+f"/sandbox/{r['id']}/refund"
    assert (await api.post(path,json={})).status_code == 404
    assert (await api.post(P+'/auth/login',json=credentials)).is_success
    assert (await api.post(path,json={})).is_success
    assert (await api.get(P+'/me')).json()['access']['plan'] == 'free'
    assert (await api.post(P+'/erase',json=credentials)).is_success
    with open_session() as db:
        assert not db.scalar(select(SandboxOrder))


async def test_editorial_release_and_support(api):
    await signup(api)
    draft=dict(title="Example guide",topic="career",slug="fixture",body="A safe, isolated test article for local editorial checks.")
    assert (await api.put(P+'/office/article',json=draft)).status_code == 403
    with open_session() as db:
        db.scalar(select(Member)).operator=True
        db.commit()
    article=(await api.put(P+'/office/article',json=draft)).json()
    path=P+f"/office/article/{article['id']}"
    assert (await api.get(P+'/articles/fixture')).status_code == 404
    assert (await api.post(path,json={"action":"release"})).status_code == 409
    assert (await api.post(path,json={"action":"review"})).is_success
    assert (await api.post(path,json={"action":"release","release":(now()+timedelta(hours=1)).isoformat()+"Z"})).is_success
    assert not (await api.get(P+'/articles')).json()
    await api.post(path,json={"action":"withdraw"})
    await api.post(path,json={"action":"review"})
    await api.post(path,json={"action":"release"})
    assert (await api.get(P+'/articles/fixture')).json()['title'] == draft["title"]
    assert (await api.put(P+'/office/article',json=draft)).is_success
    assert (await api.get(P+'/articles/fixture')).status_code == 404
    assert (await api.get(P+'/office')).json()['simulated_paise']==0


async def test_verified_hiring_and_withdrawal(api):
    from backend.app.models import Company, Job, Source
    from test_phase31f import _seed_local_api_source
    h = P+"/hiring"
    admin = await signup(api,"operator")
    with open_session() as db:
        db.scalar(select(Member)).operator = True
        company = Company(name="Isolated Example",country="IN",sector="private",
                          official_domain="hiring.example", company_status="verified",website_status="verified")
        db.add(company)
        source_id,_ = _seed_local_api_source(db,"https://hiring.example/jobs")
        source = db.get(Source,source_id)
        source.enabled, source.status = True, "approved"
        closing = now().date()+timedelta(days=3)
        job = Job(company_id=company.id,source_id=source_id,title="Fixture Interview",location="Delhi",
                  country="IN", description="Isolated local hiring fixture", apply_host="hiring.example",
                  apply_url="https://hiring.example/jobs/fixture",deadline=closing, state="verified",
                  verified_at=now(),posted_at=now(),local_published_at=now(),work_mode="onsite",
                  employment_type="Full-time",is_fresher=False,ingestion_method="manual_entry",
                  visibility_scope="private_local")
        db.add(job)
        db.commit()
    employer = await signup(api,"owner")
    assert (await api.post(h+"/register",json=dict(company_id=company.id,evidence="Fixture verification reference"))).is_success
    payload=dict(title=job.title,description="Private isolated description for the browser checks.",apply_url=job.apply_url,
                 closing=closing.isoformat(),event=(now()+timedelta(days=1)).isoformat()+"Z", venue="Fixture office")
    assert (await api.post(h+"/draft",json=payload)).status_code == 403
    async def login(creds):
        assert (await api.post(P+"/auth/login",json=creds)).is_success
    await login(admin)
    assert (await api.post(h+"/verify/1",json=dict(approved=True,decision="Independent fixture review"))).is_success
    await login(employer)
    assert (await api.post(h+"/draft",json=payload)).is_success
    await login(admin)
    assert (await api.post(h+"/link/1",json=dict(job_id=job.id,featured=True))).is_success
    guest = await signup(api,"applicant")
    assert (await api.get(h)).json()["openings"][0]["featured"]
    assert (await api.post(h+"/apply/1",json=dict(consent=False,introduction="Isolated application"))).status_code==422
    assert (await api.post(h+"/apply/1",json=dict(consent=True,introduction="Isolated application"))).is_success
    assert not (await api.get(h)).json()["inbox"]
    await login(employer)
    assert (await api.post(h+"/application/1/interview",json={})).is_success
    assert (await api.get(h)).json()["totals"] == {"interview":1}
    await login(guest)
    assert (await api.post(h+"/application/1/withdraw",json={})).is_success
    with open_session() as db:
        db.get(Source,source_id).enabled=False
        db.commit()
    assert not (await api.get(h)).json()["openings"]

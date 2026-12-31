"""Local-only account and operator workflows on the disposable test database."""
from collections import deque
from io import BytesIO
from secrets import token_urlsafe
from zipfile import ZipFile

from sqlalchemy import select
from backend.app.database import open_session
from backend.app.models import Member
from backend.app.routers import members
from test_phase31f import api
from test_members import signup, P


async def test_rotate_revoke_and_resume(api,monkeypatch):
    monkeypatch.setattr(members,"_attempts",deque())
    monkeypatch.setattr(members,"_reauth",deque())
    creds=await signup(api)
    raw=api.cookies[members.COOKIE]
    profile=dict(alert_country="IN",alert_remote=True,notify=True,projects="Reference project",languages="Marathi")
    assert (await api.put(P+"/profile",json=profile)).is_success
    assert (await api.get(P+"/me")).json()["profile"]["alert_remote"]
    body=(await api.get(P+"/resume.docx")).content
    assert b"Reference project" in ZipFile(BytesIO(body)).read("word/document.xml")
    assert (await api.get(P+"/salary")).json()==[]
    assert (await api.get(P+"/salary?country=unknown")).status_code==422
    update=dict(current=token_urlsafe(18),replacement=" "+token_urlsafe(16)+" ")
    assert (await api.post(P+"/passphrase",json=update)).status_code==403
    update["current"]=creds["passphrase"]
    assert (await api.post(P+"/passphrase",json=update)).is_success
    api.cookies.set(members.COOKIE,raw)
    assert (await api.get(P+"/me")).status_code==401
    api.cookies.clear()
    assert (await api.post(P+"/auth/login",json=creds)).status_code==401
    creds.update(passphrase=update["replacement"])
    assert (await api.post(P+"/auth/login",json=creds)).is_success
    events=(await api.get(P+"/activity")).json()
    assert "passphrase_changed" in {r["action"] for r in events}
    assert all(set(r)=={"action","at"} for r in events)


async def test_office_access_campaign_and_invite(api,monkeypatch):
    monkeypatch.setattr(members,"_attempts",deque())
    office=P+"/office/"
    owner=await signup(api,"manager")
    invite=(await api.post(P+"/invite",json={})).json()
    assert invite["registrations"]==0
    draft=dict(name="Local campaign",channel="email",content="Isolated draft only.")
    assert (await api.post(office+"campaigns",json=draft)).status_code==403
    assert (await api.get(office+"operations")).status_code==403
    assert (await api.get(office+"customer/1")).status_code==403
    guest=dict(email="guest@example.org",passphrase=token_urlsafe(20),invite="invalid")
    assert (await api.post(P+"/auth/register",json=guest)).status_code==422
    guest.update(invite=invite["code"])
    assert (await api.post(P+"/auth/register",json=guest)).is_success
    order=(await api.post(P+"/sandbox",json=dict(plan="pro",reference=token_urlsafe(15).replace("_","-")))).json()
    assert (await api.post(office+"customer/1/refund/1",json={})).status_code==403
    with open_session() as db:
        db.scalar(select(Member).where(Member.email==owner["email"])).operator=True
        key=db.scalar(select(Member.id).where(Member.email==guest["email"]))
        db.commit()
    assert (await api.post(P+"/auth/login",json=owner)).is_success
    assert (await api.post(P+"/invite",json={})).json()["registrations"]==1
    crm=(await api.get(office+f"customer/{key}")).json()
    assert crm["email"]==guest["email"] and "profile" not in crm and "verifier" not in crm
    endpoint=office+f"customer/{key}/refund/"+str(order["id"])
    assert (await api.post(endpoint,json={})).json()["access"]["plan"]=="free"
    assert (await api.post(endpoint,json={})).json()["orders"][0]["refunded"]
    row=(await api.post(office+"campaigns",json=draft)).json()
    url=office+"campaigns/"+str(row["id"])
    result=dict(visits=2,conversions=3,stage="reviewed")
    assert (await api.put(url,json=result)).status_code==422
    result["conversions"]=1
    assert (await api.put(url,json=result)).is_success
    summary=(await api.get(office+"operations")).json()
    assert summary["referrals"]==1 and summary["campaigns"][0]["stage"]=="reviewed"
    assert (await api.put(url,json=dict(result,stage="send"))).status_code==422


async def test_local_ranking_and_pay_scope(api,monkeypatch):
    from backend.app.models import Job
    from backend.app.government.engine import Notice,drain,submit
    from test_government import setup,sample
    monkeypatch.setattr(members,"_attempts",deque())
    await signup(api)
    with open_session() as db:
        src=setup(db)
        for n in range(3):
            doc=sample().model_dump()
            doc.update(title="Analyst fixture "+str(n),advertisement="Mock-"+str(n+5),
                       pdf="https://gssc.goa.gov.in/docs/recruitment/test"+str(n)+".pdf")
            submit(db,src,Notice.model_validate(doc))
        drain(db)
        for n,job in enumerate(db.scalars(select(Job))):
            job.salary_currency="INR"
            job.salary_text="Monthly salary"
            job.salary_min,job.salary_max=100+n,300+n
        db.commit()
        key=src.id
    stats=(await api.get(P+"/salary?country=in&q=Analyst")).json()
    assert len(stats)==1 and stats[0]["sample"]==3 and stats[0]["low"]==101
    await api.put(P+"/profile",json=dict(experience="Analyst in an isolated fixture"))
    body=dict(description="Analyst capabilities",role="Test")
    analysis=(await api.post(P+"/analysis",json=body)).json()
    assert len(analysis["recommendations"])==3 and analysis["examples"]
    assert "analyst" in analysis["recommendations"][0]["reasons"]
    with open_session() as db:
        from backend.app.models import Source
        db.get(Source,key).permission.revoked_at=members.now()
        db.commit()
    assert (await api.get(P+"/salary")).json()==[]
    assert not (await api.post(P+"/analysis",json=body)).json()["recommendations"]

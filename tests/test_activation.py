"""All inputs synthetic, all writes and archive paths belong to the temporary DB."""
import hashlib
import os

from sqlalchemy import func, select

from backend.app.database import open_session, now
from backend.app.government import intake
from backend.app.government.engine import drain
from backend.app.government.registry import GOA, install
from backend.app.models import AppSettings, Block, Job, Source, RecruitmentFile, Permission
from test_government import ADMIN, BASE, day, setup
from test_phase31f import api


def document(lines):
    """A real, single-page PDF with a labelled synthetic notice. No external assets."""
    body="BT /F1 11 Tf 42 760 Td 16 TL "+" ".join("("+line+") Tj T*" for line in lines)+" ET"
    objects=["<< /Type /Catalog /Pages 2 0 R >>","<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
      "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
      "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",f"<< /Length {len(body)} >>\nstream\n{body}\nendstream"]
    pdf="%PDF-1.4\n"
    offsets=[]
    for i,obj in enumerate(objects,1):
        offsets.append(len(pdf))
        pdf+=f"{i} 0 obj\n{obj}\nendobj\n"
    start=len(pdf)
    pdf+="xref\n0 6\n0000000000 65535 f \n"+"".join(f"{n:010d} 00000 n \n" for n in offsets)
    return (pdf+f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n").encode()


def sample_file(title="Fixture test",deadline=4,issuer="Goa Staff Selection Commission",
                apply="https://cbes.goa.gov.in/advertisement",extra=()):
    return document([f"Title: {title}",f"Department: {issuer}","Advertisement No. MOCK-105",
        "Dated: "+day(-1),"Last date: "+day(deadline),"Apply online: "+apply,
        "Post name: IsolatedExample","Vacancies: 4","Qualification: Diploma",*extra])


async def register(api,blob,key,official="https://gssc.goa.gov.in/docs/recruitment/fixture.pdf"):
    return await api.post(ADMIN+"/original",json=dict(source_id=key,verified=True,
        fingerprint=hashlib.sha256(blob).hexdigest(),official=official,evidence="Isolated fixture only"))


async def place(blob,name="input.pdf"):
    path=intake.prepare()/name
    path.write_bytes(blob)
    os.utime(path,(1,1))
    await intake.scan()
    with open_session() as db:
        drain(db)
        db.commit()
    return path


async def test_fingerprint_scheduled_pdf_to_search_and_restart(api,monkeypatch):
    with open_session() as db:
        key=setup(db).id
        db.commit()
    data=sample_file()
    assert (await register(api,data,key)).is_success
    path=await place(data)
    assert not path.exists()
    assert (await api.get(BASE+"/jobs?q=IsolatedExample")).json()["total"]==1
    assert (await api.get(BASE+"/home")).json()["counts"]["government"]==1
    assert not (await api.get(BASE+"/public-export/jobs")).json()["total"]
    with open_session() as db:
        receipt=db.scalar(select(RecruitmentFile))
        assert (intake.directory().parent/receipt.archive).read_bytes()==data
    monkeypatch.setattr(intake,"extract",lambda _: (_ for _ in ()).throw(AssertionError("duplicate OCR")))
    await place(data,"second.PDF")
    files=(await api.get(ADMIN+"/files")).json()["items"]
    assert len(files)==1 and files[0]["stage"]=="activated" and files[0]["duplicates"]==1
    assert (await api.get(ADMIN+"/files",headers={"x-forwarded-for":"192.0.2.20"})).status_code==403


async def test_unauthorized_malformed_symlink_and_changed_grant(api):
    with open_session() as db:
        src=setup(db)
        key=src.id
        db.commit()
    blob=sample_file()
    assert (await register(api,blob,key,"https://unrelated.example/fixture.pdf")).status_code==422
    assert (await register(api,blob,key)).is_success
    with open_session() as db:
        db.get(Source,key).permission.local_display_allowed=False
        db.commit()
    path=intake.prepare()
    external=path.parent/"outside.pdf"
    external.write_bytes(blob)
    (path/"linked.pdf").symlink_to(external)
    await place(blob)
    await place(b"unreadable")
    await place(sample_file("Unconfirmed department"))
    assert (path/"linked.pdf").is_symlink() and external.read_bytes()==blob
    assert not (await api.get(BASE+"/jobs")).json()["total"]
    files=(await api.get(ADMIN+"/files")).json()["items"]
    assert len(files)==3 and all(i["stage"]=="review" for i in files)


async def test_updates_extensions_and_withdrawal(api):
    with open_session() as db:
        key=setup(db).id
        db.commit()
    for index,(title,days) in enumerate([("Original test",2),("Extension of last date",6),
                                         ("Corrigendum",6),("Cancellation of recruitment",6)]):
        blob=sample_file(title,days)
        assert (await register(api,blob,key,f"https://gssc.goa.gov.in/docs/recruitment/mock{index}.pdf")).is_success
        await place(blob)
        result=(await api.get(BASE+"/jobs?category=government")).json()
        if index<3:
            assert result["total"]==1 and result["items"][0]["deadline"]==day(days)
        else:
            assert not result["total"]


async def test_expiry_pause_and_block_review(api):
    with open_session() as db:
        key=setup(db).id
        db.get(AppSettings,1).emergency_stop=True
        db.commit()
    blob=sample_file("Expired test",-1)
    assert (await register(api,blob,key)).is_success
    path=await place(blob)
    assert path.exists()
    with open_session() as db:
        db.get(AppSettings,1).emergency_stop=False
        db.commit()
    await intake.scan()
    with open_session() as db:
        drain(db)
        db.commit()
        assert not db.scalar(select(func.count(Job.id)))
    assert (await api.get(ADMIN+"/files")).json()["items"][0]["stage"]=="review"
    data=sample_file()
    assert (await register(api,data,key)).is_success
    await place(data)
    with open_session() as db:
        b=Block(host="goa.gov.in",reason="Test hold")
        db.add(b)
        db.commit()
    row=(await api.get(ADMIN+f"/block-impact/{b.id}")).json()["items"][0]
    assert "source" in row["matched"] and "title" not in row
    assert not (await api.get(BASE+"/jobs")).json()["total"]


async def test_maharashtra_explicit_written_only(api):
    with open_session() as db:
        install(db)
        src=db.scalar(select(Source).where(Source.host=="mpsc.gov.in"))
        db.get(AppSettings,1).local_automation="running"
        db.commit()
    blob=sample_file(issuer="Maharashtra Public Service Commission",apply="https://mpsc.gov.in/apply",
                     extra=["District: Pune"])
    official="https://mpsc.gov.in/fixture.pdf"
    assert (await register(api,blob,src.id,official)).status_code==422
    with open_session() as db:
        item=db.get(Source,src.id)
        item.status,item.enabled="approved",True
        item.permission=Permission(collection_allowed=False,storage_allowed=True,reuse_allowed=True,
            local_display_allowed=True,evidence_quality="explicit_written",evidence_url="https://mpsc.gov.in/test",
            notes="Isolated test grant only",attribution_requirements="Test only")
        db.commit()
    assert (await register(api,blob,src.id,official)).is_success
    await place(blob)
    result=(await api.get(BASE+"/government?country=IN")).json()
    assert len(result["maharashtra"]["districts"])==36
    assert result["states"]=={"Maharashtra":1} and result["counts"]["mpsc"]==1
    with open_session() as db:
        db.get(Source,src.id).permission.revoked_at=now()
        db.commit()
    assert not (await api.get(BASE+"/jobs?recruitment=mpsc")).json()["total"]


async def test_manual_board_no_crossposts_links_or_public_visibility(api):
    from backend.app.government.registry import PORT,PORT_POLICY
    from backend.app.government.engine import Notice,submit,validate
    import pytest
    with open_session() as db:
        install(db,reviewed_port=True)
        db.get(AppSettings,1).local_automation="running"
        src=db.scalar(select(Source).where(Source.url==PORT))
        assert src.permission.evidence_url==PORT_POLICY and not src.permission.collection_allowed
        doc=Notice(issuer="Mumbai Port Authority",website="https://mumbaiport.gov.in/",application=PORT,
            pdf=PORT,title="Isolated only",posted=day(-1),deadline=day(3),tags=["central"],
            state="Maharashtra",advertisement="GAD/P/RECT-TEST/1000",evidence="Fixture only",
            posts=[{"name":"Isolated","vacancies":1}])
        for changes in [dict(advertisement="OTHER/2026"),dict(issuer="Another authority"),
                        dict(state="Goa"),dict(application="https://mumbaiport.gov.in/go")]:
            with pytest.raises(ValueError):
                validate(db,src,doc.model_copy(update=changes))
        for n in ["101","102"]:
            submit(db,src,doc.model_copy(update={"advertisement":"GAD/P/RECT-TEST/"+n}))
        drain(db)
        db.commit()
        key=src.id
    result=(await api.get(BASE+"/jobs?country=IN&state=Maharashtra")).json()
    assert result["total"]==2 and not any(r["attribution_url"] for r in result["items"])
    assert not (await api.get(BASE+"/public-export/jobs")).json()["total"]
    with open_session() as db:
        db.get(Source,key).permission.revoked_at=now()
        db.commit()
    assert not (await api.get(BASE+"/jobs")).json()["total"]

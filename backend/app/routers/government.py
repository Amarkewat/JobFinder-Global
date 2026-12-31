"""Local operator tools and rights-filtered government collections."""
from collections import Counter
from datetime import timedelta
import json
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from sqlalchemy import select, func, literal
from sqlalchemy.orm import selectinload
from ..discovery.india_geo import INDIAN_STATES_AND_UTS
from ..government.impact import report

from ..automation.catalog import SWEDEN
from ..automation.feeds import earliest, require_feed, day_start
from ..common import DB, require
from ..database import now
from ..government import inbox, intake
from ..government.maharashtra import DISTRICTS, PORTALS, WRITTEN
from ..models import RecruitmentFile, Block
from ..government.impact import affected_records
from ..government.engine import Notice, PROFILES, permitted, submit, TAGS, DEGREES
from ..government.parser import extract_pdf, parse, LIMIT
from ..government.registry import candidates, TAX, GOA, PIB, PIB_RSS, SSB
from ..models import AppSettings, Company, GovernmentNotice, GovernmentReview, Job, LocalSchedule, ScanJob, Source
from ..safety import is_host_blocked
from ..public import _is_localhost_request, _visibility_filter, sector_field

router = APIRouter(prefix="/api/v1", tags=["Government recruitment"])


def summary(db, visible, country=None):
    q = select(Job.id, Job.company_id, Job.country, Job.posted_at, Job.deadline, Job.location_state, Job.qualification,
               Job.source_url, GovernmentNotice.payload).join_from(Job, Company).outerjoin(
                   GovernmentNotice, GovernmentNotice.job_id == Job.id).where(visible, sector_field() == "government")
    if country:
        codes = literal(",") + func.replace(Job.eligibility_countries, " ", "") + literal(",")
        q = q.where((Job.country == country.upper()) | codes.contains("," + country.upper() + ","))
    counts = Counter()
    states, districts = Counter(), Counter()
    state_counts = {}
    roles, organizations = set(), set()
    today, start = now().date(), day_start()
    for job in db.execute(q.execution_options(yield_per=100)):
        counts["latest"] += 1
        organizations.add(job.company_id)
        if job.posted_at and job.posted_at >= start:
            counts["today"] += 1
        if job.deadline and today <= job.deadline <= today + timedelta(days=6):
            counts["closing"] += 1
        if job.location_state and job.country == "IN":
            states[job.location_state] += 1
        if job.source_url == SWEDEN:
            counts["municipal"] += 1
        if job.payload:
            doc = json.loads(job.payload)
            if job.country=="IN" and job.location_state:
                state_counts.setdefault(job.location_state,Counter()).update(
                    notices=1, posts=len(doc["posts"]), vacancies=doc["total"] or 0, undisclosed=int(doc["total"] is None))
            counts["notices"] += 1
            counts["posts"] += len(doc["posts"])
            roles.update(" ".join(p["name"].casefold().split()) for p in doc["posts"])
            if doc.get("district"):
                districts[doc["district"]] += 1
            if doc["total"] is None:
                counts["undisclosed"] += 1
            else:
                counts["vacancies"] += doc["total"]
            counts.update(set(doc["tags"]))
        counts.update({v.strip() for v in (job.qualification or "").split(",")} & DEGREES)
    if organizations:
        counts.update(organizations=len(organizations), unique_posts=len(roles))
    coverage = [dict(**r, listings=states[r["name"]]) for r in INDIAN_STATES_AND_UTS]
    return dict(counts=counts, states=states, state_counts=state_counts, districts=districts, coverage=coverage)


@router.get("/government")
def collections(request: Request, db: DB, country: str = "", scope: Literal["auto", "local", "public"] = "auto"):
    if country and (len(country) != 2 or not country.isalpha()):
        raise HTTPException(422, "Use a two-letter country code")
    result = summary(db, _visibility_filter(request, scope), country)
    if not country or country.upper()=="IN":
        result["maharashtra"] = {"districts": DISTRICTS, "portals": PORTALS}
    return result


def local_only(request: Request):
    if not _is_localhost_request(request):
        raise HTTPException(403, "Local operator only")


admin = APIRouter(prefix="/admin/government", dependencies=[Depends(local_only)])


def schedules(db):
    for item in db.scalars(select(LocalSchedule).where(LocalSchedule.endpoint.in_((TAX, PIB_RSS, SWEDEN)))):
        try:
            src = require_feed(db, item)
        except PermissionError:
            continue
        yield item, src


@admin.get("/block-impact")
def impact(db: DB):
    return report(db)


@admin.get("/block-impact/{key}")
def block_detail(db: DB, key:int, offset:int=0):
    if not 0 <= offset <= 1000000:
        raise HTTPException(422,"Invalid offset")
    return affected_records(db,require(db,Block,key),offset)


@admin.get("/files")
def files(db: DB):
    records = db.execute(select(RecruitmentFile,GovernmentReview.stage,GovernmentReview.reason,Source.name)
        .outerjoin(GovernmentReview,RecruitmentFile.review_id==GovernmentReview.id)
        .outerjoin(Source,RecruitmentFile.source_id==Source.id)
        .order_by(RecruitmentFile.id.desc()).limit(100))
    return dict(**intake.progress(),items=[dict(id=f.id,source=issuer,source_id=f.source_id,
        received=f.received,stage=stage or f.stage,archive=f.archive,duplicates=f.duplicates,
        action=json.loads(f.payload).get("action"),reason=reason or f.reason)
        for f,stage,reason,issuer in records])


@admin.get("/files/{key}")
def file_preview(db:DB,key:int):
    f=require(db,RecruitmentFile,key)
    review=db.get(GovernmentReview,f.review_id) if f.review_id else None
    return json.loads(review.payload if review else f.payload) | {"document_hash":f.fingerprint}


@admin.get("")
def center(db: DB, request: Request):
    from ..automation.scheduler import automation_manager
    worker = automation_manager.status_snapshot(db)
    cfg = require(db, AppSettings, 1)
    scheduled = {i.source_id: i for i,s in schedules(db)}
    urls = {url for _,url,_,_ in candidates()} | {SWEDEN}
    sources = []
    for src in db.scalars(select(Source).options(selectinload(Source.permission)).where(Source.url.in_(urls)).order_by(Source.name)):
        item = scheduled.get(src.id)
        manual = intake.manual(src) and permitted(db,src)
        p=src.permission
        held=is_host_blocked(db,src.host) if src.enabled else False
        sources.append(dict(id=src.id, name=src.name, url=src.url, kind=src.kind, status=src.status,
            manual=bool(manual), local_display=bool(p and p.local_display_allowed and p.reuse_allowed),
            collection=bool(p and p.collection_allowed), commercial=bool(p and p.commercial_reuse_allowed),
            republication=bool(p and p.republication_allowed), checked=src.last_validated_at,
            disposition=("blocked" if held else "scheduled" if item else "verified manual" if manual
                         else "written grant required" if src.url in WRITTEN else "external only" if src.kind=="third_party"
                         else "robots hold" if src.url in (TAX,PIB_RSS) else "unverified"),
            inbox=manual and src.url == GOA and inbox.directory().is_dir(),
            schedule=bool(item), permission=src.permission.evidence_quality if src.permission else "unverified", minutes=item.interval_minutes if item else None,
            evidence=src.permission.evidence_url if src.permission else None,
            last=src.last_scanned_at, next=max(item.next_run_at,earliest(item,src)) if item and not cfg.emergency_stop and cfg.local_automation=="running" else None,
            reason=("Application host blocked locally" if src.url == SWEDEN and is_host_blocked(db, "arbetsformedlingen.se")
                    else "RSS held · destination robots returned HTTP 403 at review."
                    if src.url in (TAX, PIB_RSS) and not item else None)))
    ids = [s["id"] for s in sources]
    failures = [dict(id=s.id, source=s.source_id, date=s.created_at, notes=s.notes)
                for s in db.scalars(select(ScanJob).where(ScanJob.source_id.in_(ids),
                        ScanJob.status == "failed").order_by(ScanJob.id.desc()).limit(25))]
    recent = [dict(id=r.id, stage=r.stage, reason=r.reason, created=r.created_at,
                   title=json.loads(r.payload).get("title"), source=r.source_id)
              for r in db.scalars(select(GovernmentReview).order_by(GovernmentReview.id.desc()).limit(40))]
    stages = dict(db.execute(select(GovernmentReview.stage,func.count()).group_by(GovernmentReview.stage)).all())
    active = _visibility_filter(request)
    deadlines = [dict(id=j.id, title=j.title, deadline=j.deadline) for j in db.scalars(
        select(Job).join(GovernmentNotice).where(active).order_by(Job.deadline).limit(25))]
    activated = db.scalar(select(func.count()).select_from(GovernmentReview).where(
        GovernmentReview.created_at >= now()-timedelta(days=1), GovernmentReview.stage == "activated"))
    discovered = db.scalar(select(func.count()).select_from(GovernmentReview).where(
        GovernmentReview.created_at >= now()-timedelta(days=1),
        GovernmentReview.stage.in_(("review","queued","activated","updated","cancelled"))))
    return dict(**summary(db,active), sources=sources, stages=stages, history=recent, failures=failures,
                scheduler=worker["scheduler_running"], busy=worker["feed_worker_busy"],
                authorized=len(scheduled), indian_automated=sum(i.endpoint in (TAX, PIB_RSS) for i in scheduled.values()),
                registry=sum(s["url"] != SWEDEN for s in sources), new_day=activated, received_day=discovered,
                pdf=inbox.progress(),
                deadlines=deadlines, worker="emergency stop" if cfg.emergency_stop else cfg.local_automation)


@admin.get("/review/{key}")
def preview(db: DB, key: int):
    return json.loads(require(db, GovernmentReview, key).payload)


@admin.post("/scan")
def scan(db: DB, source_id: int | None = None):
    cfg = require(db, AppSettings, 1)
    if cfg.emergency_stop or cfg.local_automation != "running":
        raise HTTPException(409, "Start private automation first")
    tasks = []
    if source_id is None:
        intake.request_scan()
        tasks.append(dict(name="Local recruitment inbox",scheduled=now()))
    for item, src in schedules(db):
        if source_id and source_id != src.id:
            continue
        item.next_run_at = max(now(), earliest(item, src))
        tasks.append(dict(name=src.name, scheduled=item.next_run_at))
    manual = db.scalar(select(Source).where(Source.url == GOA))
    if permitted(db, manual) and source_id in (None,manual.id) and inbox.directory().is_dir():
        inbox.request_scan()
        tasks.append(dict(name="Goa local PDF inbox", scheduled=now()))
    if not tasks:
        raise HTTPException(409, "No eligible government schedules for this selection")
    db.commit()
    return tasks


@admin.post("/preview")
async def pdf_preview(request: Request, db: DB, ocr: bool = False):
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > LIMIT:
            raise HTTPException(413, "Maximum PDF size is 6 MiB")
        body.extend(chunk)
    try:
        result = await run_in_threadpool(extract_pdf, bytes(body), ocr)
        doc = await run_in_threadpool(parse, result.pop("text"))
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    known = db.scalar(select(GovernmentNotice).where(
        func.json_extract(GovernmentNotice.payload, "$.document_hash") == result["digest"]))
    change = None
    if not known and doc.get("advertisement"):
        change = db.scalar(select(GovernmentNotice).where(
            func.lower(func.json_extract(GovernmentNotice.payload, "$.advertisement")) == doc["advertisement"].lower()))
    if known:
        # Display extraction locations independently of the stored reviewed data.
        result["extracted_evidence"] = doc.get("field_evidence", {})
        doc = json.loads(known.payload)
    return dict(**result, match="duplicate" if known else "changed" if change else "unmatched",
                job_id=(known or change).job_id if known or change else None, notice={**doc, "document_hash": result["digest"], "evidence": doc.get("evidence","")})


class Submission(BaseModel):
    source_id: int
    verified: Literal[True]
    notice: Notice
    review_id: int | None = None
    file_id: int | None = None


class Original(BaseModel):
    source_id:int
    verified:Literal[True]
    fingerprint:str=Field(pattern=r"^[a-f0-9]{64}$")
    official:str=Field(max_length=2000)
    evidence:str=Field(min_length=10,max_length=1200)


@admin.post("/original")
def original(db:DB,data:Original):
    try:
        row=intake.register_original(db,require(db,Source,data.source_id),data.fingerprint,data.official,data.evidence)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
    db.commit()
    return dict(id=row.id,stage=row.stage)


@admin.post("/attest")
def approve_delivery(db: DB, data:Submission):
    try:
        receipt=intake.attest(db,require(db,Source,data.source_id),data.notice)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
    db.commit()
    return dict(id=receipt.id,stage=receipt.stage)


@admin.post("/entry")
def enter(db: DB, data: Submission):
    src = require(db, Source, data.source_id)
    if not intake.manual(src):
        raise HTTPException(403, "No approved manual issuer profile")
    try:
        row = submit(db,src,data.notice)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
    if data.file_id:
        receipt=require(db,RecruitmentFile,data.file_id)
        prior=db.get(GovernmentReview,receipt.review_id) if receipt.review_id else None
        if (receipt.fingerprint!=data.notice.document_hash or not receipt.received or data.review_id
                or (prior is None and receipt.stage!="review")
                or (prior and (prior.stage not in ("review","failed") or prior.source_id!=src.id))):
            raise HTTPException(409,"Check the file and prior submission")
        if prior:
            prior.stage="superseded"
        receipt.source_id,receipt.review_id,receipt.stage=src.id,row.id,"submitted"
    if data.review_id:
        old = require(db, GovernmentReview, data.review_id)
        if old.source_id != src.id or old.stage not in ("review","failed"):
            raise HTTPException(409,"Check original review")
        old.stage = "superseded"
    db.commit()
    return {"id":row.id, "stage":row.stage}


router.include_router(admin)

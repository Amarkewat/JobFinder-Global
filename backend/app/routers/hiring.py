"""Private owner review and local applications. Never publish or remotely submit a vacancy."""
from datetime import date
from typing import Literal
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import select

from ..common import DB, require
from ..database import now
from ..models import Company, EmployerAccess, ExpressionOfInterest, HiringDraft, Job, Member
from ..review import SCAM, CLOSED
from ..safety import is_host_blocked, local_visible
from ..schemas import Input, RecordId, Url
from .members import Operator, User, entitlement, loopback, to_utc

router = APIRouter(prefix="/api/v1/member/hiring", tags=["Local hiring"], dependencies=[Depends(loopback)])


def verified(db, access):
    company = db.get(Company, access.company_id)
    owner = db.get(Member, access.member_id)
    return bool(company and owner and not owner.disabled and company.website_status == "verified"
                and company.company_status in ("verified", "actively_hiring")
                and company.duplicate_of_company_id is None and company.official_domain
                and not is_host_blocked(db, company.official_domain))


def listing(db, draft, key):
    access = db.get(EmployerAccess, draft.access_id)
    if not access.approved or not verified(db, access) or draft.closing < now().date() or not key:
        return None
    company = db.get(Company, access.company_id)
    return db.scalar(select(Job).where(
        Job.id == key, Job.company_id == company.id, Job.title == draft.title,
        Job.apply_url == draft.apply_url, Job.apply_host == company.official_domain,
        Job.deadline == draft.closing, Job.ingestion_method.in_(("manual_entry", "manual_url")),
        local_visible()))


class Registration(Input):
    company_id: RecordId
    evidence: str = Field(min_length=12, max_length=600)


@router.post("/register")
def register(data: Registration, db: DB, user: User):
    require(db, Company, data.company_id)
    db.add(EmployerAccess(member_id=user.id, **data.model_dump()))
    db.commit()
    return {"submitted": True}


class Decision(Input):
    approved: bool
    decision: str = Field(min_length=12, max_length=600)


@router.post("/verify/{key}")
def verify(key: RecordId, data: Decision, db: DB, user: Operator):
    access = require(db, EmployerAccess, key)
    if access.member_id == user.id or (data.approved and not verified(db, access)):
        raise HTTPException(409, "Independent review and a verified employer domain are required")
    access.approved, access.decision = data.approved, data.decision
    if not data.approved:
        for draft in db.scalars(select(HiringDraft).where(HiringDraft.access_id == key)):
            draft.job_id, draft.featured = None, False
    db.commit()
    return {"approved": access.approved}


class Proposal(Input):
    title: str = Field(min_length=3, max_length=170)
    description: str = Field(min_length=40, max_length=3000)
    apply_url: Url
    closing: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    event: str = Field(default="", max_length=40)
    venue: str = Field(default="", max_length=200)


@router.post("/draft")
def propose(data: Proposal, user: User, db: DB):
    access = db.scalar(select(EmployerAccess).where(EmployerAccess.member_id == user.id))
    if not access or not access.approved or not verified(db, access):
        raise HTTPException(403, "Verified representation required")
    company = db.get(Company, access.company_id)
    event = to_utc(data.event)
    try:
        closing = date.fromisoformat(data.closing)
    except ValueError:
        raise HTTPException(422, "Invalid closing date")
    if (urlsplit(data.apply_url).hostname != company.official_domain or closing < now().date()
            or (event and (event <= now() or event.date() > closing or not data.venue))
            or SCAM.search(data.description) or CLOSED.search(data.title)):
        raise HTTPException(422, "Check employer destination, content, dates and walk-in venue")
    db.add(HiringDraft(access_id=access.id, title=data.title, description=data.description,
                       apply_url=data.apply_url, closing=closing, event=event, venue=data.venue if event else ""))
    db.commit()
    return {"submitted": True}


class Approval(Input):
    job_id: RecordId | None = None
    featured: bool = False


@router.post("/link/{key}")
def link(key: RecordId, data: Approval, db: DB, user: Operator):
    item = require(db, HiringDraft, key)
    access = require(db, EmployerAccess, item.access_id)
    if access.member_id == user.id or (data.job_id and not listing(db, item, data.job_id)):
        raise HTTPException(409, "Match the approved manual local job, employer, title, destination and deadline")
    item.job_id = data.job_id
    item.featured = bool(data.job_id and data.featured)
    db.commit()
    return {"linked": bool(item.job_id)}


class Interest(Input):
    consent: Literal[True]
    introduction: str = Field(min_length=10, max_length=1200)


@router.post("/apply/{key}")
def apply(key: RecordId, data: Interest, db: DB, user: User):
    item = require(db, HiringDraft, key)
    owner = require(db, EmployerAccess, item.access_id)
    if not listing(db, item, item.job_id) or owner.member_id == user.id:
        raise HTTPException(409, "Application unavailable")
    db.add(ExpressionOfInterest(member_id=user.id, draft_id=item.id, introduction=data.introduction))
    db.commit()
    return {"submitted": True}


@router.post("/application/{key}/{action}")
def process(key: RecordId, action: Literal["withdraw", "shortlist", "interview", "decline"], db: DB, user: User):
    record = require(db, ExpressionOfInterest, key)
    draft = require(db, HiringDraft, record.draft_id)
    access = require(db, EmployerAccess, draft.access_id)
    if action == "withdraw" and record.member_id == user.id:
        db.delete(record)
    elif action != "withdraw" and access.member_id == user.id and listing(db, draft, draft.job_id):
        record.stage = action
    else:
        raise HTTPException(403, "Access denied")
    db.commit()
    return {"updated": True}


@router.get("")
def board(db: DB, user: User):
    access = db.scalar(select(EmployerAccess).where(EmployerAccess.member_id == user.id))
    applications = list(db.scalars(select(ExpressionOfInterest).where(
        ExpressionOfInterest.member_id == user.id).order_by(ExpressionOfInterest.id.desc())))
    inbox, openings, totals = [], [], {}
    drafts = db.scalars(select(HiringDraft).where(HiringDraft.job_id.is_not(None),
        HiringDraft.closing >= now().date()).order_by(HiringDraft.id.desc()).limit(100))
    for item in drafts:
        job = listing(db, item, item.job_id)
        if not job:
            continue
        mine = bool(access and access.id == item.access_id)
        if mine:
            for row in db.scalars(select(ExpressionOfInterest).where(ExpressionOfInterest.draft_id == item.id)):
                inbox.append(dict(id=row.id, title=item.title, stage=row.stage, introduction=row.introduction))
                totals[row.stage] = totals.get(row.stage, 0)+1
        openings.append(dict(id=item.id, job_id=job.id, title=job.title, company=job.company.name, mine=mine,
                             closing=item.closing, event=item.event if item.event and item.event > now() else None,
                             venue=item.venue if item.event and item.event > now() else None,
                             featured=item.featured and entitlement(user)["plan"] == "free"))
    analytics=[]
    if access and access.approved and verified(db,access):
        from sqlalchemy import func
        counts=select(HiringDraft.id,HiringDraft.title,HiringDraft.closing,ExpressionOfInterest.stage,func.count(
            ExpressionOfInterest.id)).outerjoin(ExpressionOfInterest,ExpressionOfInterest.draft_id==HiringDraft.id).where(
            HiringDraft.access_id==access.id).group_by(HiringDraft.id,ExpressionOfInterest.stage).order_by(HiringDraft.id.desc())
        grouped={}
        for key,title,closing,stage,n in db.execute(counts):
            stats=grouped.setdefault(key,dict(id=key,title=title,closing=closing,stages={}))
            if stage:
                stats["stages"][stage]=n
        analytics=list(grouped.values())[:100]
    return dict(analytics=analytics,registered=bool(access), approved=bool(access and access.approved and verified(db, access)),
                openings=openings, inbox=inbox, totals=totals, applications=applications,
                registrations=list(db.scalars(select(EmployerAccess).limit(100))) if user.operator else [],
                drafts=list(db.scalars(select(HiringDraft).order_by(HiringDraft.id.desc()).limit(100))) if user.operator else [])

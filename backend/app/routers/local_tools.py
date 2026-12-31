"""Opt-in local member tools. No provider clients, mail transports or delivery queues."""
from collections import defaultdict
from datetime import timedelta
from hmac import compare_digest
import re
from secrets import token_hex,token_urlsafe
from statistics import median

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from typing import Literal

from ..common import DB, require
from ..database import now
from ..models import (Campaign, Invite, Job, Member, MemberSession, Referral, SandboxOrder,
                      SecurityEvent, SupportCase, TrackedOpening)
from ..public import _visibility_filter
from ..schemas import Input, RecordId
from .members import COOKIE, PATH, Operator, User, loopback, verifier, entitlement, limit_attempt, simulate_refund

router=APIRouter(prefix=PATH,tags=["Local tools"],dependencies=[Depends(loopback)])


class Rotate(BaseModel, extra="forbid"):
    current: str=Field(min_length=12,max_length=200)
    replacement: str=Field(min_length=12,max_length=200)


@router.post("/passphrase")
def rotate(data:Rotate,db:DB,user:User,response:Response):
    limit_attempt(reauth=True)
    salt,saved=user.verifier.split(".")
    if not compare_digest(verifier(data.current,salt),saved):
        db.add(SecurityEvent(member_id=user.id,action="change_denied"))
        db.commit()
        raise HTTPException(403,"Current passphrase required")
    if data.current==data.replacement:
        raise HTTPException(422,"Use a different passphrase")
    salt=token_hex(16)
    user.verifier=salt+"."+verifier(data.replacement,salt)
    db.execute(delete(MemberSession).where(MemberSession.member_id==user.id))
    db.add(SecurityEvent(member_id=user.id,action="passphrase_changed"))
    db.commit()
    response.delete_cookie(COOKIE,path=PATH)
    return {"signed_in":False}


@router.get("/activity")
def activity(db:DB,user:User):
    return [dict(action=e.action,at=e.created_at) for e in db.scalars(select(SecurityEvent).where(
        SecurityEvent.member_id==user.id).order_by(SecurityEvent.id.desc()).limit(15))]


@router.post("/invite")
def invite(db:DB,user:User):
    row=db.scalar(select(Invite).where(Invite.owner_id==user.id))
    if not row:
        row=Invite(owner_id=user.id,code=token_urlsafe(12))
        db.add(row)
        db.commit()
    return dict(code=row.code,registrations=db.scalar(select(func.count(Referral.id)).where(Referral.invite_id==row.id)))


@router.get("/salary")
def insights(request:Request,db:DB,user:User,q:str="",country:str=""):
    """Only aggregate listings with explicit units, currency and both numeric bounds."""
    if len(q)>100 or (country and not re.fullmatch("[a-zA-Z]{2}",country)):
        raise HTTPException(422,"Check role or country")
    rows=select(Job.salary_text,Job.salary_currency,Job.salary_min,Job.salary_max,Job.country).where(
        _visibility_filter(request),Job.salary_min>0,Job.salary_max>=Job.salary_min,Job.salary_text.is_not(None),
        Job.salary_currency.is_not(None))
    if q.strip():
        rows=rows.where(Job.title.icontains(q.strip(),autoescape=True))
    if country:
        rows=rows.where(Job.country==country.upper())
    groups=defaultdict(list)
    for note,currency,lo,hi,region in db.execute(rows.order_by(Job.id.desc()).limit(3000)):
        if not region or region in {"ZZ","XX"} or not re.fullmatch("[A-Z]{3}",currency):
            continue
        periods={p for p,rx in (("year",r"annual|per year|/yr|/year|yearly|per annum"),
                                 ("month",r"monthly|per month|/mo\b|/month"),
                                 ("hour",r"hourly|per hour|/hr\b|/hour")) if re.search(rx,note,re.I)}
        if len(periods)==1:
            groups[region,currency,periods.pop()].append((lo,hi))
    return [dict(country=k[0],currency=k[1],period=k[2],sample=len(v),
                 low=median(a for a,b in v),high=median(b for a,b in v))
            for k,v in sorted(groups.items(),key=lambda i:-len(i[1])) if len(v)>=3][:40]


class Draft(Input):
    name:str=Field(min_length=3,max_length=110)
    channel:Literal["email","telegram","social","in_app"]
    content:str=Field(min_length=5,max_length=3000)


@router.post("/office/campaigns")
def campaign(data:Draft,user:Operator,db:DB):
    row=Campaign(**data.model_dump())
    db.add(row)
    db.add(SecurityEvent(member_id=user.id,action="campaign_drafted"))
    db.commit()
    return row


class Outcome(Input):
    visits:int=Field(ge=0,le=10000000)
    conversions:int=Field(ge=0,le=10000000)
    stage:Literal["draft","reviewed","archived"]


@router.put("/office/campaigns/{key}")
def outcome(key:RecordId,data:Outcome,db:DB,user:Operator):
    row=require(db,Campaign,key)
    if data.conversions>data.visits:
        raise HTTPException(422,"Conversions exceed visits")
    for k,v in data.model_dump().items():
        setattr(row,k,v)
    db.add(SecurityEvent(member_id=user.id,action="campaign_reviewed"))
    db.commit()
    return row


@router.get("/office/operations")
def operations(db:DB,user:Operator):
    def count(model,*filters):
        return db.scalar(select(func.count(model.id)).where(*filters))
    cutoff=now()-timedelta(days=30)
    plans=dict(db.execute(select(Member.plan,func.count()).where(Member.until>now(),~Member.disabled)
                           .group_by(Member.plan)).all())
    orders=select(SandboxOrder.plan,func.count(),func.sum(SandboxOrder.amount)).where(
          SandboxOrder.created_at>=cutoff,SandboxOrder.refunded_at.is_(None)).group_by(SandboxOrder.plan)
    return dict(campaigns=list(db.scalars(select(Campaign).order_by(Campaign.id.desc()).limit(100))),
        referrals=count(Referral),accounts=count(Member),open_cases=count(SupportCase,SupportCase.stage!="resolved"),
        plans=plans,refunded=count(SandboxOrder,SandboxOrder.refunded_at>=cutoff),
        sandbox=[dict(plan=p,count=n,paise=a) for p,n,a in db.execute(orders)],
        funnel=dict(db.execute(select(TrackedOpening.stage,func.count()).group_by(TrackedOpening.stage)).all()),
        events=dict(db.execute(select(SecurityEvent.action,func.count()).where(
            SecurityEvent.created_at>=cutoff).group_by(SecurityEvent.action)).all()))


@router.get("/office/customer/{key}")
def customer(key:RecordId,db:DB,user:Operator):
    target=require(db,Member,key)
    return dict(id=target.id,email=target.email,access=entitlement(target),disabled=target.disabled,
        cases=[dict(id=r.id,subject=r.subject,stage=r.stage) for r in db.scalars(
            select(SupportCase).where(SupportCase.member_id==key).order_by(SupportCase.id.desc()).limit(50))],
        orders=[dict(id=r.id,plan=r.plan,amount=r.amount,refunded=bool(r.refunded_at)) for r in db.scalars(
            select(SandboxOrder).where(SandboxOrder.member_id==key).order_by(SandboxOrder.id.desc()).limit(50))])


@router.post("/office/customer/{member}/refund/{key}")
def operator_refund(member:RecordId,key:RecordId,db:DB,user:Operator):
    order=require(db,SandboxOrder,key)
    if order.member_id!=member:
        raise HTTPException(404,"Order unavailable")
    simulate_refund(db,require(db,Member,member),order,user)
    return customer(member,db,user)

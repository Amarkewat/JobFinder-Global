"""Local member features and isolated billing simulator. No external identity or payment calls."""
from collections import Counter, deque
from datetime import datetime, timedelta, timezone
from hashlib import scrypt, sha256
from hmac import compare_digest
from math import log, sqrt
import os
import re
from secrets import token_hex, token_urlsafe
from threading import Lock, Semaphore
from time import monotonic
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import joinedload

from ..common import DB
from ..database import now
from ..models import Invite, Referral, SecurityEvent, Article, GovernmentNotice, Job, Member, MemberSession, SandboxOrder, SupportCase, TrackedOpening
from ..public import _is_localhost_request, _visibility_filter
from ..schemas import Input, RecordId


def loopback(request: Request):
    if not _is_localhost_request(request):
        raise HTTPException(403, "Local access only")


router = APIRouter(prefix="/api/v1/member", tags=["Local member"], dependencies=[Depends(loopback)])
COOKIE = "jf_local_session"
PATH = "/api/v1/member"
_hash_gate = Semaphore(1)
_attempts = deque()
_reauth = deque()
_attempt_lock = Lock()


def verifier(value, salt):
    with _hash_gate:
        return scrypt(value.encode(), salt=bytes.fromhex(salt), n=2**17, r=8, p=1,
                      maxmem=180*1024*1024, dklen=32).hex()


class Login(BaseModel, extra="forbid"):
    email: str = Field(max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    passphrase: str = Field(min_length=12, max_length=200)


def identity(request: Request, db: DB):
    raw = request.cookies.get(COOKIE, "")
    session = db.scalar(select(MemberSession).where(
        MemberSession.digest == sha256(raw.encode()).hexdigest(), MemberSession.until > now()))
    account = db.get(Member, session.member_id) if session else None
    if not account or account.disabled:
        raise HTTPException(401, "Please sign in")
    request.state.session = session
    return account


User = Annotated[Member, Depends(identity)]


def operator(account: User):
    if not account.operator:
        raise HTTPException(403, "Operator role required")
    return account


Operator = Annotated[Member, Depends(operator)]


class Credentials(Login):
    invite:str=Field(default="",max_length=32)


def limit_attempt(*, reauth=False):
    attempts = _reauth if reauth else _attempts
    with _attempt_lock:
        t = monotonic()
        while attempts and attempts[0] < t-60:
            attempts.popleft()
        if len(attempts) >= 15:
            raise HTTPException(429, "Wait a minute before trying again")
        attempts.append(t)


@router.post("/auth/{action}")
def authenticate(action: Literal["register", "login"], data: Credentials, db: DB, response: Response):
    limit_attempt()
    email = data.email.casefold()
    user = db.scalar(select(Member).where(Member.email == email))
    salt = user.verifier.split(".")[0] if user else token_hex(16)
    digest = salt + "." + verifier(data.passphrase, salt)
    if action == "register":
        if user:
            raise HTTPException(409, "Account unavailable")
        user = Member(email=email, verifier=digest)
        db.add(user)
        db.flush()
        if data.invite:
            code = db.scalar(select(Invite).join(Member,Member.id==Invite.owner_id).where(
                Invite.code==data.invite,~Member.disabled))
            if not code:
                raise HTTPException(422,"Unknown local referral code")
            db.add(Referral(invite_id=code.id,member_id=user.id))
    elif not user or user.disabled or not compare_digest(user.verifier, digest):
        db.add(SecurityEvent(member_id=user.id if user else None,action="sign_in_denied"))
        db.commit()
        raise HTTPException(401, "Sign-in failed")
    db.add(SecurityEvent(member_id=user.id,action=action))
    raw = token_urlsafe(32)
    db.execute(delete(MemberSession).where(or_(MemberSession.until <= now(), MemberSession.member_id == user.id)))
    db.add(MemberSession(member_id=user.id, digest=sha256(raw.encode()).hexdigest(), until=now()+timedelta(hours=12)))
    db.commit()
    response.set_cookie(COOKIE, raw, httponly=True, samesite="strict", path=PATH, max_age=43200)
    return {"signed_in": True}


@router.post("/logout")
def logout(request: Request, response: Response, db: DB, user: User):
    db.add(SecurityEvent(member_id=user.id,action="logout"))
    db.delete(request.state.session)
    db.commit()
    response.delete_cookie(COOKIE, path=PATH)
    return {"signed_in": False}


class Profile(Input):
    name: str = Field(default="", max_length=100)
    goal: str = Field(default="", max_length=160)
    summary: str = Field(default="", max_length=1500)
    projects: str = Field(default="", max_length=5000)
    certifications: str = Field(default="", max_length=2000)
    achievements: str = Field(default="", max_length=3000)
    languages: str = Field(default="", max_length=600)
    alert_country: str = Field(default="", pattern="^(?:[a-zA-Z]{2})?$")
    alert_remote: bool = False
    education: str = Field(default="", max_length=3000)
    experience: str = Field(default="", max_length=8000)
    skills: str = Field(default="", max_length=2000)
    alerts: str = Field(default="", max_length=100)
    government_alerts: bool = False
    alert_district: str = Field(default="", max_length=100)
    notify: bool = False
    template: Literal["classic", "skills"] = "classic"


@router.put("/profile")
def profile(data: Profile, db: DB, user: User):
    user.profile = data.model_dump_json()
    db.commit()
    return data


@router.post("/erase")
def erase(data: Login, db: DB, user: User, response: Response):
    limit_attempt(reauth=True)
    salt, saved = user.verifier.split(".")
    if user.email != data.email.casefold() or not compare_digest(saved, verifier(data.passphrase, salt)):
        raise HTTPException(403, "Reauthentication required")
    db.delete(user)
    db.commit()
    response.delete_cookie(COOKIE, path=PATH)
    return {"deleted": True}


def entitlement(user):
    plan = user.plan if user.until and user.until > now() else "free"
    used = user.analyses if user.day == now().date() else 0
    default = {"free":3, "premium":25, "pro":100}[plan]
    configured = os.environ.get("JOBFINDER_LIMIT_" + plan.upper(), "")
    limit = int(configured) if re.fullmatch(r"[0-9]{1,6}", configured) else default
    return dict(plan=plan, until=user.until, trial_used=bool(user.trial_at),
                analysis_limit=limit, remaining=max(0, limit-used))


@router.post("/trial")
def trial(db: DB, user: User):
    if user.trial_at or entitlement(user)["plan"] != "free":
        raise HTTPException(409, "Trial unavailable")
    db.add(SecurityEvent(member_id=user.id,action="trial_started"))
    user.trial_at = now()
    user.plan, user.until = "premium", user.trial_at+timedelta(hours=24)
    db.commit()
    return entitlement(user)


class Checkout(Input):
    plan: Literal["premium", "pro"]
    reference: str = Field(pattern=r"^[a-zA-Z0-9-]{12,64}$")
    coupon: str = Field(default="", max_length=32)


@router.post("/sandbox")
def purchase(data: Checkout, db: DB, user: User):
    prior = db.scalar(select(SandboxOrder).where(SandboxOrder.member_id == user.id,
                                                  SandboxOrder.reference == data.reference))
    if prior:
        if (prior.plan, prior.coupon) != (data.plan, data.coupon):
            raise HTTPException(409, "Reference already used")
        return prior
    if data.coupon and data.coupon != "LOCAL10":
        raise HTTPException(422, "Invalid sandbox coupon")
    if entitlement(user)["plan"] not in ("free",data.plan):
        raise HTTPException(409, "Finish the current plan first")
    amount = {"premium":20000, "pro":49900}[data.plan]
    if data.coupon:
        amount = amount*90//100
    user.plan = data.plan
    user.until = max(now(),user.until or now()) + timedelta(days=30)
    order = SandboxOrder(member_id=user.id, amount=amount, until=user.until, **data.model_dump())
    db.add(SecurityEvent(member_id=user.id,action="sandbox_checkout"))
    db.add(order)
    db.commit()
    return order


@router.post("/sandbox/{key}/refund")
def refund(key: RecordId, db: DB, user: User):
    order = db.get(SandboxOrder, key)
    if not order or order.member_id != user.id:
        raise HTTPException(404, "Order unavailable")
    return simulate_refund(db,user,order,user)


def simulate_refund(db,user,order,actor):
    if not order.refunded_at:
        if user.until != order.until or order.until <= now():
            raise HTTPException(409, "Refund the latest active order first")
        db.add(SecurityEvent(member_id=actor.id,action="sandbox_refund" if actor.id==user.id else "operator_refund"))
        if actor.id!=user.id:
            db.add(SecurityEvent(member_id=user.id,action="sandbox_refunded_by_operator"))
        order.refunded_at = now()
        user.until = order.until - timedelta(days=30)
        db.commit()
    return order


def to_utc(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo:
            return parsed.astimezone(timezone.utc).replace(tzinfo=None)
    except (ValueError, OverflowError):
        pass
    raise HTTPException(422, "Specify date and time including timezone")


class Track(Input):
    job_id: RecordId
    stage: Literal["saved", "applied", "interview", "offer", "closed", "remove"]
    interview: str = Field(default="", max_length=40)
    notes: str = Field(default="", max_length=1000)


def available(request):
    return select(Job).where(_visibility_filter(request)).options(joinedload(Job.company), joinedload(Job.source))


@router.put("/tracker")
def track(data: Track, db: DB, user: User, request: Request):
    item = db.scalar(select(TrackedOpening).where(TrackedOpening.member_id == user.id,
                                                  TrackedOpening.job_id == data.job_id))
    if data.stage == "remove":
        if item:
            db.delete(item)
    else:
        if not db.scalar(available(request).where(Job.id == data.job_id)):
            raise HTTPException(404, "Opening unavailable")
        item = item or TrackedOpening(member_id=user.id, job_id=data.job_id)
        item.stage, item.interview, item.notes = data.stage, to_utc(data.interview), data.notes
        db.add(item)
    db.commit()
    return {"updated": True}


class Ticket(Input):
    subject: str = Field(min_length=2, max_length=120)
    message: str = Field(min_length=4, max_length=2000)


@router.post("/support")
def support(data: Ticket, db: DB, user: User):
    case = SupportCase(member_id=user.id, **data.model_dump())
    db.add(case)
    db.commit()
    return case


@router.get("/me")
def me(db: DB, user: User, request: Request):
    profile = Profile.model_validate_json(user.profile)
    tracking = []
    openings = select(Job.id, Job.deadline).where(_visibility_filter(request)).subquery()
    rows = select(TrackedOpening, openings.c.id, openings.c.deadline).outerjoin(
        openings, openings.c.id == TrackedOpening.job_id).where(
        TrackedOpening.member_id == user.id).order_by(
        TrackedOpening.interview.asc().nullslast(), TrackedOpening.id.desc())
    for row, job_id, deadline in db.execute(rows):
        due = bool(profile.notify and deadline and row.stage != "closed"
                   and deadline <= now().date()+timedelta(days=3))
        tracking.append(dict(job_id=row.job_id, stage=row.stage, notes=row.notes, interview=row.interview,
                             reminder=due, available=bool(job_id)))
    alerts = []
    if profile.notify and (profile.alerts or profile.government_alerts or profile.alert_country or profile.alert_remote):
        matches = select(Job.id).where(_visibility_filter(request))
        if profile.government_alerts:
            matches = matches.join(GovernmentNotice).where(GovernmentNotice.status == "active", Job.country == "IN")
            if profile.alert_district:
                matches = matches.where(func.lower(func.json_extract(
                    GovernmentNotice.payload, "$.district")) == profile.alert_district.strip().lower())
        if profile.alert_country:
            matches=matches.where(Job.country==profile.alert_country.upper())
        if profile.alert_remote:
            matches=matches.where(Job.work_mode=="remote")
        if profile.alerts:
            matches = matches.where(Job.title.icontains(profile.alerts, autoescape=True))
        alerts = list(db.scalars(matches.order_by(Job.created_at.desc(), Job.id.desc()).limit(8)))
    return dict(email=user.email, profile=profile, operator=user.operator, access=entitlement(user),
                tracking=tracking, alerts=alerts,
                orders=list(db.scalars(select(SandboxOrder).where(SandboxOrder.member_id == user.id)
                                       .order_by(SandboxOrder.id.desc()))),
                cases=list(db.scalars(select(SupportCase).where(SupportCase.member_id == user.id))))


class Analysis(Input):
    description: str = Field(min_length=12, max_length=12000)
    role: str = Field(min_length=2, max_length=120)


def terms(value):
    skip = set("and are this that with you your the will our into about from role have for job their applicant company years work".split())
    return Counter(w for w in re.findall(r"[\w][\w+#.-]{1,39}", value.casefold()) if w not in skip and not w.isdigit())


@router.post("/analysis")
def analyze(data: Analysis, user: User, db: DB, request: Request):
    """Explicitly requested local term-frequency matching. Never transmit candidate information."""
    profile = Profile.model_validate_json(user.profile)
    resume=" ".join([profile.experience,profile.skills,profile.education,profile.summary,
                      profile.projects,profile.certifications,profile.achievements,profile.languages])
    cv = terms(resume)
    if not cv:
        raise HTTPException(422, "Save your skills, education or experience first")
    if not entitlement(user)["remaining"]:
        raise HTTPException(429, "Daily analysis quota reached")
    target = terms(data.description)
    if not target:
        raise HTTPException(422, "Enter a more specific job description")
    matched = [w for w, _ in target.most_common() if w in cv][:16]
    gaps = [w for w, _ in target.most_common() if w not in cv][:12]
    # Maintain a bounded top ten over the most recent accessible listings.
    from heapq import nlargest
    recent = select(Job.id, Job.title, Job.skills, Job.job_category).where(_visibility_filter(request)).order_by(
        Job.created_at.desc()).limit(2000)
    vector = cv + terms(profile.goal)
    # Learn term weights from the currently visible corpus only. Keep a bounded vocabulary
    # for the member and stream the rows again inside this same transaction.
    df=Counter()
    size=0
    def documents():
        for row in db.execute(recent.execution_options(yield_per=100)):
            yield row.id,terms(" ".join((row.title,row.skills or "",row.job_category or "")))
    for _,features in documents():
        size+=1
        df.update(features.keys())
    def weighted(counts):
        return {word:(1+log(n))*(1+log((1+size)/(1+df[word]))) for word,n in counts.items()}
    query=weighted(vector)
    length=sqrt(sum(v*v for v in query.values()))
    def scores():
        for job_id,words in documents():
            shared=words.keys() & query.keys()
            if not shared:
                continue
            features=weighted(words)
            products={word:query[word]*features[word] for word in shared}
            score=sum(products.values())/(length*sqrt(sum(v*v for v in features.values())))
            reasons=sorted(shared,key=lambda w:(-products[w],w))[:5]
            yield round(100*score,1),job_id,reasons
    matches = [dict(score=s, job_id=i,reasons=why) for s,i,why in nlargest(10, scores())]
    if user.day != now().date():
        user.analyses, user.day = 0, now().date()
    user.analyses += 1
    db.commit()
    keyword = (matched or gaps or [data.role])[0]
    letter = f"Dear hiring team,\n\nI am applying for the {data.role} position."
    if profile.experience:
        letter += "\n\n" + profile.experience[:1400]
    if profile.skills:
        letter += "\n\nMy relevant skills include " + profile.skills[:400] + "."
    letter += "\n\nI would welcome a conversation about your priorities for this role.\n\n" + profile.name
    checks = []
    if not re.search(r"\d",profile.experience+profile.achievements+profile.projects):
        checks.append("Where verifiable, describe a result with its scale or quantity.")
    if len(resume.split())<80:
        checks.append("Add context about relevant projects, responsibilities and outcomes.")
    if any(len(line)>350 for line in profile.experience.splitlines()):
        checks.append("Break long experience paragraphs into short achievement statements.")
    if re.search(r"[│┃▏]|\t",resume):
        checks.append("Check the reading order of column separators in a plain text export.")
    if not profile.goal:
        checks.append("Name the role you are targeting.")
    # Extractive suggestions quote only the member's own evidence. Never invent achievements.
    statements=[s.strip() for block in (profile.summary,profile.projects,profile.experience,profile.achievements) for s in block.splitlines() if len(s.strip())>=12]
    examples=sorted((s for s in dict.fromkeys(statements) if terms(s).keys() & target.keys()),
                    key=lambda s:-sum(query.get(w,0) for w in terms(s) if w in target))[:3]
    return dict(examples=examples,checks=checks,words=len(resume.split()),coverage=round(100*len(set(cv)&set(target))/len(target)), matched=matched, gaps=gaps,
                missing_sections=[key for key in ("name","education","skills","experience") if not getattr(profile,key)],
                letter=letter, recommendations=matches,
                questions=[f"Why are you interested in the {data.role} role?",
                           f"Describe a decision you made involving {keyword}. What trade-offs did you consider?",
                           "Tell me about a setback. What did you change and how did you measure the result?"],
                roadmap=[f"Check whether {word} is required. If relevant, practice it in a small project and document the outcome."
                         for word in gaps[:3]])


@router.get("/resume.docx")
def document(user: User):
    from io import BytesIO
    from xml.sax.saxutils import escape
    from zipfile import ZipFile, ZIP_DEFLATED
    p = Profile.model_validate_json(user.profile)
    fields = ["skills","experience","education"] if p.template == "skills" else ["experience","education","skills"]
    fields=["summary",*fields,"projects","achievements","certifications","languages"]
    lines = [p.name, user.email, p.goal]
    for field in fields:
        if getattr(p, field):
            lines.extend([field.upper(), *getattr(p,field).splitlines()])
    body = "".join('<w:p><w:r><w:t>' + escape(re.sub(r'[\x00-\x1f]', ' ', line)) +
                   '</w:t></w:r></w:p>' for line in lines if line)
    buffer = BytesIO()
    schema = "http://schemas.openxmlformats.org/"
    with ZipFile(buffer, "w", ZIP_DEFLATED) as doc:
        doc.writestr("[Content_Types].xml", f'<Types xmlns="{schema}package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        doc.writestr("_rels/.rels", f'<Relationships xmlns="{schema}package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{schema}officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        doc.writestr("word/document.xml", f'<w:document xmlns:w="{schema}wordprocessingml/2006/main"><w:body>{body}</w:body></w:document>')
    return Response(buffer.getvalue(), media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    headers={"Content-Disposition": 'attachment; filename="resume.docx"'})


@router.get("/office")
def office(db: DB, user: Operator):
    orders = select(SandboxOrder).where(SandboxOrder.refunded_at.is_(None))
    return dict(articles=list(db.scalars(select(Article).order_by(Article.id.desc()).limit(100))),
                cases=list(db.scalars(select(SupportCase).order_by(SupportCase.id.desc()).limit(100))),
                members=[dict(id=m.id, email=m.email, disabled=m.disabled, plan=entitlement(m)["plan"])
                         for m in db.scalars(select(Member).order_by(Member.id.desc()).limit(100))],
                accounts=db.scalar(select(func.count(Member.id))),
                trials=db.scalar(select(func.count(Member.trial_at))),
                customers=db.scalar(orders.with_only_columns(func.count(SandboxOrder.member_id.distinct()))),
                simulated_paise=db.scalar(orders.with_only_columns(func.sum(SandboxOrder.amount))) or 0)


class Reply(Input):
    stage: Literal["open", "reviewing", "resolved"]
    response: str = Field(max_length=2000)


@router.put("/office/cases/{key}")
def reply(key: RecordId, data: Reply, db: DB, user: Operator):
    case = db.get(SupportCase, key)
    if not case:
        raise HTTPException(404, "Case unavailable")
    case.stage, case.response = data.stage, data.response
    db.add(SecurityEvent(member_id=user.id,action="case_"+data.stage))
    db.commit()
    return case


@router.post("/office/accounts/{key}/{action}")
def manage(key: RecordId, action: Literal["disable", "enable"], db: DB, user: Operator):
    target = db.get(Member, key)
    if not target or target.operator:
        raise HTTPException(409, "Only ordinary member accounts may be managed here")
    target.disabled = action == "disable"
    db.add(SecurityEvent(member_id=user.id,action="account_"+action))
    db.execute(delete(MemberSession).where(MemberSession.member_id == key))
    db.commit()
    return {"disabled": target.disabled}


class Draft(Input):
    title: str = Field(min_length=4,max_length=140)
    slug: str = Field(pattern="^[a-z0-9]+(-[a-z0-9]+)*$",max_length=100)
    topic: Literal["career", "company", "interview", "resume"]
    body: str = Field(min_length=40,max_length=30000)


@router.put("/office/article")
def write(data: Draft, db: DB, user: Operator):
    item = db.scalar(select(Article).where(Article.slug == data.slug)) or Article()
    item.title, item.slug, item.topic, item.body = data.title, data.slug, data.topic, data.body
    item.stage, item.release = "draft", None
    db.add(item)
    db.add(SecurityEvent(member_id=user.id,action="article_draft"))
    db.commit()
    return item


class Transition(Input):
    action: Literal["review", "release", "withdraw"]
    release: str = Field(default="", max_length=40)


@router.post("/office/article/{key}")
def change(key: RecordId, data: Transition, db: DB, user: Operator):
    item = db.get(Article, key)
    if not item:
        raise HTTPException(404, "Unknown article")
    if data.action == "review" and item.stage == "draft":
        item.stage = "reviewed"
    elif data.action == "release" and item.stage == "reviewed":
        item.stage, item.release = "scheduled", to_utc(data.release) or now()
    elif data.action == "withdraw":
        item.stage, item.release = "draft", None
    else:
        raise HTTPException(409, "Review the current draft before release")
    db.add(SecurityEvent(member_id=user.id,action="article_"+data.action))
    db.commit()
    return item


@router.get("/articles")
def articles(db: DB):
    query = select(Article).where(Article.stage == "scheduled", Article.release <= now())
    return [dict(slug=a.slug, title=a.title, topic=a.topic, release=a.release)
            for a in db.scalars(query.order_by(Article.release.desc()).limit(250))]


@router.get("/articles/{slug}")
def article(slug: str, db: DB):
    item = db.scalar(select(Article).where(Article.slug == slug, Article.stage == "scheduled", Article.release <= now()))
    if not item:
        raise HTTPException(404, "Guide unavailable")
    return item


@router.get("/session")
def current_session(request: Request, db: DB):
    try:
        user = identity(request, db)
    except HTTPException as exc:
        if exc.status_code == 401:
            return None
        raise
    return me(db, user, request)

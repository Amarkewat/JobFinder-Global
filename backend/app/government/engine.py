"""Reviewed issuer profiles, persistent input queue and private notice lifecycle."""
import hashlib
import json
import re
from datetime import date, datetime, timedelta, time
from urllib.parse import unquote, urlsplit
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func, select

from ..automation.catalog import SWEDEN
from ..automation.feeds import digest, valid_destination
from ..database import now
from ..discovery.india_geo import STATE_ALIASES
from ..discovery.job_importer import try_activate_local_job
from ..models import AppSettings, Company, GovernmentNotice, GovernmentReview, Job, Source
from ..review import log
from ..safety import is_host_blocked, local_display_permitted, manual_local_display_permitted, website
from .maharashtra import WRITTEN, DISTRICTS
from .registry import PORT, PORT_POLICY, GOA, GOA_POLICY, TAX, TAX_POLICY, PIB, PIB_POLICY, PIB_RSS, PIB_FEEDS, SSB, SSB_APPLICATION, SSB_POLICY

TAGS = {"central", "state", "psu", "banking", "railway", "defence", "police", "teaching",
        "healthcare", "judiciary", "municipal", "apprenticeship", "contract", "university",
        "mpsc", "ssc", "upsc", "talathi", "zilla_parishad", "education"}
DEGREES = {"10th Pass", "12th Pass", "ITI", "Diploma", "Graduate", "Postgraduate", "PhD"}
# Never accept an issuer, employer or application domain solely from extracted text.
PROFILES = {
    PORT: ("Mumbai Port Authority", "Maharashtra", "central", PORT_POLICY, "https://mumbaiport.gov.in/",
           {"mumbaiport.gov.in"}),
    GOA: ("Goa Staff Selection Commission", "Goa", "state", GOA_POLICY, "https://gssc.goa.gov.in/",
          {"gssc.goa.gov.in", "cbes.goa.gov.in"}),
    SSB: ("Sashastra Seema Bal", None, "central", SSB_POLICY, "https://recruitment.ssb.gov.in/",
          {"recruitment.ssb.gov.in"}),
    PIB: ("Union Public Service Commission", None, "central", PIB_POLICY, "https://upsc.gov.in/",
          {"www.pib.gov.in", "upsc.gov.in", "upsconline.nic.in"}),
    TAX: ("Income Tax Department", None, "central", TAX_POLICY, "https://www.incometaxindia.gov.in/",
          {"www.incometaxindia.gov.in", "wm.incometaxindia.gov.in"}),
}
PROFILES[PIB_RSS] = (*PROFILES[PIB][:3], PIB_FEEDS, *PROFILES[PIB][4:])
IST = ZoneInfo("Asia/Kolkata")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, str_max_length=3000)


class Post(Strict):
    name: str = Field(min_length=2, max_length=180)
    department: str | None = None
    vacancies: int | None = Field(None, ge=1, le=10000000)
    categories: dict[str, int] = Field(default_factory=dict, max_length=60)
    qualifications: list[str] = Field(default_factory=list)
    criteria: str | None = None
    experience: str | None = None
    min_age: int | None = Field(None, ge=0, le=100)
    max_age: int | None = Field(None, ge=0, le=100)
    relaxation: str | None = None
    pay: str | None = None

    @model_validator(mode="after")
    def bounds(self):
        if self.min_age is not None and self.max_age is not None and self.min_age > self.max_age:
            raise ValueError("Invalid age range")
        if any(v < 0 for v in self.categories.values()) or (
                self.vacancies and sum(self.categories.values()) > self.vacancies):
            raise ValueError("Check category counts. Do not add horizontal reservations twice.")
        if not set(self.qualifications) <= DEGREES:
            raise ValueError("Use the supported education labels and put specifics in criteria")
        return self


class Notice(Strict):
    advertisement: str = Field(min_length=2, max_length=110)
    issuer: str
    action: str = Field(default="new", pattern="^(new|extension|corrigendum|cancelled)$")
    title: str | None = Field(None, max_length=180)
    country: str = Field(default="IN", pattern="^[A-Z]{2}$")
    state: str | None = None
    district: str | None = None
    start: date | None = None
    posted: date
    deadline: date | None = None
    closes_ist: str | None = Field(None, pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$")
    exam: date | None = None
    fees: str | None = None
    selection: str | None = None
    website: str
    pdf: str
    application: str | None = None
    tags: list[str] = Field(default_factory=list)
    total: int | None = Field(None, gt=0)
    posts: list[Post] = Field(default_factory=list, max_length=150)
    evidence: str = Field(min_length=5, max_length=1200)
    amendment_pdf: str | None = None
    amendment_date: date | None = None
    field_evidence: dict[str, str] = Field(default_factory=dict, max_length=2400)
    document_hash: str | None = Field(None, pattern="^[a-f0-9]{64}$")

    @model_validator(mode="after")
    def validate_content(self):
        if not set(self.tags) <= TAGS:
            raise ValueError("Unrecognized recruitment type")
        if self.state and self.country == "IN":
            if self.state.lower() not in STATE_ALIASES:
                raise ValueError("Check Indian state or union territory")
            self.state = STATE_ALIASES[self.state.lower()]
        if self.action in ("new", "corrigendum"):
            # A first-party release can confirm a recruitment without listing the roles.
            bulletin = self.pdf.startswith(PIB + "PressReleasePage.aspx?") and not self.total
            if not (self.title and self.application and (self.posts or bulletin) and self.deadline):
                raise ValueError("Title, application URL, dated deadline and post details required")
            if len({(p.name.casefold(), (p.department or "").casefold()) for p in self.posts}) != len(self.posts):
                raise ValueError("Duplicate post. Distinguish departments.")
            subtotal = sum(p.vacancies or 0 for p in self.posts)
            if self.posts and all(p.vacancies for p in self.posts):
                if self.total and self.total != subtotal:
                    raise ValueError("Vacancy counts do not reconcile")
                self.total = subtotal
            elif self.total and subtotal > self.total:
                raise ValueError("Post counts exceed total")
        if self.action == "extension" and not self.deadline:
            raise ValueError("Missing revised deadline")
        if self.deadline and max(self.start or self.posted, self.posted) > self.deadline:
            raise ValueError("Invalid application window")
        return self


def profile(src):
    if src.url in WRITTEN:
        issuer, group, _, _ = WRITTEN[src.url]
        return issuer, "Maharashtra", group, src.permission.evidence_url, "https://"+src.host+"/", {src.host}
    return PROFILES[src.url]


def permitted(db, src):
    if not src or not src.permission or src.host != urlsplit(src.url).hostname:
        return False
    if src.url in WRITTEN:
        p = src.permission
        if (src.kind != "official" or src.country != "IN" or src.permitted_method != "manual_only"
                or p.evidence_quality != "explicit_written" or p.collection_allowed or not p.attribution_requirements):
            return False
    elif src.url not in PROFILES:
        return False
    rights = manual_local_display_permitted() if src.url in (GOA, PIB, SSB, PORT) or src.url in WRITTEN else local_display_permitted()
    return bool(src.enabled and src.status == "approved" and src.permission
                and src.permission.evidence_url == profile(src)[3]
                and not is_host_blocked(db, src.host)
                and db.scalar(select(Source.id).where(Source.id == src.id, rights)))


def validate(db, src, doc):
    if doc.amendment_pdf or doc.amendment_date:
        raise ValueError("Amendment metadata is managed by the notice queue")
    if not permitted(db, src):
        raise ValueError("No current private grant for this issuer")
    issuer, state, group, _, homepage, hosts = profile(src)
    if src.url in WRITTEN:
        _, _, expected, tag = WRITTEN[src.url]
        if (tag not in doc.tags or (expected and doc.district != expected)
                or (doc.district and doc.district not in DISTRICTS) or not doc.document_hash
                or any(urlsplit(u).query for u in (doc.pdf,doc.application or doc.pdf))):
            raise ValueError("Check written grant, document hash, district, category and exact official routes")
    if (doc.issuer != issuer or doc.website != homepage or (state and state != doc.state)
            or doc.country != "IN" or doc.posted > datetime.now(IST).date()):
        raise ValueError("Issuer, jurisdiction, website or date mismatch")
    if group not in doc.tags or ({"state", "central"} - {group}) & set(doc.tags):
        raise ValueError("Check government level")
    for url in (doc.pdf, doc.application or doc.pdf, doc.website):
        host = urlsplit(website(url)).hostname
        if host not in hosts or is_host_blocked(db, host) or re.search(
                r"(?i)(?:\\|\.\.|%|[\x00-\x20]|https?:|//|[?&](?:url|next|target|redirect)=)", unquote(url[8:])):
            raise ValueError("Unapproved official link")
    if src.url in (PIB, PIB_RSS):
        if (not re.fullmatch(re.escape(PIB) + r"PressReleasePage\.aspx\?PRID=[0-9]{6,9}&lang=[12]&reg=48", doc.pdf)
                or doc.application not in (None, "https://upsconline.nic.in/")
                or set(doc.tags) != {"upsc", "central"} or doc.state or doc.district):
            raise ValueError("Only reviewed UPSC bulletins and the official application portal")
    elif src.url == PORT:
        # This shared first-party board carries other employers too. Reject cross-posts,
        # personal redirects, unrelated agencies and unnumbered announcements.
        if (doc.pdf != PORT or doc.application not in (None, PORT) or doc.district
                or not re.fullmatch(r"GAD/P/RECT-[^/\s]{1,26}/[0-9]{3,6}",doc.advertisement)
                or not set(doc.tags) <= {"central","healthcare"}):
            raise ValueError("Only numbered Mumbai Port Authority recruitment on the official board")
    elif src.url == SSB:
        if (doc.pdf != SSB or doc.application not in (None, SSB_APPLICATION)
                or doc.state or doc.district or not re.search(r"(^|/)SSB/",doc.advertisement,re.I)):
            raise ValueError("Use the reviewed SSB bulletin and its official instructions")
    elif not urlsplit(doc.pdf).path.lower().endswith(".pdf"):
        raise ValueError("An official notice PDF is required")
    if src.url == GOA and (not doc.pdf.startswith("https://gssc.goa.gov.in/docs/recruitment/")
            or (doc.application and doc.application not in ("https://cbes.goa.gov.in/advertisement", homepage))):
        raise ValueError("Unreviewed commission route")
    if not re.search(r"\d", doc.advertisement):
        raise ValueError("Check advertisement identifier")
    number = re.sub(r"(?i)^(?:advt|advertisement)\.?\s*(?:no\.?)?\s*", "", doc.advertisement)
    number = re.sub(r"(?i)\bof(?: year)?\b", "/", number)
    key = "/".join(str(int(x)) if x.isdecimal() else x for x in re.findall(r"[^\W_]+", number.casefold()))
    return f"{doc.country}:{issuer.casefold()}:{key}"


def submit(db, src, doc, queued=True):
    validate(db, src, doc)
    data = json.dumps(doc.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
    fingerprint = hashlib.sha256(data.encode()).hexdigest()
    review = GovernmentReview(source_id=src.id, payload=data, digest=fingerprint,
        permission_digest=digest(src.permission), stage="queued" if queued else "review")
    db.add(review)
    db.flush()
    return review


def expire_at(doc):
    if doc.closes_ist:
        return datetime.combine(doc.deadline, time.fromisoformat(doc.closes_ist), tzinfo=IST).astimezone(
            ZoneInfo("UTC")).replace(tzinfo=None)
    # Date-only Indian deadlines remain open through the last local calendar day.
    return datetime.combine(doc.deadline + timedelta(days=1), time.min, tzinfo=IST).astimezone(
        ZoneInfo("UTC")).replace(tzinfo=None)


def process(db, row):
    src = db.get(Source, row.source_id)
    doc = Notice.model_validate_json(row.payload)
    key = validate(db, src, doc)
    if digest(src.permission) != row.permission_digest:
        raise ValueError("Permission changed. Recheck evidence.")
    record = db.scalar(select(GovernmentNotice).where(GovernmentNotice.identity == key))
    if doc.document_hash:
        previous = db.scalar(select(GovernmentNotice).where(
            func.json_extract(GovernmentNotice.payload, "$.document_hash") == doc.document_hash))
        if previous and previous.identity != key:
            raise ValueError("Document already belongs to another advertisement")
    if record and doc.action == "new":
        previous_doc = Notice.model_validate_json(record.payload)
        if previous_doc == doc:
            return "duplicate"
    if record and (record.digest == row.digest or doc.action == "new"):
        if record.digest == row.digest:
            return "duplicate"
        raise ValueError("Changed advertisement. Review a corrigendum or withdrawal.")
    current = now()
    if record:
        job = record.job
        if (job.source_id != src.id or job.visibility_scope != "private_local"
                or record.status == "cancelled" or job.state not in ("verified", "expired")):
            raise ValueError("Inactive or conflicting original")
        old = Notice.model_validate_json(record.payload)
        if doc.posted < (old.amendment_date or old.posted):
            raise ValueError("Out of order amendment")
        if doc.action == "cancelled":
            record.status, record.checked, record.digest = "cancelled", current, row.digest
            job.state, job.local_published_at = "archived", None
            log(db, "job", job.id, "government_cancelled", "verified", "archived")
            return "cancelled"
        amendment_date = doc.posted
        if doc.action == "extension":
            if doc.deadline <= old.deadline:
                raise ValueError("Extension must advance the deadline")
            doc = old.model_copy(update=dict(deadline=doc.deadline, closes_ist=doc.closes_ist, evidence=doc.evidence,
                field_evidence={**old.field_evidence, **{"amendment."+k:v for k,v in doc.field_evidence.items()}},
                action=doc.action, document_hash=doc.document_hash))
        else:
            doc.posted = old.posted
        job.state = "pending"
    else:
        if doc.action != "new":
            raise ValueError("Unmatched amendment")
        # SSB's first-party board uses a shared URL for individually numbered notices.
        if src.url not in (SSB,PORT) and db.scalar(select(GovernmentNotice.id).where(
                func.json_extract(GovernmentNotice.payload, "$.pdf") == doc.pdf)):
            raise ValueError("Notification URL already in use")
        company = db.scalar(select(Company).where(Company.name == doc.issuer))
        if company and (company.sector != "government" or company.country != doc.country
                        or company.official_domain != urlsplit(doc.website).hostname):
            raise ValueError("Employer identity conflict")
        if not company:
            company = Company(name=doc.issuer, sector="government", country=doc.country,
                industry="government", official_domain=urlsplit(doc.website).hostname,
                website=doc.website, discovery_source="official_notice", verification_evidence=doc.pdf,
                company_status="verified", website_status="verified", last_verified_at=current)
            db.add(company)
        job = Job(company=company, source=src, state="pending", visibility_scope="private_local",
                  work_mode="unknown", is_fresher=False,
                  ingestion_method="government_manual" if src.url in (GOA, PIB, SSB, PORT) or src.url in WRITTEN else "government_rss")
        record = GovernmentNotice(identity=key, job=job, status="active")
        db.add(record)
    if doc.start and doc.start > datetime.now(IST).date():
        raise ValueError("Application window has not opened")
    if expire_at(doc) <= current:
        raise ValueError("Expired deadline")
    payload = doc.model_dump(mode="json")
    if record.id and doc.action == "corrigendum":
        payload["amendment_date"] = amendment_date.isoformat()
    if record.id and doc.action == "extension":
        # Retain the original notice URL and the official extension evidence independently.
        amendment = json.loads(row.payload)
        payload["amendment_pdf"] = amendment["pdf"]
        payload["amendment_date"] = amendment_date.isoformat()
    record.payload = json.dumps(payload,ensure_ascii=False)
    record.digest, record.checked = row.digest, current
    job.requisition_id, job.title, job.country = doc.advertisement, doc.title, doc.country
    job.location_state, job.location_city = doc.state, None
    job.location = ", ".join(x for x in (doc.district, doc.state, doc.country) if x)
    job.employment_type = "Contract" if "contract" in doc.tags else "Apprenticeship" if "apprenticeship" in doc.tags else "Unspecified"
    job.qualification = ", ".join(sorted({q for p in doc.posts for q in p.qualifications})) or None
    job.description = " · ".join([doc.title, doc.advertisement] + [
        " ".join(filter(None, (p.name, p.department))) for p in doc.posts])
    job.posted_at = datetime.combine(doc.posted, time.min, tzinfo=IST).astimezone(ZoneInfo("UTC")).replace(tzinfo=None)
    job.deadline, job.expires_at, job.vacancy_count = doc.deadline, expire_at(doc), doc.total
    job.apply_url, job.apply_host = doc.application, urlsplit(doc.application).hostname
    job.source_url, job.source_evidence = src.url, doc.pdf
    job.last_checked_at = job.verified_at = current
    db.flush()
    if not try_activate_local_job(db, job, actor="government_local_verify"):
        raise ValueError("Record failed local freshness or visibility checks")
    job.generated_summary = job.description
    return "activated" if doc.action == "new" else "updated"


def drain(db, limit=3):
    cfg = db.get(AppSettings, 1)
    if cfg.emergency_stop or cfg.local_automation != "running":
        return
    rows = db.scalars(select(GovernmentReview).where(GovernmentReview.stage == "queued",
        GovernmentReview.due <= now()).order_by(GovernmentReview.id).limit(limit)).all()
    for row in rows:
        try:
            incoming = Notice.model_validate_json(row.payload)
        except ValueError:
            row.stage, row.reason = "review", "Recheck the queued notice fields"
            continue
        if incoming.action == "new" and incoming.start and incoming.start > datetime.now(IST).date():
            row.due = datetime.combine(incoming.start,time.min,tzinfo=IST).astimezone(
                ZoneInfo("UTC")).replace(tzinfo=None)
            continue
        row.attempts += 1
        try:
            with db.begin_nested():
                row.stage = process(db, row)
        except ValueError as error:
            row.stage, row.reason = "review", str(error)[:220]
        except Exception as error:
            row.reason = type(error).__name__
            if row.attempts < 3:
                row.due = now() + timedelta(minutes=2 ** row.attempts)
                continue
            row.stage = "failed"
        row.processed = now()


# Only exact municipal employers on the reviewed Swedish agency feed. No substring or portal heuristic.
MUNICIPALITIES = {x.casefold() + " kommun" for x in (
    "Göteborgs", "Örebro", "Varbergs", "Stockholms", "Järfälla", "Sollentuna", "Malmö", "Solna")}


def classify_municipal(db, job):
    company = job.company
    if (job.source_url != SWEDEN or job.source.url != SWEDEN or job.country != "SE"
            or job.ingestion_method != "scheduled_api" or not valid_destination(SWEDEN, job.apply_url)
            or company.name.casefold() not in MUNICIPALITIES or company.discovery_source != "job_extraction"
            or company.company_status != "discovered" or company.sector != "private"
            or db.scalar(select(Job.id).where(Job.company_id == company.id,
                (Job.country != "SE") | (Job.source_id != job.source_id)))):
        return False
    company.sector = "government"
    company.verification_evidence = "Swedish municipal employer name, JobSearch SE · https://skr.se/kommunerochregioner/lansregister.8283.html"
    log(db, "company", company.id, "municipal_employer", "private", "government")
    return True

from datetime import date, datetime, timedelta
from collections import Counter
import ipaddress
import json
import re
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Request
from sqlalchemy import case, func, literal, or_, select, text, tuple_
from sqlalchemy.orm import joinedload

from .automation.feeds import day_start
from .common import DB, Pages, Search, paginate, require
from .data.candidate_sources import build_external_search_links
from .database import now
from .discovery.india_geo import INDIAN_STATES_AND_UTS, INDUSTRIES
from .extraction.normalizer import JOB_CATEGORIES
from .models import AppSettings, CareerSite, Company, Job, Message, GovernmentNotice
from .safety import local_visible, visible
from .schemas import Category, Country, Industry, MessageIn, RecordId

router = APIRouter(prefix="/api/v1", tags=["Discovery"])


def _is_loopback_host_header(raw: str) -> bool:
    for item in raw.split(","):
        host = item.strip().lower()
        if not host:
            continue
        if host.startswith("[") and "]" in host:
            host = host[1 : host.index("]")]
        elif ":" in host and host.count(":") == 1:
            host = host.split(":", 1)[0]
        if host not in ("localhost", "127.0.0.1", "::1"):
            return False
    return True


def _is_loopback_ip_header(raw: str) -> bool:
    for item in raw.split(","):
        token = item.strip().strip('"').strip("[]")
        if not token:
            continue
        if token.lower() == "localhost":
            continue
        if ":" in token and token.count(":") == 1 and "." in token:
            token = token.split(":", 1)[0]
        try:
            if not ipaddress.ip_address(token).is_loopback:
                return False
        except ValueError:
            return False
    return True


def _is_localhost_request(request: Request) -> bool:
    """Permit private_local listings strictly on direct loopback or local Next.js loopback proxy requests."""
    if not request.client or request.client.host not in ("127.0.0.1", "::1", "localhost"):
        return False
    if (request.url.hostname or "").lower() not in ("localhost", "127.0.0.1", "::1"):
        return False
    xf_host = request.headers.get("x-forwarded-host", "")
    if xf_host and not _is_loopback_host_header(xf_host):
        return False
    xf_for = request.headers.get("x-forwarded-for", "")
    if xf_for and not _is_loopback_ip_header(xf_for):
        return False
    fwd = request.headers.get("forwarded", "")
    if fwd:
        for seg in fwd.split(","):
            for part in seg.split(";"):
                k, _, v = part.strip().partition("=")
                k = k.lower()
                v = v.strip().strip('"')
                if k == "host" and not _is_loopback_host_header(v):
                    return False
                if k == "for" and not _is_loopback_ip_header(v):
                    return False
    return True


def _visibility_filter(request: Request, scope: str = "auto"):
    if scope != "public" and _is_localhost_request(request):
        return or_(visible(), local_visible())
    return visible()


# Company.sector historically defaults to private even when an aggregator provides no sector.
# Show an unclassified employer unless we have independent evidence or an explicit legal form.
_CORPORATE = r"(?i)\b(?:gmbh|ltd|inc|llc|limited|pvt|plc|corp|aktiebolag|sarl|pty)\b"


def sector_label(company):
    if (company.discovery_source == "job_extraction" and company.company_status == "discovered"
            and company.sector == "private" and not re.search(_CORPORATE, company.name)):
        return "unclassified"
    return company.sector


def sector_field():
    return case(((Company.discovery_source == "job_extraction") & (Company.company_status == "discovered")
                 & (Company.sector == "private") & ~Company.name.regexp_match(_CORPORATE), "unclassified"),
                else_=Company.sector)


def company_visibility(request, scope):
    if scope != "public" and _is_localhost_request(request):
        return literal(True)
    return or_(Company.discovery_source.is_(None), Company.discovery_source.not_in(("job_extraction", "official_notice")),
               Company.id.in_(select(Job.company_id).where(visible())))


def listing(job: Job) -> dict:
    from .government.registry import PORT
    recruitment = None
    if job.visibility_scope == "private_local" and job.ingestion_method in ("government_manual","government_rss") and job.notice:
        recruitment = json.loads(job.notice.payload)
        recruitment.pop("document_hash", None)
        recruitment.pop("field_evidence", None)
    return {
        **({"recruitment": recruitment} if recruitment else {}),
        **{
            key: getattr(job, key)
            for key in (
                "id",
                "title",
                "location",
                "country",
                "work_mode",
                "employment_type",
                "is_fresher",
                "description",
                "apply_url",
                "deadline",
                "published_at",
                "company_id",
                "requisition_id",
                "location_state",
                "location_city",
                "salary_min",
                "salary_max",
                "salary_currency",
                "salary_text",
                "qualification",
                "experience_text",
                "experience_min_years",
                "experience_max_years",
                "skills",
                "graduation_batch",
                "vacancy_count",
                "posted_at",
                "required_qualification",
                "preferred_qualification",
                "eligibility_countries",
                "remote_scope",
                "source_url",
                "verified_at",
                "local_published_at",
                "visibility_scope",
                "job_category",
                "ingestion_method",
                "generated_summary",
            )
        },
        # Private or automated releases display generated factual summaries + source attribution.
        "description": job.generated_summary if (job.source_references or job.visibility_scope == "private_local") and job.generated_summary else job.description,
        "discovered_at": job.created_at,
        "attribution_url": None if job.source_url == PORT else job.apply_url if job.ingestion_method in ("public_api", "scheduled_api") else job.source_url,
        "is_local_only": job.visibility_scope == "private_local",
        "company_name": job.company.name,
        "sector": sector_label(job.company),
        "source_name": job.source.name if job.source else None,
    }


def _query_jobs(
    db: DB,
    pages: Pages,
    vis_filter,
    *,
    q: str = "",
    location: str = "",
    category: Category | None = None,
    company_id: int | None = None,
    ids: list[int] | None = None,
    state: str = "",
    city: str = "",
    country: str | None = None,
    eligible_in: Country | None = None,
    exp_min: int | None = None,
    exp_max: int | None = None,
    fresher_only: bool | None = None,
    experienced_only: bool | None = None,
    employment_type: str = "",
    job_category: str = "",
    qualification: str = "",
    cursor: str | None = None,
    salary_min: float | None = None,
    salary_max: float | None = None,
    currency: str | None = None,
    posted_since: date | None = None,
    date_basis: Literal["posted", "discovered"] = "posted",
    industry: Industry | None = None,
    closing_soon: bool = False,
    recent_days: int | None = None,
    age: int | None = None,
    recruitment: str = "",
    district: str = "",
    sector: Literal["government", "private"] | None = None,
    work_mode: Literal["onsite", "hybrid", "remote"] | None = None,
):
    sort_ts = func.coalesce(Job.published_at, Job.local_published_at, Job.posted_at, Job.created_at)
    query = (
        select(Job)
        .join(Company)
        .options(joinedload(Job.company), joinedload(Job.source))
        .where(vis_filter)
    )
    if district:
        query = query.where(sector_field() == "government", Job.id.in_(select(GovernmentNotice.job_id).where(
            func.lower(func.json_extract(GovernmentNotice.payload, "$.district")) == district.strip().lower())))
    if age is not None or recruitment:
        from .government.engine import TAGS
        if recruitment and recruitment not in TAGS:
            raise HTTPException(422, "Unknown recruitment type")
        query = query.where(sector_field() == "government")
        if recruitment:
            tags = func.json_each(GovernmentNotice.payload, "$.tags").table_valued("value")
            matches_tag = select(GovernmentNotice.job_id).join(tags, literal(True)).where(tags.c.value == recruitment)
            condition = Job.id.in_(matches_tag)
            if recruitment == "municipal":
                from .automation.catalog import SWEDEN
                condition = condition | (Job.source_url == SWEDEN)
            query = query.where(condition)
        if age is not None:
            posts = func.json_each(GovernmentNotice.payload, "$.posts").table_valued("value")
            lo = func.json_extract(posts.c.value, "$.min_age")
            hi = func.json_extract(posts.c.value, "$.max_age")
            stmt = select(GovernmentNotice.job_id).join(posts, literal(True)).where(
                lo.is_not(None) | hi.is_not(None), lo.is_(None) | (lo <= age), hi.is_(None) | (hi >= age))
            if qualification.strip():
                labels = func.json_each(posts.c.value, "$.qualifications").table_valued("value")
                stmt = stmt.join(labels, literal(True)).where(func.lower(labels.c.value) == qualification.lower().strip())
            query = query.where(Job.id.in_(stmt))
    if q.strip():
        tokens = re.findall(r"[^\W_]+", q, re.UNICODE)
        if tokens:
            match = " AND ".join(f'"{t}"*' for t in tokens)
            query = query.where(Job.id.in_(text("SELECT rowid FROM job_fts WHERE job_fts MATCH :term").bindparams(term=match)))
        else:
            query = query.where(Job.title.icontains(q.strip(), autoescape=True))
    if industry:
        query = query.where(Company.industry == industry)
    if salary_min is not None and salary_max is not None and salary_min > salary_max:
        raise HTTPException(422, "Invalid salary range")
    if currency:
        query = query.where(Job.salary_currency == currency.upper())
    if salary_min is not None:
        query = query.where(func.coalesce(Job.salary_max, Job.salary_min) >= salary_min)
    if salary_max is not None:
        query = query.where(func.coalesce(Job.salary_min, Job.salary_max) <= salary_max)
    if posted_since:
        query = query.where(Job.posted_at >= day_start(posted_since))
    if country:
        query = query.where(Job.country == country.upper())
    if eligible_in:
        code = eligible_in.upper()
        codes = literal(",") + func.replace(Job.eligibility_countries, " ", "") + literal(",")
        query = query.where(or_(Job.country == code, codes.contains(f",{code},")))
    if location.strip():
        loc = location.strip()
        query = query.where(
            or_(
                Job.location.icontains(loc, autoescape=True),
                Job.location_city.icontains(loc, autoescape=True),
                Job.location_state.icontains(loc, autoescape=True),
                Job.country == loc.upper(),
            )
        )
    if state.strip():
        st = state.strip()
        query = query.where(
            or_(
                Job.location_state.icontains(st, autoescape=True),
                Job.location.icontains(st, autoescape=True),
            )
        )
    if city.strip():
        ct = city.strip()
        query = query.where(
            or_(
                Job.location_city.icontains(ct, autoescape=True),
                Job.location.icontains(ct, autoescape=True),
            )
        )
    if category:
        query = query.where(
            {
                "government": sector_field() == "government",
                "private": sector_field() == "private",
                "remote": Job.work_mode == "remote",
                "fresher": Job.is_fresher,
                "international": Job.country.not_in(("IN", "ZZ")),
            }[category]
        )
    if sector:
        query = query.where(sector_field() == sector)
    if work_mode:
        query = query.where(Job.work_mode == work_mode)
    if employment_type.strip():
        query = query.where(Job.employment_type.icontains(employment_type.strip(), autoescape=True))
    if job_category.strip():
        query = query.where(Job.job_category == job_category.strip().lower())
    if qualification.strip():
        # Match complete degree labels, including dotted aliases. "Graduate"
        # must not match "Postgraduate" or an unrelated verb in source prose.
        token = re.sub(r"[.\s]+", "", qualification).lower()
        def matches(column):
            labels = func.lower(func.replace(func.replace(column, ".", ""), " ", ""))
            return (literal(",") + labels + literal(",")).contains(f",{token},", autoescape=True)
        query = query.where(or_(*(matches(col) for col in (
            Job.qualification, Job.required_qualification, Job.preferred_qualification))))
    if fresher_only is True:
        query = query.where(Job.is_fresher)
    if experienced_only is True:
        query = query.where(~Job.is_fresher, Job.experience_min_years >= 1)
    if exp_min is not None:
        query = query.where(Job.experience_min_years >= exp_min)
    if exp_max is not None:
        query = query.where(or_(Job.is_fresher & (exp_max >= 0), Job.experience_min_years <= exp_max))
    if closing_soon:
        query = query.where(Job.deadline.between(now().date(), now().date() + timedelta(days=6)))
    if recent_days is not None:
        cutoff = day_start() if recent_days == 1 else now() - timedelta(days=recent_days)
        date_column = Job.created_at if date_basis == "discovered" else Job.posted_at
        query = query.where(date_column >= cutoff, date_column <= now())
    if company_id:
        query = query.where(Job.company_id == company_id)
    if ids:
        query = query.where(Job.id.in_(ids))
    query = query.order_by(sort_ts.desc(), Job.id.desc())
    if cursor is None:
        return paginate(db, query, pages, listing)
    if cursor != "start":
        try:
            stamp, key = cursor.split("|")
            issued = datetime.fromisoformat(stamp)
            if issued.tzinfo or not 0 < int(key) <= 2**53 - 1:
                raise ValueError
        except (ValueError, OverflowError):
            raise HTTPException(422, "Invalid cursor")
        query = query.where(tuple_(sort_ts, Job.id) < (issued, int(key)))
    size = pages[1] or db.get(AppSettings, 1).page_size
    rows = db.scalars(query.limit(size + 1)).all()
    next_cursor = None
    if len(rows) > size:
        last = rows[size - 1]
        ts_val = last.published_at or last.local_published_at or last.posted_at or last.created_at
        next_cursor = f"{ts_val.isoformat()}|{last.id}"
    return {"items": [listing(j) for j in rows[:size]], "size": size, "next_cursor": next_cursor}


@router.get("/home")
def home(request: Request, db: DB, scope: Literal["auto", "local", "public"] = "auto"):
    """Stream one rights-filtered projection. No stored response survives a permission change."""
    start, current = day_start(), now()
    query = select(
        Job.country, Job.eligibility_countries, Job.is_fresher, Job.experience_min_years,
        Job.work_mode, Job.employment_type, Job.deadline, Job.posted_at, Job.created_at,
        Job.qualification, Job.required_qualification, Job.preferred_qualification,
        Job.company_id, Company.name, sector_field().label("sector"), Company.industry, Job.job_category
    ).join(Company).where(_visibility_filter(request, scope)).execution_options(yield_per=256)
    totals = Counter()
    groups = {key: Counter() for key in ("country", "industry", "qualification", "company_id", "job_category")}
    for job in db.execute(query):
        totals["latest"] += 1
        countries = {job.country, *(job.eligibility_countries or "").replace(" ", "").split(",")}
        for country in countries - {"", "ZZ", None}:
            groups["country"][country, country] += 1
        totals["india"] += int("IN" in countries)
        totals["international"] += int(job.country not in ("IN", "ZZ"))
        totals[job.sector] += 1
        totals["remote"] += int(job.work_mode == "remote")
        totals["fresher"] += int(job.is_fresher)
        totals["experienced"] += int(not job.is_fresher and (job.experience_min_years or 0) >= 1)
        totals["internships"] += int("internship" in job.employment_type.lower())
        totals["apprentice"] += int("apprentice" in job.employment_type.lower())
        totals["posted"] += int(bool(job.posted_at and start <= job.posted_at <= current))
        totals["discovered"] += int(start <= job.created_at <= current)
        totals["closing"] += int(bool(job.deadline and 0 <= (job.deadline - current.date()).days < 7))
        degrees = {value.strip() for field in (job.qualification, job.required_qualification, job.preferred_qualification)
                   for value in (field or "").split(",") if value.strip()}
        for degree in degrees:
            groups["qualification"][degree, degree] += 1
        if job.industry:
            groups["industry"][job.industry, job.industry] += 1
        if job.job_category:
            groups["job_category"][job.job_category, job.job_category] += 1
        groups["company_id"][job.company_id, job.name] += 1
    return {"counts": dict(totals), "facets": {
        key: [dict(value=value, label=name, count=count) for (value, name), count in
              group.most_common(12 if key == "company_id" else 250)] for key, group in groups.items()}}


@router.get("/jobs")
def jobs(
    request: Request,
    db: DB,
    pages: Pages,
    q: Search = "",
    location: Search = "",
    category: Category | None = None,
    company_id: RecordId | None = None,
    ids: Annotated[list[RecordId] | None, Query(max_length=50)] = None,
    state: Search = "",
    city: Search = "",
    country: Country | None = None,
    eligible_in: Country | None = None,
    exp_min: int | None = Query(None, ge=0, le=50),
    exp_max: int | None = Query(None, ge=0, le=50),
    fresher_only: bool | None = None,
    experienced_only: bool | None = None,
    employment_type: Search = "",
    job_category: Search = "",
    qualification: Search = "",
    cursor: str | None = Query(None, max_length=64),
    salary_min: float | None = Query(None, ge=0, allow_inf_nan=False),
    salary_max: float | None = Query(None, ge=0, allow_inf_nan=False),
    currency: str | None = Query(None, pattern="^[A-Za-z]{3}$"),
    posted_since: date | None = None,
    date_basis: Literal["posted", "discovered"] = "posted",
    industry: Industry | None = None,
    closing_soon: bool = False,
    recent_days: int | None = Query(None, ge=1, le=365),
    age: int | None = Query(None, ge=1, le=100),
    recruitment: Search = "",
    district: Search = "",
    sector: Literal["government", "private"] | None = None,
    work_mode: Literal["onsite", "hybrid", "remote"] | None = None,
    scope: Literal["auto", "local", "public"] = "auto",
):
    return _query_jobs(
        db, pages, _visibility_filter(request, scope),
        q=q, location=location, category=category, company_id=company_id, ids=ids,
        state=state, city=city, country=country, eligible_in=eligible_in, exp_min=exp_min, exp_max=exp_max,
        fresher_only=fresher_only, experienced_only=experienced_only,
        employment_type=employment_type, job_category=job_category, qualification=qualification,
        cursor=cursor, salary_min=salary_min, salary_max=salary_max, currency=currency,
        closing_soon=closing_soon, date_basis=date_basis, posted_since=posted_since, industry=industry, recent_days=recent_days,
        sector=sector, work_mode=work_mode, age=age, recruitment=recruitment, district=district,
    )


@router.get("/jobs/{job_id}")
def job_detail(job_id: RecordId, request: Request, db: DB, scope: Literal["auto", "local", "public"] = "auto"):
    job = db.scalar(
        select(Job)
        .options(joinedload(Job.company), joinedload(Job.source))
        .where(Job.id == job_id, _visibility_filter(request, scope))
    )
    if job is None:
        raise HTTPException(404, "This opening is unavailable")
    return listing(job)


@router.get("/public-export/jobs")
def public_export_jobs(
    db: DB,
    pages: Pages,
    q: Search = "",
    location: Search = "",
    category: Category | None = None,
    cursor: str | None = Query(None, max_length=64),
):
    """Strict public/cloud-sync projection endpoint: ALWAYS excludes private_local jobs regardless of host."""
    return _query_jobs(db, pages, visible(), q=q, location=location, category=category, cursor=cursor)


@router.get("/public-export/jobs/{job_id}")
def public_export_job_detail(job_id: RecordId, db: DB):
    job = db.scalar(
        select(Job)
        .options(joinedload(Job.company), joinedload(Job.source))
        .where(Job.id == job_id, visible())
    )
    if job is None:
        raise HTTPException(404, "This opening is unavailable")
    return listing(job)


@router.get("/companies")
def companies(
    request: Request,
    db: DB,
    pages: Pages,
    q: Search = "",
    country: Country | None = None,
    state: Search = "",
    industry: Industry | None = None,
    sector: Literal["government", "private"] | None = None,
    scope: Literal["auto", "local", "public"] = "auto",
    company_status: Literal["discovered", "verified", "actively_hiring"] | None = None,
):
    query = select(Company).where(Company.company_status != "quarantined", company_visibility(request, scope)).order_by(Company.name)
    if q.strip():
        query = query.where(Company.name.icontains(q.strip(), autoescape=True))
    if country:
        query = query.where(Company.country == country.upper())
    if state.strip():
        query = query.where(Company.state.icontains(state.strip(), autoescape=True))
    if industry:
        query = query.where(Company.industry == industry)
    if sector:
        query = query.where(sector_field() == sector)
    if company_status:
        query = query.where(Company.company_status == company_status)
    return paginate(db, query, pages, lambda c: {
        "id": c.id, "name": c.name, "display_name": c.display_name, "country": c.country,
        "state": c.state, "city": c.city, "industry": c.industry, "sector": sector_label(c),
        "company_status": c.company_status, "description": c.description,
        "website": c.website if c.website_status == "verified" else None,
        "website_status": c.website_status,
    })


@router.get("/companies/{company_id}")
def company_detail(company_id: RecordId, request: Request, db: DB, scope: Literal["auto", "local", "public"] = "auto"):
    company = require(db, Company, company_id)
    if company.company_status == "quarantined" or not db.scalar(select(Company.id).where(
            Company.id == company_id, company_visibility(request, scope))):
        raise HTTPException(404, "Company record is unavailable")
    vis = _visibility_filter(request, scope)
    active_count = int(db.scalar(select(func.count(Job.id)).where(Job.company_id == company.id, vis)) or 0)
    career_pages = []
    if company.website_status == "verified":
        sites = db.scalars(
            select(CareerSite).where(
                CareerSite.company_id == company.id,
                CareerSite.verification_status == "verified",
                CareerSite.discovery_method != "rejected",
            )
        ).all()
        career_pages = [
            {
                "id": s.id,
                "url": s.url,
                "page_type": s.page_type,
                "ats_provider": s.ats_provider,
                "last_verified_at": s.last_verified_at,
            }
            for s in sites
        ]
    public_status = (
        "actively_hiring"
        if active_count > 0
        else ("verified" if company.website_status == "verified" else "discovered")
    )
    return {
        "id": company.id,
        "name": company.name,
        "display_name": company.display_name or company.name,
        "sector": sector_label(company),
        "country": company.country,
        "state": company.state,
        "district": company.district,
        "city": company.city,
        "industry": company.industry,
        "company_status": public_status,
        "website_status": company.website_status,
        "website": company.website if company.website_status == "verified" else None,
        "official_domain": company.official_domain if company.website_status == "verified" else None,
        "last_verified_at": company.last_verified_at if company.website_status == "verified" else None,
        "description": company.description,
        "career_pages": career_pages,
        "active_vacancies_count": active_count,
    }


@router.get("/external-search-links")
def external_search_links(
    db: DB,
    q: Search = "",
    location: Search = "",
    work_mode: Search = "",
    experience: Search = "",
    employment_type: Search = "",
    fresher_only: bool = False,
):
    return {
        "items": build_external_search_links(
            db,
            q=q,
            location=location,
            work_mode=work_mode,
            experience=experience,
            employment_type=employment_type,
            fresher_only=fresher_only,
        )
    }


@router.get("/taxonomy")
def public_taxonomy():
    return {
        "indian_states_and_uts": list(INDIAN_STATES_AND_UTS),
        "industries": list(INDUSTRIES),
        "job_categories": list(JOB_CATEGORIES),
        "qualifications": [
            "B.Tech", "B.E.", "M.Tech", "M.E.", "BCA", "MCA", "BSc", "MSc",
            "MBA", "BCom", "MCom", "ITI", "Diploma", "PhD", "Graduate", "Postgraduate", "12th Pass", "10th Pass",
        ],
        "work_modes": ["onsite", "hybrid", "remote"],
        "employment_types": ["Full-time", "Part-time", "Contract", "Internship", "Apprenticeship", "Temporary"],
    }


@router.post("/contact", status_code=201)
def contact(data: MessageIn, db: DB):
    db.add(Message(**data.model_dump()))
    db.commit()
    return {"received": True}

from datetime import date, datetime, timedelta
import re
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, or_, select, text, tuple_
from sqlalchemy.orm import joinedload

from .common import DB, Pages, Search, paginate, require
from .data.candidate_sources import build_external_search_links
from .database import now
from .discovery.india_geo import INDIAN_STATES_AND_UTS, INDUSTRIES
from .models import AppSettings, CareerSite, Company, Job, Message
from .safety import visible
from .schemas import Category, Country, Industry, MessageIn, RecordId

router = APIRouter(prefix="/api/v1", tags=["Discovery"])


def listing(job: Job) -> dict:
    return {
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
                "source_url",
                "verified_at",
                "generated_summary",
            )
        },
        # Automated releases display generated facts, never raw source prose.
        "description": job.generated_summary if job.source_references and job.generated_summary else job.description,
        "company_name": job.company.name,
        "sector": job.company.sector,
        "source_name": job.source.name if job.source else None,
    }


@router.get("/jobs")
def jobs(
    db: DB,
    pages: Pages,
    q: Search = "",
    location: Search = "",
    category: Category | None = None,
    company_id: RecordId | None = None,
    ids: Annotated[list[RecordId] | None, Query(max_length=50)] = None,
    state: Search = "",
    city: Search = "",
    exp_min: int | None = Query(None, ge=0, le=50),
    exp_max: int | None = Query(None, ge=0, le=50),
    fresher_only: bool | None = None,
    cursor: str | None = Query(None, max_length=64),
    salary_min: float | None = Query(None, ge=0, allow_inf_nan=False),
    salary_max: float | None = Query(None, ge=0, allow_inf_nan=False),
    currency: str | None = Query(None, pattern="^[A-Za-z]{3}$"),
    posted_since: date | None = None,
    industry: Industry | None = None,
    recent_days: int | None = Query(None, ge=1, le=365),
    sector: Literal["government", "private"] | None = None,
    work_mode: Literal["onsite", "hybrid", "remote"] | None = None,
):
    query = (
        select(Job)
        .join(Company)
        .options(joinedload(Job.company), joinedload(Job.source))
        .where(visible())
    )
    if q.strip():
        # Bind a literal prefix conjunction. Never accept user FTS operators.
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
        query = query.where(Job.posted_at >= datetime.combine(posted_since, datetime.min.time()))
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
                "government": Company.sector == "government",
                "private": Company.sector == "private",
                "remote": Job.work_mode == "remote",
                "fresher": Job.is_fresher,
                "international": Job.country != "IN",
            }[category]
        )
    if sector:
        query = query.where(Company.sector == sector)
    if work_mode:
        query = query.where(Job.work_mode == work_mode)
    if fresher_only is True:
        query = query.where(Job.is_fresher)
    if exp_min is not None:
        query = query.where(
            or_(Job.experience_min_years.is_(None), Job.experience_min_years >= exp_min)
        )
    if exp_max is not None:
        query = query.where(
            or_(
                Job.is_fresher & (exp_max >= 0),
                Job.experience_min_years <= exp_max,
            )
        )
    if recent_days is not None:
        cutoff = now() - timedelta(days=recent_days)
        query = query.where(Job.published_at >= cutoff)
    if company_id:
        query = query.where(Job.company_id == company_id)
    if ids:
        query = query.where(Job.id.in_(ids))
    query = query.order_by(Job.published_at.desc(), Job.id.desc())
    if cursor is None:
        return paginate(db, query, pages, listing)
    # Cursor mode avoids both COUNT and OFFSET, including the first page.
    if cursor != "start":
        try:
            stamp, key = cursor.split("|")
            issued = datetime.fromisoformat(stamp)
            if issued.tzinfo or not 0 < int(key) <= 2**53 - 1:
                raise ValueError
        except (ValueError, OverflowError):
            raise HTTPException(422, "Invalid cursor")
        query = query.where(tuple_(Job.published_at, Job.id) < (issued, int(key)))
    size = pages[1] or db.get(AppSettings, 1).page_size
    rows = db.scalars(query.limit(size + 1)).all()
    next_cursor = None
    if len(rows) > size:
        last = rows[size - 1]
        next_cursor = f"{last.published_at.isoformat()}|{last.id}"
    return {"items": [listing(j) for j in rows[:size]], "size": size, "next_cursor": next_cursor}


@router.get("/jobs/{job_id}")
def job_detail(job_id: RecordId, db: DB):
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
    db: DB,
    pages: Pages,
    q: Search = "",
    country: Country | None = None,
    state: Search = "",
    industry: Industry | None = None,
    sector: Literal["government", "private"] | None = None,
    company_status: Literal["discovered", "verified", "actively_hiring"] | None = None,
):
    query = select(Company).where(Company.company_status != "quarantined").order_by(Company.name)
    if q.strip():
        query = query.where(Company.name.icontains(q.strip(), autoescape=True))
    if country:
        query = query.where(Company.country == country.upper())
    if state.strip():
        query = query.where(Company.state.icontains(state.strip(), autoescape=True))
    if industry:
        query = query.where(Company.industry == industry)
    if sector:
        query = query.where(Company.sector == sector)
    if company_status:
        query = query.where(Company.company_status == company_status)
    return paginate(db, query, pages)


@router.get("/companies/{company_id}")
def company_detail(company_id: RecordId, db: DB):
    company = require(db, Company, company_id)
    if company.company_status == "quarantined":
        raise HTTPException(404, "Company record is unavailable")
    active_count = int(db.scalar(select(func.count(Job.id)).where(Job.company_id == company.id, visible())) or 0)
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
        "sector": company.sector,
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
def external_search_links(db: DB, q: Search = "", location: Search = ""):
    return {"items": build_external_search_links(db, q=q, location=location)}


@router.get("/taxonomy")
def public_taxonomy():
    return {
        "indian_states_and_uts": list(INDIAN_STATES_AND_UTS),
        "industries": list(INDUSTRIES),
        "work_modes": ["onsite", "hybrid", "remote"],
    }


@router.post("/contact", status_code=201)
def contact(data: MessageIn, db: DB):
    db.add(Message(**data.model_dump()))
    db.commit()
    return {"received": True}

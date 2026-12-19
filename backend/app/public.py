from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import joinedload

from .common import DB, Pages, Search, paginate, require
from .models import Company, Job, Message
from .safety import visible
from .schemas import Category, MessageIn, RecordId

router = APIRouter(prefix="/api/v1", tags=["Discovery"])


def listing(job):
    return {**{key: getattr(job, key) for key in (
        "id", "title", "location", "country", "work_mode", "employment_type", "is_fresher",
        "description", "apply_url", "deadline", "published_at", "company_id"
    )}, "company_name": job.company.name, "sector": job.company.sector}


@router.get("/jobs")
def jobs(db: DB, pages: Pages, q: Search = "", location: Search = "",
         category: Category | None = None, company_id: RecordId | None = None,
         ids: Annotated[list[RecordId] | None, Query(max_length=50)] = None):
    query = select(Job).join(Company).options(joinedload(Job.company)).where(visible())
    if q.strip():
        query = query.where(or_(Job.title.icontains(q.strip(), autoescape=True),
                                Company.name.icontains(q.strip(), autoescape=True),
                                Job.description.icontains(q.strip(), autoescape=True)))
    if location.strip():
        query = query.where(or_(Job.location.icontains(location.strip(), autoescape=True),
                                Job.country == location.strip().upper()))
    if category:
        query = query.where({"government": Company.sector == "government",
                             "private": Company.sector == "private", "remote": Job.work_mode == "remote",
                             "fresher": Job.is_fresher, "international": Job.country != "IN"}[category])
    if company_id:
        query = query.where(Job.company_id == company_id)
    if ids:
        query = query.where(Job.id.in_(ids))
    return paginate(db, query.order_by(Job.published_at.desc(), Job.id.desc()), pages, listing)


@router.get("/jobs/{job_id}")
def job_detail(job_id: RecordId, db: DB):
    job = db.scalar(select(Job).where(Job.id == job_id, visible()))
    if job is None:
        raise HTTPException(404, "This opening is unavailable")
    return listing(job)


@router.get("/companies")
def companies(db: DB, pages: Pages, q: Search = ""):
    query = select(Company).order_by(Company.name)
    if q.strip():
        query = query.where(Company.name.icontains(q.strip(), autoescape=True))
    return paginate(db, query, pages)


@router.get("/companies/{company_id}")
def company_detail(company_id: RecordId, db: DB):
    return require(db, Company, company_id)


@router.post("/contact", status_code=201)
def contact(data: MessageIn, db: DB):
    db.add(Message(**data.model_dump()))
    db.commit()
    return {"received": True}

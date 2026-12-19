from typing import Annotated

from fastapi import Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .database import session
from .models import AppSettings

DB = Annotated[Session, Depends(session)]
Search = Annotated[str, Query(max_length=160)]


def pagination(page: int = Query(1, ge=1, le=1000000), size: int | None = Query(None, ge=1, le=100)):
    return page, size


Pages = Annotated[tuple[int, int | None], Depends(pagination)]


def require(db, model, key):
    record = db.get(model, key)
    if record is None:
        raise HTTPException(404, "Record not found")
    return record


def count(db, query):
    return db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))


def paginate(db, query, pages, mapper=lambda x: x):
    page, size = pages
    size = size or require(db, AppSettings, 1).page_size
    total = count(db, query)
    rows = db.scalars(query.limit(size).offset((page - 1) * size))
    return {"items": [mapper(row) for row in rows], "page": page, "size": size, "total": total}

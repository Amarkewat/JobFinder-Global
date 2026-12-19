import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException

from . import admin, public
from .common import DB

app = FastAPI(title="JobFinder Global", version="0.1.0")
app.include_router(public.router)
app.include_router(admin.router)

LOCAL_ORIGINS = {f"http://{host}:{port}" for host in ("localhost", "127.0.0.1") for port in (3000, 8000)}


def error(status, code, message, issues=None):
    return JSONResponse({"error": {"code": code, "message": message, "fields": issues or []}}, status_code=status)


@app.middleware("http")
async def local_only(request: Request, call_next):
    headers = request.headers
    if (not request.client or request.client.host not in ("127.0.0.1", "::1") or
            request.url.hostname not in ("localhost", "127.0.0.1") or
            (headers.get("origin") is not None and headers["origin"] not in LOCAL_ORIGINS)
            or headers.get("sec-fetch-site") == "cross-site"):
        return error(403, "forbidden", "Local access only")
    if request.method in {"POST", "PUT", "PATCH"}:
        if headers.get("content-type", "").split(";")[0] != "application/json":
            return error(415, "content_type", "Send a JSON body")
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.exception_handler(RequestValidationError)
def invalid(_, exc):
    fields = [{"field": ".".join(map(str, e["loc"][1:])), "message": e["msg"]} for e in exc.errors()]
    return error(422, "validation", "Check the submitted fields", fields)


@app.exception_handler(HTTPException)
def http_error(_, exc):
    return error(exc.status_code, "http_" + str(exc.status_code), exc.detail)


@app.exception_handler(IntegrityError)
def conflict(_, exc):
    return error(409, "conflict", "Duplicate entry or linked record. Check references and unique fields.")


@app.exception_handler(SQLAlchemyError)
def unavailable(_, exc):
    logging.error("Database failure (%s)", type(exc).__name__)
    return error(503, "database", "Database unavailable. Check migrations and retry.")


@app.exception_handler(Exception)
def unexpected(_, exc):
    logging.error("Unexpected failure (%s)", type(exc).__name__)
    return error(500, "internal", "Unexpected server error")


@app.get("/")
def index():
    return {"service": app.title, "version": app.version, "docs": "/docs",
            "health": "/health", "jobs": "/api/v1/jobs", "companies": "/api/v1/companies"}


@app.get("/health")
def health(db: DB):
    revision = db.scalar(text("SELECT version_num FROM alembic_version"))
    db.execute(text("SELECT id FROM settings WHERE id = 1")).scalar_one()
    return {"status": "ok", "database": "connected", "revision": revision, "automation_enabled": False}

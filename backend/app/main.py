from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException

from . import admin, public
from .automation.scheduler import automation_manager
from .common import DB
from .routers import acquisition as acquisition_router
from .routers import automation as automation_router
from .routers import control, members, hiring, government, local_tools
from .routers import discovery as discovery_router
from .routers import job_imports as job_imports_router
from .routers import scanner as scanner_router

LOCAL_ORIGINS = {f"http://{host}:{port}" for host in ("localhost", "127.0.0.1") for port in (3000, 8000)}
UPLOAD_PATHS = {
    "/api/v1/admin/government/preview",
    "/api/v1/admin/companies/imports/upload",
    "/api/v1/admin/acquisition/seeds/upload",
    "/api/v1/admin/job-imports/upload",
    "/api/v1/admin/scanner/bulk-upload",
}
UPLOAD_CONTENT_TYPES = {
    "application/octet-stream",
    "multipart/form-data",
    "text/csv",
    "text/plain",
    "application/json",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await automation_manager.start_background_loop()
    try:
        yield
    finally:
        await automation_manager.stop_background_loop()


app = FastAPI(title="JobFinder Global", version="0.3.0", lifespan=lifespan)
app.include_router(public.router)
app.include_router(members.router)
app.include_router(local_tools.router)
app.include_router(hiring.router)
app.include_router(government.router)
app.include_router(control.router)
# Register specialized Phase 2 routers before generic /{key} routes in admin.router.
app.include_router(acquisition_router.router)
app.include_router(discovery_router.router)
app.include_router(job_imports_router.router)
app.include_router(scanner_router.router)
app.include_router(automation_router.router)
app.include_router(admin.router)


def error(status, code, message, issues=None):
    return JSONResponse({"error": {"code": code, "message": message, "fields": issues or []}}, status_code=status)


@app.middleware("http")
async def local_only(request: Request, call_next):
    headers = request.headers
    if (
        not request.client
        or request.client.host not in ("127.0.0.1", "::1")
        or request.url.hostname not in ("localhost", "127.0.0.1")
        or (headers.get("origin") is not None and headers["origin"] not in LOCAL_ORIGINS)
        or headers.get("sec-fetch-site") == "cross-site"
    ):
        return error(403, "forbidden", "Local access only")
    if request.method in {"POST", "PUT", "PATCH"}:
        ctype = headers.get("content-type", "").split(";")[0].strip().lower()
        if request.url.path in UPLOAD_PATHS:
            if ctype not in UPLOAD_CONTENT_TYPES:
                return error(415, "content_type", "Send a supported file upload body")
        elif ctype != "application/json":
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
    return {
        "service": app.title,
        "version": app.version,
        "docs": "/docs",
        "health": "/health",
        "jobs": "/api/v1/jobs",
        "companies": "/api/v1/companies",
    }


@app.get("/health")
def health(db: DB):
    revision = db.scalar(text("SELECT version_num FROM alembic_version"))
    auto_enabled = db.scalar(text("SELECT automation_enabled FROM settings WHERE id = 1"))
    return {
        "status": "ok",
        "database": "connected",
        "revision": revision,
        "automation_enabled": bool(auto_enabled),
        "private_scanning": db.scalar(text("SELECT local_automation FROM settings WHERE id=1")),
        "scheduler_running": bool(automation_manager._loop_task and not automation_manager._loop_task.done()),
    }

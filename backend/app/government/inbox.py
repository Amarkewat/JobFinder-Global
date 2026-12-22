"""Incremental, read-only local PDF inbox. No external access and no automatic trust of file text."""
import asyncio
import hashlib
import json
import os
import stat
import time
from datetime import timedelta

from sqlalchemy import select, func

from .. import database
from ..automation.feeds import digest
from ..models import AppSettings, GovernmentReview, Source
from .engine import permitted
from .parser import LIMIT, extract_pdf, parse
from .registry import GOA

# Worker-local cursor is only an optimization. Persisted content hashes survive restarts.
_after = 0.0
_seen = {}
INTERVAL = 300
_status = dict(phase="waiting", last=None, files=0, failures=0)


def progress():
    available = directory().is_dir() and directory().resolve() == directory().absolute()
    delay = max(0, _after - time.monotonic())
    return dict(**_status, available=available,
                next=database.now()+timedelta(seconds=delay) if available else None)



def request_scan():
    global _after
    _after = 0.0


def directory():
    return database.db_path.parent / "government-inbox" / "gssc"


def ready():
    global _after
    if time.monotonic() < _after:
        return False
    _after = time.monotonic() + INTERVAL
    path = directory()
    return path.is_dir() and path.resolve() == path.absolute()


def current(db):
    cfg = db.get(AppSettings, 1)
    if cfg.emergency_stop or cfg.local_automation != "running":
        return None
    src = db.scalar(select(Source).where(Source.url == GOA))
    if src and permitted(db,src):
        return src


def next_document(path):
    if path.resolve() != path.absolute() or not path.is_dir():
        return
    with os.scandir(path) as entries:
        for entry in entries:
            if not entry.name.lower().endswith(".pdf") or not entry.is_file(follow_symlinks=False):
                continue
            info = entry.stat(follow_symlinks=False)
            key = (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns)
            if key in _seen or info.st_size > LIMIT or time.time()-info.st_mtime < 2:
                continue
            with os.fdopen(os.open(entry.path,os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK),"rb") as stream:
                if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                    continue
                blob = stream.read(LIMIT+1)
                if len(blob) == info.st_size and os.fstat(stream.fileno()).st_mtime_ns == info.st_mtime_ns:
                    return key, blob


async def scan():
    _status.update(phase="checking")
    try:
        await _scan()
        _status.update(phase="waiting")
    except (OSError, ValueError):
        _status.update(phase="read failed", failures=_status["failures"]+1)
    finally:
        _status.update(last=database.now())


async def _scan():
    global _after
    with database.open_session() as db:
        src = current(db)
        if not src:
            return
        grant = digest(src.permission)
    item = await asyncio.to_thread(next_document,directory())
    if not item:
        return
    key, blob = item
    fingerprint = hashlib.sha256(blob).hexdigest()
    if len(_seen) >= 10000:
        _seen.clear()
    with database.open_session() as db:
        if db.scalar(select(GovernmentReview.id).where(GovernmentReview.source_id == src.id,
                func.json_extract(GovernmentReview.payload,"$.document_hash") == fingerprint)):
            _seen[key] = True
            _after = time.monotonic() + 5
            return
    stage, reason = "review", "Confirm issuer, advertisement, application and dates against the original document."
    _status.update(phase="extracting PDF / OCR")
    try:
        data = await asyncio.to_thread(extract_pdf,blob,True)
        doc = await asyncio.to_thread(parse,data["text"])
        if data["weak_pages"]:
            reason = "Check weak or scanned pages and verify the extracted fields."
    except ValueError as exc:
        if "Another PDF" in str(exc):
            return
        stage, reason, doc = "failed", str(exc), {}
    doc.update(document_hash=fingerprint, evidence="")
    with database.open_session() as db:
        src = current(db)
        if not src or digest(src.permission) != grant:
            return
        if doc.get("advertisement") and db.scalar(select(GovernmentReview.id).where(
                GovernmentReview.source_id == src.id,
                func.lower(func.json_extract(GovernmentReview.payload,"$.advertisement")) == doc["advertisement"].lower())):
            reason = "Changed document. Check for an extension, correction or cancellation."
        db.add(GovernmentReview(source_id=src.id,stage=stage,reason=reason,permission_digest=grant,
                                digest=fingerprint,payload=json.dumps(doc,ensure_ascii=False)))
        db.commit()
        _status["files"] += 1
        _status["failures"] += int(stage == "failed")
    _seen[key] = True
    _after = time.monotonic() + 5

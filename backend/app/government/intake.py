"""One stable file per pass. PDF bytes cannot grant themselves trust or trigger network requests."""
import asyncio
from datetime import timedelta
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import time

from sqlalchemy import select, func

from .. import database
from ..automation.feeds import digest
from ..models import AppSettings, GovernmentNotice, GovernmentReview, RecruitmentFile, Source
from .engine import Notice, PROFILES, validate, submit, permitted, profile
from .maharashtra import WRITTEN
from .parser import extract_pdf, parse, LIMIT
from .registry import GOA, PIB, SSB, PORT

INTERVAL = 15
_after = 0.
_oversized = set()
_status = {"phase":"idle", "last":None, "warning":None}


def directory():
    return database.db_path.parent / "government" / "inbox"


def _folder(path):
    if path.resolve() != path.absolute():
        raise ValueError("Linked government folder refused")
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.resolve() != path.absolute() or not path.is_dir():
        raise ValueError("Use an ordinary local directory")
    return path


def prepare():
    root = _folder(directory().parent)
    _folder(root / "archive")
    return _folder(directory())


def request_scan():
    global _after
    _after = 0.


def ready():
    global _after
    if time.monotonic() < _after:
        return False
    _after = time.monotonic()+INTERVAL
    return True


def progress():
    return dict(**_status, oversized=len(_oversized), next=database.now()+timedelta(
        seconds=max(0,_after-time.monotonic())))


def manual(src):
    return src and (src.url in (GOA,PIB,SSB,PORT) or src.url in WRITTEN) and src.permitted_method=="manual_only"


def by_hash(db, fingerprint):
    return db.scalar(select(RecruitmentFile).where(RecruitmentFile.fingerprint==fingerprint))


def attest(db, src, doc):
    """Trusted operator preapproval is outside the watched directory. Never trust a sidecar."""
    if not manual(src) or not doc.document_hash:
        raise ValueError("Select a permitted local issuer and a verified PDF digest")
    validate(db,src,doc)
    received = by_hash(db,doc.document_hash)
    if received:
        raise ValueError("This file already has a receipt. Check its history.")
    receipt = RecruitmentFile(fingerprint=doc.document_hash, source_id=src.id, stage="expected",
        payload=doc.model_dump_json(),permission_digest=digest(src.permission))
    db.add(receipt)
    db.flush()
    return receipt


def register_original(db,src,fingerprint,official,evidence):
    """Independently obtained fingerprint and URL. The PDF must supply the notice fields."""
    from ..safety import website
    from urllib.parse import urlsplit
    if (not manual(src) or not permitted(db,src) or src.url not in (GOA,*WRITTEN)
            or not re.fullmatch(r"[a-f0-9]{64}",fingerprint) or len(evidence.strip())<10):
        raise ValueError("Check the local PDF permission and independent source evidence")
    parsed=urlsplit(website(official))
    if (parsed.hostname!=src.host or parsed.query or not parsed.path.lower().endswith(".pdf")
            or ".." in parsed.path or "%" in parsed.path or "//" in parsed.path
            or (src.url==GOA and not parsed.path.startswith("/docs/recruitment/"))):
        raise ValueError("Requires the original approved HTTPS PDF location")
    if by_hash(db,fingerprint):
        raise ValueError("This digest has already been registered or processed")
    row=RecruitmentFile(fingerprint=fingerprint,source_id=src.id,stage="expected",
        permission_digest=digest(src.permission),
        payload=json.dumps(dict(original=official,verification=evidence)))
    db.add(row)
    db.flush()
    return row


def identity(info):
    return info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns


def next_file(folder):
    oversized=set()
    with os.scandir(folder) as files:
        for entry in files:
            if not entry.name.lower().endswith(".pdf") or not entry.is_file(follow_symlinks=False):
                continue
            info=entry.stat(follow_symlinks=False)
            if info.st_size>LIMIT:
                oversized.add(identity(info))
                continue
            if time.time()-info.st_mtime<3:
                continue
            with os.fdopen(os.open(entry.path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as file:
                opened=os.fstat(file.fileno())
                if not stat.S_ISREG(opened.st_mode) or identity(info)!=identity(opened):
                    continue
                blob=file.read(LIMIT+1)
                if len(blob)==info.st_size and identity(os.fstat(file.fileno()))==identity(info):
                    return Path(entry.path),identity(info),blob
    _oversized.clear()
    _oversized.update(oversized)


def extract(blob):
    output=extract_pdf(blob,True)
    text=output.pop("text")
    doc=parse(text)
    # Suggestions only. A title mentioning an employer is never proof of origin.
    body=" ".join(text.casefold().split())
    names={PORT:PROFILES[PORT][0], GOA:PROFILES[GOA][0], SSB:PROFILES[SSB][0], PIB:PROFILES[PIB][0],
           **{url:p[0] for url,p in WRITTEN.items()}}
    aliases={GOA:("गोवा कर्मचारी निवड आयोग",),SSB:("सशस्त्र सीमा बल",),
             PIB:("संघ लोक सेवा आयोग",),"https://mpsc.gov.in/":("महाराष्ट्र लोकसेवा आयोग",),
             "https://www.mahapolice.gov.in/":("महाराष्ट्र पोलीस","महाराष्ट्र पुलिस")}
    possible={url for url,name in names.items()
              if name.casefold() in body or any(a in body for a in aliases.get(url,()))}
    candidate=possible.pop() if len(possible)==1 else None
    if candidate:
        if not doc["issuer"]:
            doc["issuer"]=names[candidate]
        if candidate in WRITTEN:
            _,group,_,tag=WRITTEN[candidate]
            doc["tags"]=sorted({group,tag})
        else:
            doc["tags"]=[PROFILES[candidate][2]]
    doc.update(document_hash=hashlib.sha256(blob).hexdigest(),evidence="")
    return doc,candidate,bool(output["weak_pages"])


def _confirm(db, receipt, extracted, candidate, weak):
    src=db.get(Source,receipt.source_id) if receipt.source_id else None
    if not manual(src) or not src.permission or receipt.permission_digest!=digest(src.permission):
        raise ValueError("Grant changed or missing. Recheck before importing.")
    approved=json.loads(receipt.payload)
    if "original" in approved:
        if weak or candidate!=src.url or not permitted(db,src):
            raise ValueError("Verify weak text or an uncertain issuer manually")
        issuer,state,group,_,homepage,_=profile(src)
        if (extracted.get("website") not in (None,homepage) or extracted.get("pdf") not in (None,approved["original"])
                or extracted["issuer"]!=issuer or extracted.get("state") not in (None,state)):
            raise ValueError("Issuer or document evidence differs from registered source")
        if extracted["action"] in ("new","corrigendum"):
            if not extracted["posts"] or any(not p["criteria"] for p in extracted["posts"]):
                raise ValueError("Confirm post requirements before activation")
        extracted.update(website=homepage,pdf=approved["original"],state=state,evidence=approved["verification"])
        try:
            doc=Notice.model_validate(extracted)
        except ValueError:
            raise ValueError("Incomplete or inconsistent fields. Confirm dates, posts and links.") from None
    else:
        doc=Notice.model_validate(approved)
    if doc.document_hash!=receipt.fingerprint or extracted["document_hash"]!=receipt.fingerprint:
        raise ValueError("Receipt differs from incoming document")
    if candidate and candidate!=src.url:
        raise ValueError("Detected issuer conflicts with verified evidence")
    if extracted.get("action")!=doc.action:
        raise ValueError("Confirm notice change type")
    def normalize(s):
        return re.sub(r"[^a-z0-9]+","",s.casefold().replace("of year",""))
    if extracted["advertisement"] and normalize(extracted["advertisement"])!=normalize(doc.advertisement):
        raise ValueError("Check conflicting advertisement number")
    for key in ("posted","deadline","start","total","application","pdf"):
        observed=extracted.get(key)
        expected=doc.model_dump(mode="json")[key]
        if observed and str(observed)!=str(expected):
            raise ValueError("Check conflicting extracted field · "+key)
    doc.field_evidence={**extracted.get("field_evidence",{}),**doc.field_evidence}
    row=submit(db,src,doc)
    receipt.review_id=row.id
    receipt.stage="submitted"
    receipt.reason="Verified bytes submitted to the private queue"


def running(db):
    cfg=db.get(AppSettings,1)
    return cfg and not cfg.emergency_stop and cfg.local_automation=="running"


def _existing(db, fingerprint):
    receipt=by_hash(db,fingerprint)
    if receipt and receipt.received:
        return True
    return db.scalar(select(GovernmentNotice.id).where(
        func.json_extract(GovernmentNotice.payload,"$.document_hash")==fingerprint)) is not None or db.scalar(
        select(GovernmentReview.id).where(
            func.json_extract(GovernmentReview.payload,"$.document_hash")==fingerprint,
            GovernmentReview.stage.in_(("activated","updated","cancelled","queued")))) is not None


def _record(db, fingerprint, result, error):
    row=by_hash(db,fingerprint)
    duplicate=_existing(db,fingerprint)
    if not row:
        row=RecruitmentFile(fingerprint=fingerprint,stage="duplicate" if duplicate else "review")
        db.add(row)
        db.flush()
    if duplicate:
        row.duplicates+=1
    elif error:
        row.stage,row.reason="review",error
    elif row.stage=="expected":
        try:
            with db.begin_nested():
                _confirm(db,row,*result)
        except ValueError as exc:
            row.stage="review"
            row.reason=str(exc)[:190]
            previous=json.loads(row.payload)
            if "original" in previous:
                data=result[0]
                data.update(pdf=previous["original"],evidence=previous["verification"])
                row.payload=json.dumps(data,ensure_ascii=False)
    else:
        doc,candidate,weak=result
        row.source_id=db.scalar(select(Source.id).where(Source.url==candidate)) if candidate else None
        row.payload=json.dumps(doc,ensure_ascii=False)
        row.reason=("Weak or OCR pages. " if weak else "")+"Check issuer, original notice, dates and use rights."
    row.received=row.received or database.now()
    db.commit()
    return row.id,"duplicates" if duplicate else row.stage


async def _process(folder):
    with database.open_session() as db:
        if not running(db):
            return
    item=await asyncio.to_thread(next_file,folder)
    if not item:
        return
    path,key,blob=item
    fingerprint=hashlib.sha256(blob).hexdigest()
    with database.open_session() as db:
        known=_existing(db,fingerprint)
    result=error=None
    if not known:
        _status["phase"]="extracting PDF / OCR"
        try:
            result=await asyncio.to_thread(extract,blob)
        except ValueError as exc:
            if "Another PDF" in str(exc):
                return
            error="Unreadable PDF. Verify locally before resubmission."
    if identity(path.lstat())!=key:
        return
    with database.open_session() as db:
        if not running(db):
            return
        receipt,stage=_record(db,fingerprint,result,error)
    # Commit before moving. Replay after a crash can only acknowledge a duplicate.
    if identity(path.lstat())!=key:
        return
    root=folder.parent
    partition=_folder(root/"archive"/database.now().strftime("%Y-%m")/stage)
    unique=Path(tempfile.mkdtemp(prefix=fingerprint[:16]+"-",dir=partition))
    destination=unique/"notice.pdf"
    path.rename(destination)
    with database.open_session() as db:
        row=db.get(RecruitmentFile,receipt)
        if not row.archive:
            row.archive=str(destination.relative_to(root))
        db.commit()


async def scan():
    global _after
    try:
        folder=prepare()
        descriptor=os.open(folder.parent/".watcher.lock",os.O_CREAT|os.O_WRONLY|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
        with os.fdopen(descriptor,"a") as lock:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                raise ValueError("Unsafe lock path")
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            _status.update(phase="checking",warning=None)
            await _process(folder)
            _status["phase"]="idle"
    except BlockingIOError:
        _status.update(phase="busy")
    except (OSError,ValueError) as exc:
        _status.update(phase="review",warning=type(exc).__name__+" · check local folder permissions")
    finally:
        _after=time.monotonic()+INTERVAL
        _status["last"]=database.now()

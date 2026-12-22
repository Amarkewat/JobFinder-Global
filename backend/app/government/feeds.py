"""Bounded subscription adapters for exact, independently authorized feeds. Never auto-follow a notice link."""
from datetime import datetime
import hashlib
import json
import re
from urllib.parse import urlsplit

import feedparser
from bs4 import BeautifulSoup
from sqlalchemy import select

from ..automation.feeds import digest
from ..database import now
from ..models import GovernmentReview
from ..safety import website
from .engine import IST, Notice, PROFILES, submit, process
from .parser import parse
from .registry import TAX, PIB_RSS, GOV_FEEDS


def read_rss(body, endpoint=TAX):
    if endpoint not in GOV_FEEDS:
        raise PermissionError("Unreviewed government feed")
    if len(body) > 2_000_000 or b"<!entity" in body.lower() or b"<!doctype" in body.lower():
        raise ValueError("Unexpected feed representation")
    feed = feedparser.parse(body, resolve_relative_uris=False)
    if feed.bozo or not feed.version:
        raise ValueError("Invalid RSS response")
    items = []
    for entry in reversed(feed.entries[:40]):
        title = entry.get("title", "")[:240]
        content = BeautifulSoup(entry.get("summary", "")[:16000], "html.parser").get_text("\n")
        if endpoint == PIB_RSS and not (re.search(r"UPSC|Union Public Service Commission",title+" "+content,re.I)
                and re.search(r"recruitment|corrigendum|extension|cancellation",title,re.I)):
            continue
        doc = parse(title + "\n" + content)
        doc["title"] = doc["title"] or title
        doc["tags"] = ["central"]
        doc["website"] = PROFILES[TAX][4]
        doc["evidence"] = "Income Tax Department · recruitment RSS via official tax feeds"
        link = entry.get("link", "")
        if endpoint == PIB_RSS:
            doc.update(tags=["central", "upsc"], website=PROFILES[PIB_RSS][4], pdf=link,
                       evidence="Press Information Bureau · Delhi · UPSC recruitment release")
        elif not doc["pdf"] and urlsplit(link).path.lower().endswith(".pdf"):
            doc["pdf"] = link
        items.append(doc)
    return items


def ingest_rss(db, src, scan, items):
    if src.url not in GOV_FEEDS:
        raise PermissionError("Unreviewed government feed")
    for data in items:
        scan.jobs_extracted += 1
        raw = json.dumps(data, ensure_ascii=False, sort_keys=True)
        fingerprint = hashlib.sha256(raw.encode()).hexdigest()
        if db.scalar(select(GovernmentReview.id).where(GovernmentReview.source_id == src.id,
                GovernmentReview.digest == fingerprint)):
            scan.jobs_duplicates += 1
            continue
        try:
            with db.begin_nested():
                # Ordinary RSS headlines, circulars and third-party postings lack sufficient evidence.
                doc = Notice.model_validate(data)
                complete = doc.posts and all(p.criteria for p in doc.posts) and doc.application and website(
                    doc.application).startswith("https://www.incometaxindia.gov.in/recruitment/")
                explicit_update = ((doc.action == "cancelled" and doc.title and
                                    doc.title.lower().startswith("cancellation of recruitment"))
                                   or (doc.action == "extension" and doc.title and
                                       doc.title.lower().startswith("extension of last date")))
                if src.url == PIB_RSS:
                    # Require explicit first-party fields, never promote a generic news headline.
                    complete = (doc.application == "https://upsconline.nic.in/" and doc.start and
                                doc.posts and all(p.criteria for p in doc.posts))
                if ((src.url == TAX and not doc.pdf.startswith("https://www.incometaxindia.gov.in/")) or
                        not (explicit_update or (doc.action in ("new","corrigendum") and complete))):
                    raise ValueError("Official fields or amendment need review")
                row = submit(db, src, doc)
                if doc.action == "new" and doc.start and doc.start > datetime.now(IST).date():
                    row.digest = fingerprint
                    scan.jobs_saved += 1
                    continue
                row.stage = process(db, row)
                row.processed = now()
                row.digest = fingerprint
                if row.stage == "duplicate":
                    scan.jobs_duplicates += 1
                else:
                    scan.jobs_saved += 1
        except ValueError:
            db.add(GovernmentReview(source_id=src.id, payload=raw, digest=fingerprint,
                permission_digest=digest(src.permission), stage="review",
                reason="Check issuer, amendment, deadline, application and PDF against the official notice."))
            scan.jobs_rejected += 1

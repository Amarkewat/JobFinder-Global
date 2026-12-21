"""Isolated Uvicorn entry point for the production browser test only."""
import os
from pathlib import Path
import tempfile
from urllib.parse import urlsplit

import httpx

from backend.app.automation import local
from backend.app.automation.feeds import REMOTIVE, enroll
from backend.app.database import db_path, open_session, now
from backend.app.main import app
from backend.app.models import Permission, Source
from backend.app.net import SafeHttpClient

if (not os.getenv("JOBFINDER_DB") or db_path.name != "test.db"
        or not db_path.is_relative_to(Path(tempfile.gettempdir()).resolve())):
    raise RuntimeError("Browser test requires its isolated temporary database")


def respond(req):
    if req.url.path == "/robots.txt":
        return httpx.Response(200, text="User-agent: *\nAllow: /")
    assert str(req.url) == REMOTIVE
    return httpx.Response(200, json={"jobs": [{
        "title": "Isolated Zephyr Fixture", "company_name": "Browser fixture", "id": 5001,
        "publication_date": now().isoformat(), "candidate_required_location": "Remote",
        "url": "https://remotive.com/remote-jobs/test/isolated-fixture-5001",
        "description": "Fictional browser test only."
    }]})


local.SafeHttpClient = lambda **kw: SafeHttpClient(transport=httpx.MockTransport(respond), **kw)


if __name__ == "__main__":
    with open_session() as db:
        source = Source(name="Test feed", host=urlsplit(REMOTIVE).hostname, url=REMOTIVE, enabled=True,
                        status="approved", kind="api", permitted_method="api")
        db.add(source)
        source.permission = Permission(collection_allowed=True, storage_allowed=True, local_display_allowed=True,
                                       reuse_allowed=True, evidence_url="https://browser.example/terms",
                                       notes="Mock transport only", evidence_quality="terms_documented",
                                       robots_status="allowed", api_available=True, attribution_requirements="Test feed")
        db.flush()
        enroll(db, source)
        db.commit()

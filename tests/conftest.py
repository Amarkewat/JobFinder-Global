"""Verified endpoint facts for isolated positive scanner and publication tests."""
from urllib.parse import urlsplit

import pytest

from backend.app.database import now
from backend.app.models import CareerSite, Company, Permission, Source


@pytest.fixture
def authorized_endpoint():
    def register(session, name, url):
        host = urlsplit(url).hostname
        company = Company(name=name, sector="private", country="IN", website=f"https://{host}/",
                          official_domain=host, website_status="verified", company_status="verified",
                          verification_evidence="Fixture identity check", last_verified_at=now())
        source = Source(name=name, url=url, host=host, kind="official", status="approved",
                        permitted_method="html_permitted", enabled=True)
        session.add_all([company, source])
        session.flush()
        session.add(CareerSite(company_id=company.id, source_id=source.id, url=url, host=host, enabled=True,
                               last_verified_at=now(), verification_status="verified", employer_relationship="same_domain"))
        session.add(Permission(source_id=source.id, collection_allowed=True, storage_allowed=True,
                               commercial_reuse_allowed=True, reuse_allowed=True, republication_allowed=True,
                               evidence_url=f"https://{host}/terms", evidence_quality="explicit_written",
                               notes="Isolated fixture grant", attribution_requirements="Direct link"))
        session.flush()
        return company, source
    return register

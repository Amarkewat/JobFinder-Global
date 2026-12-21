"""Install exact reviewed grants. Unknown or previously registered sources are never modified."""
import argparse
import asyncio
from urllib.parse import urlsplit

from sqlalchemy import select
from backend.app.automation.catalog import GRANTS
from backend.app.automation.feeds import enroll
from backend.app.database import open_session
from backend.app.models import AppSettings, Permission, Source
from backend.app.net import SafeHttpClient
from backend.app.review import log


async def discover(db, client):
    accepted = {}
    for endpoint, grant in GRANTS.items():
        if db.scalar(select(Source.id).where(Source.url == endpoint)):
            continue
        result = await client.check_robots(endpoint, rpm=grant.rpm)
        if result.allowed and result.status in ('allowed', 'partial'):
            accepted[endpoint] = result.status
        else:
            print('Review required', grant.name, result.status)
    return accepted


def install(db, accepted):
    settings = db.get(AppSettings, 1)
    if settings.emergency_stop or settings.local_automation not in ('stopped', 'paused'):
        raise ValueError('Pause private automation for enrollment')
    for endpoint, robots in accepted.items():
        grant = GRANTS[endpoint]
        if db.scalar(select(Source.id).where(Source.url == endpoint)):
            continue
        src = Source(name=grant.name, kind='api', host=urlsplit(endpoint).hostname, url=endpoint,
                     country=grant.country, status='approved', permitted_method='api',
                     enabled=True, scan_frequency_minutes=grant.minutes)
        src.permission = Permission(collection_allowed=True, storage_allowed=True, reuse_allowed=True,
            local_display_allowed=True, republication_allowed=False, commercial_reuse_allowed=False,
            api_available=True, evidence_quality='terms_documented', evidence_url=grant.evidence,
            notes='Reviewed private scheduled API. No resale or public export.',
            terms_summary=grant.terms, attribution_requirements=grant.credit,
            rate_limit_rpm=grant.rpm, robots_status=robots)
        db.add(src)
        db.flush()
        enroll(db, src)
        log(db, 'source', src.id, 'private_schedule_grant', None, 'enrolled',
            minutes=grant.minutes, endpoint=endpoint)
        print('Enrolled', src.id, src.name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    with open_session() as db:
        accepted = asyncio.run(discover(db, SafeHttpClient(db=db, max_requests=6)))
    print(len(accepted), 'new reviewed endpoints eligible')
    if args.apply:
        with open_session() as db:
            install(db, accepted)
            db.commit()

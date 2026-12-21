"""Reviewed grants only. Country filters are requests, never country evidence."""
from dataclasses import dataclass
from datetime import datetime, timezone
import re
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from ..extraction.normalizer import normalize_extracted_job

INDIA = 'https://devglobaljobs.com/api/v1/jobs?limit=100&country=in'
GLOBAL = 'https://devglobaljobs.com/api/v1/jobs?limit=100'
JOBICY = 'https://jobicy.com/api/jobs?count=100'
SWEDEN = 'https://jobsearch.api.jobtechdev.se/search?limit=100&offset=0'
STATUS = 'https://jobicy.com/api/jobs/status?ids='
HIMALAYAS = 'https://himalayas.app/jobs/api'
REGIONAL = {
    f'{HIMALAYAS}/search?country={code}&exclude_worldwide=true&sort=recent': code
    for code in 'JP SG QA ZA NG KE BR US GB CA AU DE FR AR CO PH ID MX NL ES'.split()
}


@dataclass(frozen=True)
class Grant:
    name: str
    country: str | None
    evidence: str
    terms: str
    credit: str
    minutes: int
    rpm: int
    pages: int = 1


def development(country=None):
    return Grant('Dev Global Jobs' + (' · India' if country else ''), country,
                 'https://devglobaljobs.com/developers', 'Internal non-commercial use. GET up to 120 per minute.',
                 'Powered by Dev Global Jobs linked to https://devglobaljobs.com plus the direct posting.',
                 180, 6, 3 if country else 2)


GRANTS = {
    INDIA: development('IN'),
    JOBICY: Grant('Jobicy', None, 'https://jobicy.com/jobs-rss-feed',
                  'Free delayed API for internal dashboards. Synchronize status hourly or less.',
                  'Credit Jobicy and use the returned public listing URL.', 120, 6, 2),
    GLOBAL: development(),
    SWEDEN: Grant('Arbetsförmedlingen · JobSearch', 'SE',
                  'https://data.jobtechdev.se/dataservice/jobsearch/', 'CC0 active advertisements.',
                  'Credit Arbetsförmedlingen and link to Platsbanken.', 180, 4, 2),
    **{url: Grant(f'Himalayas remote · {code}', code, 'https://himalayas.app/api',
                  'Public country search, clause 30A. No redistribution. Remove expired listings.',
                  'Credit Himalayas and retain applicationLink unchanged.', 360, 2)
       for url, code in REGIONAL.items()}
}


def next_page(endpoint, page, payload):
    """Build a bounded continuation from trusted constants, never follow response URLs."""
    if endpoint not in GRANTS or page >= GRANTS[endpoint].pages:
        return None
    if endpoint == JOBICY:
        token = payload.get('nextCursor')
        if token and isinstance(token, str) and re.fullmatch(r'[A-Za-z0-9+/_=:.~-]{1,512}', token):
            return endpoint + '&' + urlencode({'cursor': token})
    if endpoint in (INDIA, GLOBAL) and len(payload['jobs']) == 100:
        return endpoint + f'&offset={100*page}'
    if endpoint == SWEDEN and len(payload['hits']) == 100:
        return endpoint[:-1] + str(100 * page)


def stockholm(value):
    if not value:
        return None
    when = datetime.fromisoformat(value)
    if not when.tzinfo:
        when = when.replace(tzinfo=ZoneInfo('Europe/Stockholm'))
    return when.astimezone(timezone.utc).replace(tzinfo=None)


def mapped(endpoint, row):
    if endpoint in (INDIA, GLOBAL):
        return dict(company_name=row['organization'], title=row['title'], apply_url=row['url'],
                    country=row.get('country'), location=row.get('location') or row.get('country'),
                    posted_at=row['postedAt'], deadline=row.get('closingDate'),
                    employment_type=row.get('jobType'), description=row.get('descriptionExcerpt'),
                    api_category=row.get('category'), ats_provider='devglobaljobs')
    if endpoint == SWEDEN:
        if row.get('removed') is not False:
            return None
        address = row.get('workplace_address') or {}
        country = address.get('country')
        city = address.get('city') or address.get('municipality')
        return dict(company_name=row['employer']['name'], title=row['headline'], apply_url=row['webpage_url'],
                    country='SE' if country == 'Sverige' else country, location_city=city,
                    location=', '.join(x for x in (city, country) if x),
                    posted_at=stockholm(row['publication_date']), deadline=stockholm(row.get('application_deadline')),
                    description=row['description']['text'], ats_provider='jobtech')
    if endpoint == JOBICY:
        return dict(company_name=row['companyName'], title=row['jobTitle'], apply_url=row['url'],
                    posted_at=row['pubDate'], deadline=row['expiryDate'], work_mode='remote',
                    location=row['jobGeo'], employment_type=', '.join(row.get('jobTypeSlugs') or []),
                    description=row.get('jobDescription'), ats_provider='jobicy')


def extract(endpoint, rows):
    for row in rows[:100]:
        try:
            values = mapped(endpoint, row)
            if not values or not row.get('id') or not all(isinstance(values[k], str) and values[k].strip()
                    for k in ('title', 'company_name', 'apply_url', 'location', 'description')):
                continue
            # Keep structured metadata only. Never retain contact or address objects.
            raw = dict(company_name=values['company_name'], expiryDate=values['deadline'])
            yield normalize_extracted_job(source_url=endpoint, requisition_id=str(row['id'])[:120],
                                          page_type='api', raw_data=raw, **values)
        except (KeyError, ValueError, TypeError, AttributeError, OverflowError):
            continue

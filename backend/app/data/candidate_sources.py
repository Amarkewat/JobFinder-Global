"""Registry of the 55 initial candidate job websites, validator & safe external search links."""
from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote_plus, urlsplit


from sqlalchemy import select

from ..database import now
from ..models import Permission, Source
from ..net import AccessRestrictedError, SafeHttpClient, SSRFBlockedError
from ..safety import unblocked, website


@dataclass(frozen=True)
class CandidateSourceDef:
    name: str
    url: str
    category_group: str  # private_fresher | government | international | major_platform
    country: str | None
    kind: str = "third_party"
    suggested_method: str = "manual_only"
    external_search_template: str | None = None
    notes: str = ""


CANDIDATE_SOURCES: tuple[CandidateSourceDef, ...] = (
    # Private and Fresher Jobs (15)
    CandidateSourceDef("FreshersVoice", "https://www.freshersvoice.com/", "private_fresher", "IN"),
    CandidateSourceDef("FreshersNow", "https://www.freshersnow.com/", "private_fresher", "IN"),
    CandidateSourceDef("OffCampusJobs4u", "https://offcampusjobs4u.com/", "private_fresher", "IN"),
    CandidateSourceDef("CampusToDrive", "https://campustodrive.com/", "private_fresher", "IN"),
    CandidateSourceDef("FresherJobAlerts", "https://fresherjobalerts.com/", "private_fresher", "IN"),
    CandidateSourceDef("ClassicJobs", "https://classicjobs.in/", "private_fresher", "IN"),
    CandidateSourceDef("CareerForFreshers", "https://careerforfreshers.com/", "private_fresher", "IN"),
    CandidateSourceDef(
        "Freshersworld",
        "https://www.freshersworld.com/",
        "private_fresher",
        "IN",
        external_search_template="https://www.freshersworld.com/jobs/jobsearch/{q}-jobs",
        notes="Fresher & entry-level portal; link-only external search template configured",
    ),
    CandidateSourceDef("HireClap", "https://www.hireclap.com/", "private_fresher", "IN"),
    CandidateSourceDef("PlacementDrive", "https://placementdrive.in/", "private_fresher", "IN"),
    CandidateSourceDef("Job4Freshers", "https://job4freshers.co.in/", "private_fresher", "IN"),
    CandidateSourceDef("JobUpdates", "https://jobupdates.in/", "private_fresher", "IN"),
    CandidateSourceDef("ConstructionPlacements", "https://www.constructionplacements.com/", "private_fresher", "IN"),
    CandidateSourceDef("JobsCloud", "https://www.jobscloud.in/", "private_fresher", "IN"),
    CandidateSourceDef("JobsKar", "https://www.jobskar.com/", "private_fresher", "IN"),
    # Government Jobs (15)
    CandidateSourceDef("FreeJobAlert", "https://www.freejobalert.com/", "government", "IN"),
    CandidateSourceDef("SarkariResult", "https://www.sarkariresult.com/", "government", "IN"),
    CandidateSourceDef("SarkariExam", "https://www.sarkariexam.com/", "government", "IN"),
    CandidateSourceDef("IndGovtJobs", "https://www.indgovtjobs.in/", "government", "IN"),
    CandidateSourceDef("RecruitmentGuru", "https://www.recruitment.guru/", "government", "IN"),
    CandidateSourceDef("Adda247 Jobs", "https://www.adda247.com/jobs/", "government", "IN"),
    CandidateSourceDef("Testbook Jobs", "https://testbook.com/", "government", "IN"),
    CandidateSourceDef("MahaBharti", "https://mahabharti.in/", "government", "IN"),
    CandidateSourceDef("MahaNMK", "https://www.mahanmk.com/", "government", "IN"),
    CandidateSourceDef("MajhiNaukri", "https://majhinaukri.in/", "government", "IN"),
    CandidateSourceDef("Employment News India", "https://employmentnews.gov.in/", "government", "IN", kind="official"),
    CandidateSourceDef("National Career Service", "https://www.ncs.gov.in/", "government", "IN", kind="official"),
    CandidateSourceDef("Apprenticeship India", "https://www.apprenticeshipindia.gov.in/", "government", "IN", kind="official"),
    CandidateSourceDef("AICTE Internship", "https://internship.aicte-india.org/", "government", "IN", kind="official"),
    CandidateSourceDef("NATS Education Portal", "https://nats.education.gov.in/", "government", "IN", kind="official"),
    # International Jobs (15)
    CandidateSourceDef(
        "RemoteOK",
        "https://remoteok.com/",
        "international",
        None,
        kind="api",
        suggested_method="api",
        external_search_template="https://remoteok.com/remote-{q}-jobs",
        notes="Public remote feed requires attribution & backlink review",
    ),
    CandidateSourceDef("We Work Remotely", "https://weworkremotely.com/", "international", None, kind="rss", suggested_method="rss"),
    CandidateSourceDef(
        "Remotive",
        "https://remotive.com/",
        "international",
        None,
        kind="api",
        suggested_method="api",
        notes="Public API /api/remote-jobs requires attribution & review",
    ),
    CandidateSourceDef("Working Nomads", "https://www.workingnomads.com/", "international", None, kind="api"),
    CandidateSourceDef("Jobspresso", "https://jobspresso.co/", "international", None),
    CandidateSourceDef(
        "Wellfound",
        "https://wellfound.com/",
        "international",
        None,
        suggested_method="external_search_link",
        external_search_template="https://wellfound.com/jobs?q={q}",
    ),
    CandidateSourceDef(
        "Himalayas",
        "https://himalayas.app/",
        "international",
        None,
        kind="api",
        suggested_method="api",
        notes="Public API /jobs/api available for review",
    ),
    CandidateSourceDef("Y Combinator Jobs", "https://www.ycombinator.com/jobs", "international", "US"),
    CandidateSourceDef("EURES Europe", "https://eures.europa.eu/", "international", None, kind="official"),
    CandidateSourceDef("Job Bank Canada", "https://www.jobbank.gc.ca/", "international", "CA", kind="official"),
    CandidateSourceDef("USAJOBS", "https://www.usajobs.gov/", "international", "US", kind="api", suggested_method="api"),
    CandidateSourceDef("UK Find a Job", "https://www.gov.uk/find-a-job", "international", "GB", kind="official"),
    CandidateSourceDef("GulfTalent", "https://www.gulftalent.com/", "international", "AE", suggested_method="external_search_link", external_search_template="https://www.gulftalent.com/jobs/search?search_keyword={q}"),
    CandidateSourceDef("Bayt", "https://www.bayt.com/", "international", "AE", suggested_method="external_search_link", external_search_template="https://www.bayt.com/en/international/jobs/{q}-jobs/"),
    CandidateSourceDef("NaukriGulf", "https://www.naukrigulf.com/", "international", "AE", suggested_method="external_search_link", external_search_template="https://www.naukrigulf.com/{q}-jobs"),
    # Major Job Platforms (10) - default to external search links unless authorized integration exists
    CandidateSourceDef(
        "LinkedIn Jobs",
        "https://www.linkedin.com/jobs/",
        "major_platform",
        None,
        suggested_method="external_search_link",
        external_search_template="https://www.linkedin.com/jobs/search/?keywords={q}&location={location}",
        notes="Restricted platform; use external search link only",
    ),
    CandidateSourceDef(
        "Naukri",
        "https://www.naukri.com/",
        "major_platform",
        "IN",
        suggested_method="external_search_link",
        external_search_template="https://www.naukri.com/jobs-in-india?k={q}&l={location}",
        notes="Restricted platform; use external search link only",
    ),
    CandidateSourceDef(
        "Indeed",
        "https://www.indeed.com/",
        "major_platform",
        None,
        suggested_method="external_search_link",
        external_search_template="https://www.indeed.com/jobs?q={q}&l={location}",
        notes="Restricted platform; use external search link only",
    ),
    CandidateSourceDef(
        "foundit",
        "https://www.foundit.in/",
        "major_platform",
        "IN",
        suggested_method="external_search_link",
        external_search_template="https://www.foundit.in/srp/results?query={q}&locations={location}",
        notes="Restricted platform; use external search link only",
    ),
    CandidateSourceDef(
        "Glassdoor",
        "https://www.glassdoor.com/",
        "major_platform",
        None,
        suggested_method="external_search_link",
        external_search_template="https://www.glassdoor.com/Job/jobs.htm?sc.keyword={q}",
        notes="Restricted platform; use external search link only",
    ),
    CandidateSourceDef(
        "Internshala",
        "https://internshala.com/",
        "major_platform",
        "IN",
        suggested_method="external_search_link",
        external_search_template="https://internshala.com/jobs/{q}-jobs/",
        notes="Restricted platform; use external search link only",
    ),
    CandidateSourceDef(
        "Cutshort",
        "https://cutshort.io/",
        "major_platform",
        "IN",
        suggested_method="external_search_link",
        external_search_template="https://cutshort.io/jobs?q={q}",
        notes="Restricted platform; use external search link only",
    ),
    CandidateSourceDef(
        "Hirist",
        "https://www.hirist.tech/",
        "major_platform",
        "IN",
        suggested_method="external_search_link",
        external_search_template="https://www.hirist.tech/search/{q}.html",
        notes="Restricted platform; use external search link only",
    ),
    CandidateSourceDef(
        "Instahyre",
        "https://www.instahyre.com/",
        "major_platform",
        "IN",
        suggested_method="external_search_link",
        external_search_template="https://www.instahyre.com/search-jobs/?search={q}",
        notes="Restricted platform; use external search link only",
    ),
    CandidateSourceDef(
        "TimesJobs",
        "https://www.timesjobs.com/",
        "major_platform",
        "IN",
        suggested_method="external_search_link",
        external_search_template="https://www.timesjobs.com/candidate/job-search.html?txtKeywords={q}&txtLocation={location}",
        notes="Restricted platform; use external search link only",
    ),
)


def import_candidate_sources(db) -> dict[str, int]:
    """Idempotently register all 55 candidate sources with scraping disabled by default."""
    existing_urls = set(db.scalars(select(Source.url)))
    existing_names = {n.lower() for n in db.scalars(select(Source.name))}
    inserted = 0
    skipped = 0

    for item in CANDIDATE_SOURCES:
        clean_url = website(item.url)
        host = urlsplit(clean_url).hostname or ""
        if clean_url in existing_urls or item.name.lower() in existing_names:
            skipped += 1
            continue

        is_restricted_platform = item.suggested_method == "external_search_link"
        src = Source(
            name=item.name,
            kind=item.kind,
            url=clean_url,
            host=host,
            enabled=False,  # Always disabled until explicitly reviewed & permitted!
            category_group=item.category_group,
            country=item.country,
            status="restricted" if is_restricted_platform else "candidate",
            permitted_method=item.suggested_method,
            external_search_template=item.external_search_template,
            priority=25 if is_restricted_platform else 50,
            scan_frequency_minutes=1440,
            availability_status="unchecked",
            validation_notes=item.notes or "Imported as candidate source; disabled pending permission review.",
        )
        db.add(src)
        db.flush()
        # Create default restrictive Permission row tracking rights explicitly as False
        db.add(
            Permission(
                source_id=src.id,
                collection_allowed=False,
                reuse_allowed=False,
                storage_allowed=False,
                commercial_reuse_allowed=False,
                republication_allowed=False,
                api_available=item.kind == "api",
                rss_available=item.kind == "rss",
                robots_status="unchecked",
                evidence_url=clean_url,
                notes=item.notes or "Candidate source imported; automated collection disabled pending verification.",
            )
        )
        existing_urls.add(clean_url)
        existing_names.add(item.name.lower())
        inserted += 1

    db.commit()
    return {"total_catalog": len(CANDIDATE_SOURCES), "inserted": inserted, "skipped": skipped}


async def validate_candidate_source(db, source: Source, client: SafeHttpClient) -> dict:
    """Validate domain, URL, availability, robots.txt and collection options without enabling scraping."""
    notes: list[str] = []
    rss_found = False
    api_found = False
    robots_status = "unchecked"

    try:
        clean_url = website(source.url)
        ips = client._validate_target(clean_url)[2]
        notes.append(f"DNS resolved {len(ips)} public IP(s)")
    except Exception as exc:
        source.availability_status = "error"
        # A transient outage must never change a grant or remove a block.
        source.last_validated_at = now()
        source.validation_notes = f"Validation failed: {exc}"
        db.commit()
        return {"source_id": source.id, "availability_status": source.availability_status, "notes": source.validation_notes}

    if source.permitted_method == "external_search_link" or source.status in ("blocked", "restricted"):
        source.availability_status = "restricted"
        source.last_validated_at = now()
        source.validation_notes = "; ".join(notes + ["Policy restricted, DNS only"])
        db.commit()
        return {"source_id": source.id, "availability_status": "restricted", "notes": source.validation_notes}

    # Check robots.txt via SSRF-safe client
    try:
        robots = await client.check_robots(clean_url, rpm=12)
        robots_status = robots.status
        notes.append(f"robots={robots.status} ({robots.notes})")
    except SSRFBlockedError as exc:
        source.availability_status = "error"
        # Preserve the operator's authorization decision.
        source.last_validated_at = now()
        source.validation_notes = f"SSRF/block check failed: {exc}"
        db.commit()
        return {"source_id": source.id, "availability_status": source.availability_status, "notes": source.validation_notes}

    if source.permitted_method == "external_search_link" or not robots.allowed:
        availability = "restricted"
        if source.permitted_method == "external_search_link":
            notes.append("External search link only (no automated scraping)")
        elif not robots.allowed:
            notes.append("Disallowed by robots.txt")
    else:
        try:
            resp = await client.fetch(clean_url, rpm=10, method="HEAD", same_host=True)
            availability = "reachable"
            notes.append(f"HTTP {resp.status_code} ({resp.content_type or 'unknown'})")
            ct = resp.content_type.lower()
            if "json" in ct:
                api_found = True
            elif "rss" in ct or "atom" in ct or "xml" in ct:
                rss_found = True
        except AccessRestrictedError as exc:
            availability = "restricted"
            notes.append(f"Access restricted ({exc})")
        except Exception as exc:
            availability = "unreachable"
            notes.append(f"Unreachable ({exc})")

    # Never auto-enable automated scraping! Only update factual validation status.
    source.availability_status = availability
    if source.status == "candidate" and availability == "reachable":
        source.status = "validated"
    elif availability == "restricted" and source.permitted_method == "external_search_link":
        source.status = "restricted"
    source.last_validated_at = now()
    source.validation_notes = "; ".join(notes)

    # Health observations never rewrite the operator's permission record.

    db.commit()
    return {
        "source_id": source.id,
        "name": source.name,
        "url": source.url,
        "availability_status": source.availability_status,
        "robots_status": robots_status,
        "rss_available": rss_found,
        "api_available": api_found,
        "status": source.status,
        "permitted_method": source.permitted_method,
        "notes": source.validation_notes,
    }


def build_external_search_links(
    db,
    q: str = "",
    location: str = "",
    *,
    work_mode: str = "",
    experience: str = "",
    employment_type: str = "",
    fresher_only: bool = False,
) -> list[dict[str, str | bool]]:
    """Return safe external search URLs for the 11+ unblocked restricted/external platforms without scraping."""
    from ..safety import website

    static_fallback = (
        ("LinkedIn Jobs", "www.linkedin.com", "major_platform", "https://www.linkedin.com/jobs/search/?keywords={q}&location={location}"),
        ("Naukri", "www.naukri.com", "major_platform", "https://www.naukri.com/jobs-in-india?k={q}&l={location}"),
        ("Indeed", "www.indeed.com", "major_platform", "https://www.indeed.com/jobs?q={q}&l={location}"),
        ("foundit", "www.foundit.in", "major_platform", "https://www.foundit.in/srp/results?query={q}&locations={location}"),
        ("Glassdoor", "www.glassdoor.com", "major_platform", "https://www.glassdoor.com/Job/jobs.htm?sc.keyword={q}"),
        ("Wellfound", "wellfound.com", "international", "https://wellfound.com/jobs?q={q}"),
        ("Internshala", "internshala.com", "major_platform", "https://internshala.com/jobs/{q}-jobs/"),
        ("Cutshort", "cutshort.io", "major_platform", "https://cutshort.io/jobs?q={q}"),
        ("Hirist", "www.hirist.tech", "major_platform", "https://www.hirist.tech/search/{q}.html"),
        ("Instahyre", "www.instahyre.com", "major_platform", "https://www.instahyre.com/search-jobs/?search={q}"),
        ("Freshersworld", "www.freshersworld.com", "private_fresher", "https://www.freshersworld.com/jobs/jobsearch/{q}-jobs"),
    )
    rows = db.scalars(
        select(Source)
        .where(
            Source.external_search_template.is_not(None),
            Source.status != "blocked",
            unblocked(Source.host),
        )
        .order_by(Source.priority.desc(), Source.name)
    ).all()
    kw_parts = [q.strip() or "software engineer"]
    if employment_type.strip().lower() == "internship":
        kw_parts.append("internship")
    elif fresher_only or experience.strip().lower() == "fresher":
        kw_parts.append("fresher")
    elif experience.strip():
        kw_parts.append(experience.strip())
    if work_mode.strip():
        kw_parts.append(work_mode.strip())

    clean_q = quote_plus(" ".join(kw_parts))
    slug_q = quote_plus((q.strip() or "software").lower().replace(" ", "-")).replace("%2D", "-")
    clean_loc = quote_plus(location.strip() or "India")

    def _render_url(host: str, tpl: str) -> str:
        if "internshala.com" in host:
            if employment_type.strip().lower() == "internship":
                url = f"https://internshala.com/internships/{slug_q}-internship/"
            else:
                url = tpl.replace("{q}", slug_q).replace("{location}", clean_loc)
        elif "freshersworld.com" in host:
            url = tpl.replace("{q}", slug_q).replace("{location}", clean_loc)
        else:
            url = tpl.replace("{q}", clean_q).replace("{location}", clean_loc)
        if "linkedin.com" in host:
            if work_mode == "remote":
                url += "&f_WT=2"
            elif work_mode == "hybrid":
                url += "&f_WT=3"
            elif work_mode == "onsite":
                url += "&f_WT=1"
            if fresher_only or experience == "fresher":
                url += "&f_E=1"
        elif "naukri.com" in host and (fresher_only or experience == "fresher"):
            url += "&experience=0"
        elif "indeed.com" in host and work_mode == "remote":
            url += "&remotejob=1"
        return url

    results: list[dict[str, str | bool]] = []
    seen_hosts: set[str] = set()
    for src in rows:
        tpl = src.external_search_template or ""
        if not tpl:
            continue
        url = _render_url(src.host, tpl)
        seen_hosts.add(src.host)
        results.append(
            {
                "name": src.name,
                "category_group": src.category_group or "major_platform",
                "url": url,
                "host": src.host,
                "external_only": True,
            }
        )
    # Include unblocked default fallback platforms (e.g., Freshersworld when legacy template is null)
    from ..safety import is_host_blocked
    for name, host, cat, tpl in static_fallback:
        if host in seen_hosts:
            continue
        if is_host_blocked(db, host):
            continue
        results.append(
            {
                "name": name,
                "category_group": cat,
                "url": _render_url(host, tpl),
                "host": host,
                "external_only": True,
            }
        )
    return results

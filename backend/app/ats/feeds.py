"""JSON-LD JobPosting, RSS/Atom feed, permitted HTML and public JSON job API extractors."""
from __future__ import annotations

import json
import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup
import feedparser

from ..extraction.normalizer import (
    ExtractedJobData,
    classify_non_vacancy_candidate,
    clean_html_text,
    normalize_extracted_job,
)
from ..safety import website
from ..discovery.india_geo import infer_indian_location


def _as_list(val) -> list:
    if val is None:
        return []
    return val if isinstance(val, list) else [val]


def _extract_location_from_ld(node: dict) -> tuple[str, str | None, str | None, str | None]:
    loc_type = str(node.get("jobLocationType") or "")
    locs = _as_list(node.get("jobLocation"))
    city = None
    state = None
    country = None
    parts: list[str] = []
    for loc in locs:
        if isinstance(loc, dict):
            addr = loc.get("address")
            if isinstance(addr, dict):
                city = city or addr.get("addressLocality")
                state = state or addr.get("addressRegion")
                country = country or addr.get("addressCountry")
                if isinstance(country, dict):
                    country = country.get("name")
                for field_val in (addr.get("addressLocality"), addr.get("addressRegion"), country):
                    if isinstance(field_val, str) and field_val.strip():
                        parts.append(field_val.strip())
            elif isinstance(addr, str) and addr.strip():
                parts.append(addr.strip())
            elif isinstance(loc.get("name"), str):
                parts.append(loc["name"].strip())
    if not parts and "telecommute" in loc_type.lower():
        return "Remote", city, state, country
    return (", ".join(dict.fromkeys(parts)) or "Not specified"), city, state, (str(country)[:2].upper() if isinstance(country, str) and len(country.strip()) == 2 else None)


def _extract_salary_from_ld(node: dict) -> tuple[float | None, float | None, str | None, str | None]:
    base = node.get("baseSalary")
    if not isinstance(base, dict):
        return None, None, None, None
    cur = str(base.get("currency") or "") or None
    val = base.get("value")
    if isinstance(val, dict):
        s_min = val.get("minValue") or val.get("value")
        s_max = val.get("maxValue") or val.get("value")
        try:
            f_min = float(s_min) if s_min is not None else None
        except (TypeError, ValueError):
            f_min = None
        try:
            f_max = float(s_max) if s_max is not None else None
        except (TypeError, ValueError):
            f_max = None
        unit = str(val.get("unitText") or "")
        txt = None
        if f_min is not None or f_max is not None:
            txt = f"{cur or ''} {f_min or ''}-{f_max or ''} {unit}".strip()
        return f_min, f_max, cur, txt
    return None, None, cur, None


def extract_jsonld_jobs(html: str, source_url: str, *, default_company: str | None = None, limit: int = 50) -> list[ExtractedJobData]:
    soup = BeautifulSoup(html, "lxml")
    results: list[ExtractedJobData] = []
    seen_apply: set[str] = set()
    host_fallback = (urlsplit(source_url).hostname or "Employer").split(".")[0].title()

    for script in soup.select('script[type="application/ld+json"]'):
        raw = script.string or script.get_text()
        if not raw or not raw.strip():
            continue
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            continue
        stack = _as_list(payload)
        while stack and len(results) < limit:
            node = stack.pop(0)
            if not isinstance(node, dict):
                continue
            if "@graph" in node:
                stack.extend(_as_list(node["@graph"]))
            node_type = str(node.get("@type") or "").lower()
            if "jobposting" not in node_type:
                continue
            title = str(node.get("title") or "").strip()
            if not title:
                continue
            raw_apply = node.get("url") or node.get("sameAs") or source_url
            try:
                apply_url = website(urljoin(source_url, str(raw_apply)))
            except ValueError:
                continue
            if apply_url in seen_apply:
                continue
            seen_apply.add(apply_url)

            org = node.get("hiringOrganization")
            comp_name = (
                str(org.get("name")).strip()
                if isinstance(org, dict) and org.get("name")
                else (str(org).strip() if isinstance(org, str) and org.strip() else (default_company or host_fallback))
            )
            loc_str, city, state, country = _extract_location_from_ld(node)
            sal_min, sal_max, sal_cur, sal_txt = _extract_salary_from_ld(node)
            work_mode = "remote" if "telecommute" in str(node.get("jobLocationType") or "").lower() else None
            ident = node.get("identifier")
            req_id = str(ident.get("value") if isinstance(ident, dict) else (ident or "")) or None
            skills_raw = node.get("skills")
            skills = [s.strip() for s in skills_raw.split(",")] if isinstance(skills_raw, str) else ([str(s) for s in skills_raw] if isinstance(skills_raw, list) else None)
            emp_raw = node.get("employmentType")
            if isinstance(emp_raw, list):
                emp_raw = emp_raw[0] if emp_raw else None
            qual_raw = node.get("qualifications") or node.get("educationRequirements")
            qual = str(qual_raw.get("credentialCategory") if isinstance(qual_raw, dict) else qual_raw) if qual_raw else None

            results.append(
                normalize_extracted_job(
                    company_name=comp_name,
                    title=title,
                    apply_url=apply_url,
                    source_url=source_url,
                    location=loc_str,
                    country=country,
                    location_state=state,
                    location_city=city,
                    work_mode=work_mode,
                    employment_type=str(emp_raw or ""),
                    requisition_id=req_id,
                    salary_min=sal_min,
                    salary_max=sal_max,
                    salary_currency=sal_cur,
                    salary_text=sal_txt,
                    qualification=qual,
                    skills=skills,
                    vacancy_count=int(node["totalJobOpenings"]) if str(node.get("totalJobOpenings", "")).isdigit() else None,
                    description=str(node.get("description") or ""),
                    posted_at=node.get("datePosted"),
                    deadline=node.get("validThrough"),
                    page_type="json_ld",
                    raw_data=node,
                )
            )
    return results


def extract_rss_jobs(xml_text: str, source_url: str, *, default_company: str | None = None, limit: int = 50) -> list[ExtractedJobData]:
    parsed = feedparser.parse(xml_text)
    feed_title = str(parsed.feed.get("title") or "").strip()
    host_fallback = (urlsplit(source_url).hostname or "Employer").split(".")[0].title()
    results: list[ExtractedJobData] = []
    for entry in parsed.entries[:limit]:
        title = str(entry.get("title") or "").strip()
        link = str(entry.get("link") or "").strip()
        if not title or not link:
            continue
        try:
            apply_url = website(urljoin(source_url, link))
        except ValueError:
            continue
        comp_name = str(entry.get("author") or entry.get("company") or "").strip()
        if not comp_name and ":" in title:
            maybe_comp, maybe_title = [x.strip() for x in title.split(":", 1)]
            if 2 <= len(maybe_comp) <= 60 and len(maybe_title) >= 4:
                comp_name, title = maybe_comp, maybe_title
        comp_name = comp_name or default_company or feed_title or host_fallback
        desc = clean_html_text(entry.get("summary") or entry.get("description") or title)
        tags = [str(t.get("term")) for t in (entry.get("tags") or []) if isinstance(t, dict) and t.get("term")]
        host = (urlsplit(source_url).hostname or "").lower()
        is_remote_board = "weworkremotely.com" in host or "remotive.com" in host or "workingnomads.com" in host
        loc = str(entry.get("location") or ("Remote" if (is_remote_board or "remote" in (title + " " + desc).lower()) else "Not specified"))
        if loc == "Not specified":
            # Only use an explicit leading city-country pair, never incidental mentions in prose.
            lead = re.match(r"^([A-Za-z ]{2,40})[ ,]+India\b", desc, re.I)
            if lead and infer_indian_location(lead[1].strip())[0]:
                loc = f"{lead[1].strip()}, India"
        results.append(
            normalize_extracted_job(
                company_name=comp_name,
                title=title,
                apply_url=apply_url,
                source_url=source_url,
                location=loc,
                work_mode="remote" if is_remote_board else None,
                requisition_id=str(entry.get("id") or "")[:120] or None,
                skills=tags,
                description=desc,
                posted_at=entry.get("published") or entry.get("updated"),
                page_type="rss",
                raw_data={"title": title, "link": apply_url, "id": entry.get("id")},
            )
        )
    return results


def extract_public_api_jobs(json_text: str, source_url: str, *, default_company: str | None = None, limit: int = 50) -> list[ExtractedJobData]:
    """Parse documented public JSON job APIs (Remotive, Himalayas, RemoteOK, USAJobs, or generic job lists)."""
    payload = json.loads(json_text)
    host = (urlsplit(source_url).hostname or "").lower()
    results: list[ExtractedJobData] = []

    if isinstance(payload, dict) and "SearchResult" in payload:
        # USAJOBS Search API structure
        items = (payload.get("SearchResult") or {}).get("SearchResultItems") or []
        for entry in items[:limit]:
            desc_obj = entry.get("MatchedObjectDescriptor") or {}
            title = str(desc_obj.get("PositionTitle") or "").strip()
            apply_uris = desc_obj.get("ApplyURI") or []
            apply_url = str(desc_obj.get("PositionURI") or (apply_uris[0] if apply_uris else None) or "").strip()
            if not title or not apply_url:
                continue
            org = str(desc_obj.get("OrganizationName") or default_company or "").strip()
            if not org:
                continue
            try:
                apply_url = website(apply_url)
            except ValueError:
                continue
            loc_str = str(desc_obj.get("PositionLocationDisplay") or "United States")
            rem = desc_obj.get("PositionRemuneration") or []
            s_min = float(rem[0]["MinimumRange"]) if rem and rem[0].get("MinimumRange") else None
            s_max = float(rem[0]["MaximumRange"]) if rem and rem[0].get("MaximumRange") else None
            qual = str(((desc_obj.get("UserArea") or {}).get("Details") or {}).get("JobSummary") or "")
            results.append(
                normalize_extracted_job(
                    company_name=org,
                    title=title,
                    apply_url=apply_url,
                    source_url=source_url,
                    location=loc_str,
                    country="US",
                    requisition_id=str(entry.get("MatchedObjectId") or ""),
                    salary_min=s_min,
                    salary_max=s_max,
                    salary_currency="USD" if (s_min or s_max) else None,
                    description=qual or title,
                    posted_at=desc_obj.get("PublicationStartDate"),
                    deadline=desc_obj.get("ApplicationCloseDate"),
                    page_type="api",
                    ats_provider="usajobs",
                    raw_data=entry,
                )
            )
        return results

    if isinstance(payload, list):
        # RemoteOK returns metadata dict at index 0 followed by job dicts
        items = [x for x in payload if isinstance(x, dict) and ("position" in x or "title" in x)]
    elif isinstance(payload, dict):
        items = payload.get("jobs") or payload.get("items") or payload.get("data") or payload.get("results") or []
    else:
        return []

    for item in items[:limit]:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or item.get("position") or "").strip()
        comp = str(item.get("company_name") or item.get("company") or item.get("companyName") or default_company or "").strip()
        is_himalayas = "himalayas.app" in host or "applicationLink" in item
        raw_url = str(
            (item.get("applicationLink") if is_himalayas else None)
            or (item.get("url") if host == "remoteok.com" else None)
            or item.get("apply_url")
            or item.get("url")
            or item.get("applicationLink")
            or item.get("guid")
            or ""
        ).strip()
        if host == "himalayas.app" and raw_url != item.get("applicationLink"):
            continue
        if not title or not raw_url:
            continue
        try:
            apply_url = website(urljoin(source_url, raw_url))
        except ValueError:
            continue
        if classify_non_vacancy_candidate(
            title=title,
            apply_url=apply_url,
            company_name=comp or "",
            page_type="api",
            has_job_signals=True,
        ):
            continue
        if not comp:
            comp = (urlsplit(source_url).hostname or "Employer").split(".")[0].title()
        loc = item.get("candidate_required_location") or item.get("locationRestrictions") or item.get("location") or ("Remote" if item.get("remote") is True else "Not specified")
        if isinstance(loc, list):
            loc = ", ".join(str(x) for x in loc if x) or ("Remote" if item.get("remote") is True else "Not specified")
        sal_text = str(item.get("salary") or "") or None
        s_min = item.get("salary_min") or item.get("minSalary")
        s_max = item.get("salary_max") or item.get("maxSalary")
        tags = [str(t) for t in (item.get("tags") or item.get("categories") or item.get("parentCategories") or []) if t]
        desc = str(item.get("description") or item.get("excerpt") or title)
        ats_name = (
            "remotive"
            if "remotive.com" in host
            else (
                "himalayas"
                if "himalayas.app" in host
                else (
                    "remoteok"
                    if "remoteok.com" in host
                    else ("arbeitnow" if "arbeitnow.com" in host else "public_api")
                )
            )
        )
        emp_raw = item.get("job_type") or item.get("employmentType")
        if not emp_raw and isinstance(item.get("job_types"), list):
            emp_raw = ", ".join(str(x) for x in item["job_types"] if x)
        mode_val = "remote" if ats_name in ("remotive", "himalayas", "remoteok") or item.get("remote") is True else None
        results.append(
            normalize_extracted_job(
                company_name=comp,
                title=title,
                apply_url=apply_url,
                source_url=source_url,
                location=str(loc),
                work_mode=mode_val,
                employment_type=str(emp_raw or ""),
                requisition_id=str(item.get("id") or item.get("slug") or item.get("guid") or "")[:120] or None,
                salary_min=float(s_min) if isinstance(s_min, (int, float)) else None,
                salary_max=float(s_max) if isinstance(s_max, (int, float)) else None,
                salary_currency=str(item.get("currency") or "") or None,
                salary_text=sal_text,
                skills=tags,
                api_category=str(item.get("category") or "") or None,
                description=desc,
                posted_at=item.get("publication_date") or item.get("pubDate") or item.get("date") or item.get("created_at"),
                deadline=item.get("expiryDate") or item.get("deadline"),
                page_type="api",
                ats_provider=ats_name,
                raw_data=item,
            )
        )
    return results


_JOB_LINK_RE = re.compile(
    r"/(?:jobs?|careers?|openings?|positions?|vacancies|role)/[^/#?]+",
    re.IGNORECASE,
)
_NAV_CONTAINER_TAGS = ("nav", "header", "footer", "aside")
_NAV_CLASS_RE = re.compile(r"\b(?:nav|navbar|menu|header|footer|sidebar|breadcrumbs?|pagination)\b", re.IGNORECASE)
_BOARD_TITLE_RE = re.compile(
    r"\b(?:job\s+board|job\s+search|find\s+jobs|search\s+tools?|career\s+advice|top\s+countries|top\s+skills)\b",
    re.IGNORECASE,
)
_HTML_JOB_CARD_HINT_RE = re.compile(
    r"\b(?:apply|location|remote|hybrid|onsite|full[- ]?time|part[- ]?time|intern|experience|years?|salary|inr|usd|closing|deadline|requisition|req\s*id|bengaluru|mumbai|pune|hyderabad|delhi|chennai)\b",
    re.IGNORECASE,
)


def _in_navigation_container(anchor) -> bool:
    parent = anchor.parent
    while parent is not None and getattr(parent, "name", None) not in (None, "[document]", "body", "html"):
        if parent.name in _NAV_CONTAINER_TAGS:
            return True
        if str(parent.get("role") or "").lower() == "navigation":
            return True
        cls = " ".join(parent.get("class") or [])
        pid = str(parent.get("id") or "")
        if _NAV_CLASS_RE.search(f"{cls} {pid}"):
            return True
        parent = parent.parent
    return False


def extract_html_jobs_with_diagnostics(
    html: str,
    source_url: str,
    *,
    default_company: str | None = None,
    limit: int = 30,
) -> tuple[list[ExtractedJobData], list[dict[str, str]]]:
    """Permitted HTML fallback: prefers JobPosting JSON-LD, rejecting nav/category/advice/homepage links."""
    ld_jobs = extract_jsonld_jobs(html, source_url, default_company=default_company, limit=limit)
    if ld_jobs:
        filtered: list[ExtractedJobData] = []
        rejected: list[dict[str, str]] = []
        for item in ld_jobs:
            bad = classify_non_vacancy_candidate(
                title=item.title,
                apply_url=item.apply_url,
                company_name=item.company_name,
                location=item.location,
                description=item.description,
                page_type="json_ld",
                requisition_id=item.requisition_id,
                posted_at=item.posted_at,
                has_job_signals=True,
            )
            if bad:
                rejected.append({"title": item.title[:120], "url": item.apply_url[:300], "code": bad[0], "reason": bad[1]})
            else:
                filtered.append(item)
        return filtered, rejected

    soup = BeautifulSoup(html, "lxml")
    page_title = soup.title.get_text(" ", strip=True) if soup.title else ""
    host = (urlsplit(source_url).hostname or "").lower()
    inferred_comp = page_title.split("|")[0].split("-")[0].strip()[:80] if page_title else host.split(".")[0].title()
    if default_company:
        comp = default_company
    elif _BOARD_TITLE_RE.search(page_title) or _BOARD_TITLE_RE.search(inferred_comp):
        comp = ""  # Refuse synthetic aggregator page titles as company identity
    else:
        comp = inferred_comp

    # Remove script/style and obvious chrome blocks from HTML anchor parsing
    for tag in soup(["script", "style", "noscript", "nav", "header", "footer", "aside"]):
        tag.decompose()

    results: list[ExtractedJobData] = []
    rejected: list[dict[str, str]] = []
    seen: set[str] = set()

    for anchor in soup.select("a[href]"):
        href = str(anchor.get("href") or "").strip()
        text = re.sub(r"\s+", " ", anchor.get_text(" ", strip=True))
        if not href or len(text) < 4 or len(text) > 140:
            continue
        abs_url = urljoin(source_url, href)
        try:
            clean_apply = website(abs_url)
        except ValueError:
            continue
        if clean_apply in seen:
            continue

        if _in_navigation_container(anchor):
            rejected.append({"title": text[:120], "url": clean_apply[:300], "code": "NAV_LINK", "reason": "Anchor inside navigation/menu container"})
            continue

        path = urlsplit(clean_apply).path
        if not _JOB_LINK_RE.search(path):
            bad_non = classify_non_vacancy_candidate(
                title=text,
                apply_url=clean_apply,
                company_name=comp,
                page_type="html",
                has_job_signals=False,
            )
            if bad_non and bad_non[0] in {"CATEGORY_OR_DIRECTORY_PAGE", "SKILL_OR_COUNTRY_DIRECTORY", "AI_TOOL_PAGE", "SEARCH_OR_FILTER_PAGE"}:
                rejected.append({"title": text[:120], "url": clean_apply[:300], "code": bad_non[0], "reason": bad_non[1]})
            continue
        seen.add(clean_apply)

        parent_text = clean_html_text(anchor.parent.get_text(" ", strip=True) if anchor.parent else text, max_len=500)
        has_card_signal = bool(
            comp
            and (
                anchor.find_parent(attrs={"data-job-id": True}) is not None
                or anchor.find_parent(class_=re.compile(r"(?:job|posting|opening|vacancy|career-item|role)", re.IGNORECASE)) is not None
                or (len(parent_text) > len(text) + 12 and _HTML_JOB_CARD_HINT_RE.search(parent_text))
            )
        )
        bad = classify_non_vacancy_candidate(
            title=text,
            apply_url=clean_apply,
            company_name=comp,
            location="Not specified",
            description=parent_text,
            page_type="html",
            has_job_signals=has_card_signal,
        )
        if bad:
            rejected.append({"title": text[:120], "url": clean_apply[:300], "code": bad[0], "reason": bad[1]})
            continue

        eff_comp = comp or host.split(".")[0].title()
        results.append(
            normalize_extracted_job(
                company_name=eff_comp,
                title=text,
                apply_url=clean_apply,
                source_url=source_url,
                location="Not specified",
                description=f"{text} at {eff_comp}. {parent_text}".strip(),
                page_type="html",
                raw_data={"title": text, "url": clean_apply},
            )
        )
        if len(results) >= limit:
            break
    return results, rejected


def extract_html_jobs(html: str, source_url: str, *, default_company: str | None = None, limit: int = 30) -> list[ExtractedJobData]:
    """Permitted HTML fallback: prefers JobPosting JSON-LD, rejecting nav/directory/marketing false positives."""
    jobs, _ = extract_html_jobs_with_diagnostics(html, source_url, default_company=default_company, limit=limit)
    return jobs

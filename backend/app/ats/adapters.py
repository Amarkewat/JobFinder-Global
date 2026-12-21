"""Documented public ATS adapters: Greenhouse, Lever, Ashby, SmartRecruiters and Workday."""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
import re
from typing import Protocol
from urllib.parse import quote_plus, urljoin, urlsplit

from ..extraction.normalizer import ExtractedJobData, clean_html_text, normalize_extracted_job
from ..net import SafeHttpClient


class ATSAdapter(Protocol):
    name: str

    def matches(self, url: str) -> bool: ...

    async def collect(
        self,
        url: str,
        client: SafeHttpClient,
        *,
        company_name: str | None = None,
        rpm: int = 15,
        limit: int = 50,
    ) -> list[ExtractedJobData]: ...


@dataclass(frozen=True)
class _ParsedSalary:
    min_val: float | None = None
    max_val: float | None = None
    currency: str | None = None
    text: str | None = None


def _safe_float(val: object) -> float | None:
    try:
        return float(val) if val is not None else None
    except (TypeError, ValueError):
        return None


class GreenhouseAdapter:
    name = "greenhouse"

    def matches(self, url: str) -> bool:
        host = (urlsplit(url).hostname or "").lower()
        return host in {"boards.greenhouse.io", "job-boards.greenhouse.io", "boards-api.greenhouse.io"}

    @staticmethod
    def _token(url: str) -> str:
        parts = [p for p in urlsplit(url).path.strip("/").split("/") if p]
        if urlsplit(url).hostname == "boards-api.greenhouse.io" and len(parts) >= 3 and parts[1] == "boards":
            return parts[2]
        if parts:
            return parts[0]
        raise ValueError(f"Cannot extract Greenhouse board token from {url}")

    async def collect(
        self,
        url: str,
        client: SafeHttpClient,
        *,
        company_name: str | None = None,
        rpm: int = 15,
        limit: int = 50,
    ) -> list[ExtractedJobData]:
        token = self._token(url)
        api_url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"
        robots = await client.check_robots(api_url, rpm=rpm)
        if not robots.allowed:
            raise PermissionError(f"Greenhouse API disallowed by robots.txt ({robots.notes})")
        resp = await client.fetch(api_url, rpm=rpm)
        data = json.loads(resp.text)
        jobs_raw = data.get("jobs", []) if isinstance(data, dict) else []
        inferred_company = company_name or token.replace("-", " ").title()
        results: list[ExtractedJobData] = []
        for item in jobs_raw[:limit]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            apply_url = str(item.get("absolute_url") or "").strip()
            if not title or not apply_url:
                continue
            loc = str((item.get("location") or {}).get("name") or "Not specified")
            content = clean_html_text(item.get("content") or "")
            depts = [d.get("name", "") for d in (item.get("departments") or []) if isinstance(d, dict) and d.get("name")]
            desc = (f"Departments: {', '.join(depts)}\n\n" if depts else "") + content
            results.append(
                normalize_extracted_job(
                    company_name=inferred_company,
                    title=title,
                    apply_url=apply_url,
                    source_url=url,
                    location=loc,
                    requisition_id=str(item.get("internal_job_id") or item.get("id") or ""),
                    description=desc,
                    posted_at=item.get("first_published"),
                    page_type="ats_board",
                    ats_provider=self.name,
                    raw_data=item,
                )
            )
        return results


class LeverAdapter:
    name = "lever"

    def matches(self, url: str) -> bool:
        host = (urlsplit(url).hostname or "").lower()
        return host in {"jobs.lever.co", "api.lever.co"}

    @staticmethod
    def _slug(url: str) -> str:
        parts = [p for p in urlsplit(url).path.strip("/").split("/") if p]
        if urlsplit(url).hostname == "api.lever.co" and len(parts) >= 3 and parts[1] == "postings":
            return parts[2]
        if parts:
            return parts[0]
        raise ValueError(f"Cannot extract Lever company slug from {url}")

    async def collect(
        self,
        url: str,
        client: SafeHttpClient,
        *,
        company_name: str | None = None,
        rpm: int = 15,
        limit: int = 50,
    ) -> list[ExtractedJobData]:
        slug = self._slug(url)
        api_url = f"https://api.lever.co/v0/postings/{slug}?mode=json&limit={max(1, min(limit, 100))}"
        robots = await client.check_robots(api_url, rpm=rpm)
        if not robots.allowed:
            raise PermissionError(f"Lever API disallowed by robots.txt ({robots.notes})")
        resp = await client.fetch(api_url, rpm=rpm)
        items = json.loads(resp.text)
        if not isinstance(items, list):
            return []
        inferred_company = company_name or slug.replace("-", " ").title()
        results: list[ExtractedJobData] = []
        for item in items[:limit]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("text") or "").strip()
            apply_url = str(item.get("applyUrl") or item.get("hostedUrl") or "").strip()
            if not title or not apply_url:
                continue
            cats = item.get("categories") or {}
            loc = str(cats.get("location") or "Not specified")
            commitment = str(cats.get("commitment") or "")
            workplace = str(item.get("workplaceType") or "")
            desc_parts = [str(item.get("descriptionPlain") or clean_html_text(item.get("description")))]
            for lst in item.get("lists") or []:
                if isinstance(lst, dict):
                    heading = str(lst.get("text") or "").strip()
                    body = clean_html_text(lst.get("content") or "")
                    if heading or body:
                        desc_parts.append(f"{heading}\n{body}".strip())
            sal = item.get("salaryRange") or {}
            sal_min = _safe_float(sal.get("min"))
            sal_max = _safe_float(sal.get("max"))
            sal_cur = str(sal.get("currency") or "") or None
            sal_txt = f"{sal_cur or ''} {sal_min}-{sal_max}".strip() if (sal_min or sal_max) else None

            results.append(
                normalize_extracted_job(
                    company_name=inferred_company,
                    title=title,
                    apply_url=apply_url,
                    source_url=url,
                    location=loc,
                    work_mode=workplace,
                    employment_type=commitment,
                    requisition_id=str(item.get("id") or ""),
                    salary_min=sal_min,
                    salary_max=sal_max,
                    salary_currency=sal_cur,
                    salary_text=sal_txt,
                    description="\n\n".join(p for p in desc_parts if p),
                    posted_at=item.get("createdAt"),
                    page_type="ats_board",
                    ats_provider=self.name,
                    raw_data=item,
                )
            )
        return results


class AshbyAdapter:
    name = "ashby"

    def matches(self, url: str) -> bool:
        host = (urlsplit(url).hostname or "").lower()
        return host in {"jobs.ashbyhq.com", "api.ashbyhq.com"}

    @staticmethod
    def _org(url: str) -> str:
        parts = [p for p in urlsplit(url).path.strip("/").split("/") if p]
        if urlsplit(url).hostname == "api.ashbyhq.com" and len(parts) >= 3 and parts[1] == "job-board":
            return parts[2]
        if parts:
            return parts[0]
        raise ValueError(f"Cannot extract Ashby organization slug from {url}")

    async def collect(
        self,
        url: str,
        client: SafeHttpClient,
        *,
        company_name: str | None = None,
        rpm: int = 15,
        limit: int = 50,
    ) -> list[ExtractedJobData]:
        org = self._org(url)
        api_url = f"https://api.ashbyhq.com/posting-api/job-board/{org}?includeCompensation=true"
        robots = await client.check_robots(api_url, rpm=rpm)
        if not robots.allowed:
            raise PermissionError(f"Ashby API disallowed by robots.txt ({robots.notes})")
        resp = await client.fetch(api_url, rpm=rpm)
        data = json.loads(resp.text)
        jobs_raw = data.get("jobs", []) if isinstance(data, dict) else []
        inferred_company = company_name or org.replace("-", " ").title()
        results: list[ExtractedJobData] = []
        for item in jobs_raw[:limit]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            apply_url = str(item.get("applyUrl") or item.get("jobUrl") or "").strip()
            if not title or not apply_url:
                continue
            loc = str(item.get("location") or ("Remote" if item.get("isRemote") else "Not specified"))
            workplace = "remote" if item.get("isRemote") else str(item.get("workplaceType") or "")
            comp = item.get("compensation") or {}
            sal_txt = str(comp.get("compensationTierSummary") or "") or None
            results.append(
                normalize_extracted_job(
                    company_name=inferred_company,
                    title=title,
                    apply_url=apply_url,
                    source_url=url,
                    location=loc,
                    work_mode=workplace,
                    employment_type=str(item.get("employmentType") or ""),
                    requisition_id=str(item.get("id") or ""),
                    salary_text=sal_txt,
                    description=str(item.get("descriptionPlain") or clean_html_text(item.get("descriptionHtml"))),
                    posted_at=item.get("publishedAt"),
                    page_type="ats_board",
                    ats_provider=self.name,
                    raw_data=item,
                )
            )
        return results


class SmartRecruitersAdapter:
    name = "smartrecruiters"

    def matches(self, url: str) -> bool:
        host = (urlsplit(url).hostname or "").lower()
        return host in {"jobs.smartrecruiters.com", "api.smartrecruiters.com"}

    @staticmethod
    def _company_id(url: str) -> str:
        parts = [p for p in urlsplit(url).path.strip("/").split("/") if p]
        if urlsplit(url).hostname == "api.smartrecruiters.com" and len(parts) >= 3 and parts[1] == "companies":
            return parts[2]
        if parts:
            return parts[0]
        raise ValueError(f"Cannot extract SmartRecruiters company ID from {url}")

    async def collect(
        self,
        url: str,
        client: SafeHttpClient,
        *,
        company_name: str | None = None,
        rpm: int = 15,
        limit: int = 50,
    ) -> list[ExtractedJobData]:
        comp_id = self._company_id(url)
        api_url = f"https://api.smartrecruiters.com/v1/companies/{comp_id}/postings?limit={min(limit, 100)}"
        robots = await client.check_robots(api_url, rpm=rpm)
        if not robots.allowed:
            raise PermissionError(f"SmartRecruiters API disallowed by robots.txt ({robots.notes})")
        resp = await client.fetch(api_url, rpm=rpm)
        data = json.loads(resp.text)
        postings = data.get("content", []) if isinstance(data, dict) else []
        inferred_company = company_name or str((data.get("company") or {}).get("name") or comp_id)
        results: list[ExtractedJobData] = []
        for item in postings[:limit]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("name") or "").strip()
            pid = str(item.get("id") or "")
            if not title or not pid:
                continue
            apply_url = str(item.get("applyUrl") or f"https://jobs.smartrecruiters.com/{comp_id}/{pid}")
            loc_obj = item.get("location") or {}
            city = str(loc_obj.get("city") or "") or None
            region = str(loc_obj.get("region") or "") or None
            country = str(loc_obj.get("country") or "") or None
            loc_parts = [p for p in (city, region, country) if p]
            loc = ", ".join(loc_parts) or ("Remote" if loc_obj.get("remote") else "Not specified")
            work_mode = "remote" if loc_obj.get("remote") else "onsite"
            emp_type = str((item.get("typeOfEmployment") or {}).get("label") or "")
            exp_label = str((item.get("experienceLevel") or {}).get("label") or "") or None
            comp_label = str((item.get("company") or {}).get("name") or inferred_company)
            dept = str((item.get("department") or {}).get("label") or "")
            desc = f"{title} at {comp_label}"
            if dept:
                desc += f"\nDepartment: {dept}"
            if exp_label:
                desc += f"\nExperience level: {exp_label}"

            results.append(
                normalize_extracted_job(
                    company_name=comp_label,
                    title=title,
                    apply_url=apply_url,
                    source_url=url,
                    location=loc,
                    country=country,
                    location_state=region,
                    location_city=city,
                    work_mode=work_mode,
                    employment_type=emp_type,
                    requisition_id=str(item.get("uuid") or pid),
                    experience_text=exp_label,
                    description=desc,
                    posted_at=item.get("releasedDate"),
                    page_type="ats_board",
                    ats_provider=self.name,
                    raw_data=item,
                )
            )
        return results


class WorkdayAdapter:
    name = "workday"

    def matches(self, url: str) -> bool:
        host = (urlsplit(url).hostname or "").lower()
        return bool(re.search(r"\.wd\d+\.myworkdayjobs\.com$", host))

    @staticmethod
    def _cxs_endpoint(url: str) -> tuple[str, str]:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
        tenant = host.split(".")[0]
        segs = [s for s in parts.path.strip("/").split("/") if s]
        # Handle optional locale prefix like /en-US/site_name
        site = segs[1] if len(segs) >= 2 and re.fullmatch(r"[a-z]{2}(?:-[A-Z]{2})?", segs[0]) else (segs[0] if segs else "External")
        return f"https://{host}/wday/cxs/{tenant}/{site}/jobs", tenant

    async def collect(
        self,
        url: str,
        client: SafeHttpClient,
        *,
        company_name: str | None = None,
        rpm: int = 8,
        limit: int = 25,
    ) -> list[ExtractedJobData]:
        robots = await client.check_robots(url, rpm=rpm)
        if not robots.allowed:
            raise PermissionError(f"Workday site disallowed by robots.txt ({robots.notes})")
        cxs_url, tenant = self._cxs_endpoint(url)
        cxs_robots = await client.check_robots(cxs_url, rpm=rpm)
        if not cxs_robots.allowed:
            raise PermissionError(f"Workday CXS endpoint disallowed by robots.txt ({cxs_robots.notes})")

        resp = await client.fetch(
            cxs_url,
            method="POST",
            json_body={"appliedFacets": {}, "limit": min(limit, 20), "offset": 0, "searchText": ""},
            extra_headers={"Accept": "application/json", "Content-Type": "application/json"},
            rpm=rpm,
        )
        data = json.loads(resp.text)
        postings = data.get("jobPostings", []) if isinstance(data, dict) else []
        inferred_company = company_name or tenant.replace("-", " ").title()
        base_origin = f"https://{urlsplit(url).hostname}"
        results: list[ExtractedJobData] = []
        for item in postings[:limit]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            ext_path = str(item.get("externalPath") or "").strip()
            if not title or not ext_path:
                continue
            apply_url = urljoin(base_origin, ext_path)
            loc = str(item.get("locationsText") or "Not specified")
            posted = item.get("postedOn")
            bullets = [str(b) for b in (item.get("bulletFields") or []) if b]
            req_id = bullets[0] if bullets else None
            desc = f"{title} at {inferred_company}. Location: {loc}."
            if bullets:
                desc += "\n" + " · ".join(bullets)
            results.append(
                normalize_extracted_job(
                    company_name=inferred_company,
                    title=title,
                    apply_url=apply_url,
                    source_url=url,
                    location=loc,
                    requisition_id=req_id,
                    description=desc,
                    posted_at=posted if isinstance(posted, str) and re.match(r"^\d{4}-\d{2}-\d{2}", posted) else None,
                    page_type="ats_board",
                    ats_provider=self.name,
                    raw_data=item,
                )
            )
        return results


class RecruiteeAdapter:
    name = "recruitee"

    def matches(self, url: str) -> bool:
        host = (urlsplit(url).hostname or "").lower()
        return bool(re.fullmatch(r"[a-z0-9-]+\.recruitee\.com", host))

    async def collect(
        self,
        url: str,
        client: SafeHttpClient,
        *,
        company_name: str | None = None,
        rpm: int = 12,
        limit: int = 50,
    ) -> list[ExtractedJobData]:
        host = (urlsplit(url).hostname or "").lower()
        slug = host.split(".")[0]
        api_url = f"https://{host}/api/offers/"
        robots = await client.check_robots(api_url, rpm=rpm)
        if not robots.allowed:
            raise PermissionError(f"Recruitee offers API disallowed by robots.txt ({robots.notes})")
        resp = await client.fetch(api_url, rpm=rpm)
        data = json.loads(resp.text)
        offers = data.get("offers", []) if isinstance(data, dict) else []
        inferred_company = company_name or slug.replace("-", " ").title()
        results: list[ExtractedJobData] = []
        for item in offers[:limit]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            apply_url = str(item.get("careers_apply_url") or item.get("apply_url") or item.get("careers_url") or "").strip()
            if not title or not apply_url:
                continue
            loc = str(item.get("location") or ("Remote" if item.get("remote") else "Not specified"))
            work_mode = "remote" if str(item.get("remote") or "").lower() in ("true", "remote", "1") else ("hybrid" if item.get("hybrid") else "onsite")
            desc = clean_html_text(item.get("description") or "")
            reqs = clean_html_text(item.get("requirements") or "")
            full_desc = "\n\n".join(p for p in (desc, reqs) if p)
            results.append(
                normalize_extracted_job(
                    company_name=str(item.get("company_name") or inferred_company),
                    title=title,
                    apply_url=apply_url,
                    source_url=url,
                    location=loc,
                    country=str(item.get("country_code") or item.get("country") or "") or None,
                    location_city=str(item.get("city") or "") or None,
                    work_mode=work_mode,
                    employment_type=str(item.get("employment_type") or item.get("employment_type_code") or ""),
                    experience_text=str(item.get("experience") or item.get("experience_code") or "") or None,
                    requisition_id=str(item.get("id") or item.get("slug") or ""),
                    description=full_desc,
                    posted_at=item.get("published_at") or item.get("created_at"),
                    page_type="ats_board",
                    ats_provider=self.name,
                    raw_data=item,
                )
            )
        return results


class WorkableAdapter:
    name = "workable"

    def matches(self, url: str) -> bool:
        host = (urlsplit(url).hostname or "").lower()
        return host == "apply.workable.com"

    @staticmethod
    def _account(url: str) -> str:
        segs = [p for p in urlsplit(url).path.strip("/").split("/") if p]
        if len(segs) >= 5 and segs[0] == "api" and segs[3] == "accounts":
            return segs[4]
        if segs:
            return segs[0]
        raise ValueError(f"Cannot extract Workable account slug from {url}")

    async def collect(
        self,
        url: str,
        client: SafeHttpClient,
        *,
        company_name: str | None = None,
        rpm: int = 12,
        limit: int = 50,
    ) -> list[ExtractedJobData]:
        account = self._account(url)
        api_url = f"https://apply.workable.com/api/v1/widget/accounts/{account}"
        robots = await client.check_robots(api_url, rpm=rpm)
        if not robots.allowed:
            raise PermissionError(f"Workable widget API disallowed by robots.txt ({robots.notes})")
        resp = await client.fetch(api_url, rpm=rpm)
        data = json.loads(resp.text)
        jobs_raw = data.get("jobs", []) if isinstance(data, dict) else []
        inferred_company = company_name or str(data.get("name") or account.replace("-", " ").title())
        results: list[ExtractedJobData] = []
        for item in jobs_raw[:limit]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            apply_url = str(item.get("apply_url") or item.get("url") or "").strip()
            if not title or not apply_url:
                continue
            loc_obj = item.get("location") if isinstance(item.get("location"), dict) else {}
            city = str(item.get("city") or loc_obj.get("city") or "") or None
            state = str(item.get("state") or loc_obj.get("region") or "") or None
            country = str(item.get("country_code") or loc_obj.get("country_code") or item.get("country") or "") or None
            loc = ", ".join(p for p in (city, state, country) if p) or ("Remote" if item.get("telecommuting") else "Not specified")
            work_mode = "remote" if (item.get("telecommuting") or item.get("remote")) else str(item.get("workplace_type") or "")
            desc = "\n\n".join(
                p for p in (clean_html_text(item.get("description") or ""), clean_html_text(item.get("requirements") or "")) if p
            )
            results.append(
                normalize_extracted_job(
                    company_name=inferred_company,
                    title=title,
                    apply_url=apply_url,
                    source_url=url,
                    location=loc,
                    country=country,
                    location_state=state,
                    location_city=city,
                    work_mode=work_mode,
                    employment_type=str(item.get("employment_type") or ""),
                    experience_text=str(item.get("experience") or "") or None,
                    requisition_id=str(item.get("shortcode") or item.get("id") or ""),
                    description=desc,
                    posted_at=item.get("published_on"),
                    page_type="ats_board",
                    ats_provider=self.name,
                    raw_data=item,
                )
            )
        return results


class OracleRecruitingAdapter:
    name = "oracle_recruiting"

    def matches(self, url: str) -> bool:
        low = url.lower()
        host = (urlsplit(low).hostname or "").lower()
        return bool(re.fullmatch(r"[a-z0-9.-]+\.fa\.[a-z0-9-]+\.oraclecloud\.com", host)) and (
            "candidateexperience" in low or "recruitingcej" in low
        )

    async def collect(
        self,
        url: str,
        client: SafeHttpClient,
        *,
        company_name: str | None = None,
        rpm: int = 8,
        limit: int = 25,
    ) -> list[ExtractedJobData]:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
        tenant = host.split(".")[0]
        segs = [s for s in parts.path.strip("/").split("/") if s]
        site_id = "CX"
        for i, s in enumerate(segs):
            if s.lower() == "sites" and i + 1 < len(segs):
                site_id = segs[i + 1]
                break
        api_url = (
            f"https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitions"
            f"?onlyData=true&expand=requisitionList&finder=findReqs;siteNumber={site_id},limit={min(limit, 25)}"
        )
        robots = await client.check_robots(api_url, rpm=rpm)
        if not robots.allowed:
            raise PermissionError(f"Oracle Recruiting CE API disallowed by robots.txt ({robots.notes})")
        resp = await client.fetch(api_url, rpm=rpm)
        data = json.loads(resp.text)
        items_outer = data.get("items", []) if isinstance(data, dict) else []
        reqs = items_outer[0].get("requisitionList", []) if items_outer and isinstance(items_outer[0], dict) else []
        inferred_company = company_name or tenant.replace("-", " ").title()
        results: list[ExtractedJobData] = []
        for item in reqs[:limit]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("Title") or "").strip()
            rid = str(item.get("Id") or "").strip()
            if not title or not rid:
                continue
            loc = str(item.get("PrimaryLocation") or "Not specified")
            apply_url = f"https://{host}/hcmUI/CandidateExperience/en/sites/{site_id}/job/{rid}"
            results.append(
                normalize_extracted_job(
                    company_name=inferred_company,
                    title=title,
                    apply_url=apply_url,
                    source_url=url,
                    location=loc,
                    work_mode=str(item.get("WorkplaceType") or ""),
                    requisition_id=rid,
                    description=clean_html_text(item.get("ShortDescriptionStr") or title),
                    posted_at=item.get("PostedDate"),
                    page_type="ats_board",
                    ats_provider=self.name,
                    raw_data=item,
                )
            )
        return results


class TeamtailorAdapter:
    """Public Teamtailor RSS feed adapter (/jobs.rss) without private API token bypass."""

    name = "teamtailor"

    def matches(self, url: str) -> bool:
        host = (urlsplit(url).hostname or "").lower()
        return bool(re.fullmatch(r"(?:jobs|career|[a-z0-9-]+)\.teamtailor\.com", host))

    async def collect(
        self,
        url: str,
        client: SafeHttpClient,
        *,
        company_name: str | None = None,
        rpm: int = 12,
        limit: int = 50,
    ) -> list[ExtractedJobData]:
        from .feeds import extract_rss_jobs

        parts = urlsplit(url)
        rss_url = f"https://{parts.hostname}/jobs.rss" if not parts.path.endswith(".rss") else url
        robots = await client.check_robots(rss_url, rpm=rpm)
        if not robots.allowed:
            raise PermissionError(f"Teamtailor RSS feed disallowed by robots.txt ({robots.notes})")
        resp = await client.fetch(rss_url, rpm=rpm)
        slug = (parts.hostname or "teamtailor").split(".")[0]
        inferred = company_name or (slug.replace("-", " ").title() if slug not in ("jobs", "career") else "Employer")
        jobs = extract_rss_jobs(resp.text, rss_url, default_company=inferred, limit=limit)
        for job in jobs:
            job.ats_provider = self.name
            job.page_type = "ats_board"
        return jobs


USAJOBS_URL = "https://data.usajobs.gov/api/search"


def usajobs_credentials():
    key = os.getenv("USAJOBS_API_KEY", "").strip()
    agent = os.getenv("USAJOBS_USER_AGENT", "").strip()
    if re.fullmatch(r"[!-~]{1,512}", key) and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", agent) and agent.isascii():
        return key, agent
    return None


class USAJOBSAdapter:
    """Official US Federal OPM USAJOBS API adapter (17 U.S.C. 105 public domain data, requires free local API key)."""

    name = "usajobs"

    def matches(self, url: str) -> bool:
        host = (urlsplit(url).hostname or "").lower()
        return host == "data.usajobs.gov"

    async def collect(
        self,
        url: str,
        client: SafeHttpClient,
        *,
        company_name: str | None = None,
        rpm: int = 12,
        limit: int = 50,
    ) -> list[ExtractedJobData]:
        from .feeds import extract_public_api_jobs

        credentials = usajobs_credentials()
        if not credentials:
            raise PermissionError("Configure USAJOBS_API_KEY and USAJOBS_USER_AGENT in the local backend")
        if url != USAJOBS_URL:
            raise PermissionError("USAJOBS credentials are restricted to the official Search API")
        api_key, user_agent = credentials
        api_url = f"{url}?ResultsPerPage={max(1, min(limit, 100))}"
        robots = await client.check_robots(api_url, rpm=rpm)
        if not robots.allowed:
            raise PermissionError(f"USAJOBS API disallowed by robots.txt ({robots.notes})")
        resp = await client.fetch(
            api_url,
            rpm=rpm,
            extra_headers={
                "Host": "data.usajobs.gov",
                "User-Agent": user_agent,
                "Authorization-Key": api_key,
            },
        )
        return extract_public_api_jobs(resp.text, url, default_company=company_name, limit=limit)

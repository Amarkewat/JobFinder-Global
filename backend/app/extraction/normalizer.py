"""Normalize raw job payloads into factual JobFinder fields without inventing missing data."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
import hashlib
import json
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from bs4 import BeautifulSoup

from ..discovery.india_geo import infer_indian_location, normalize_indian_state
from ..safety import website

_TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "gh_src",
    "lever-source",
    "lever-origin",
    "ref",
    "source",
    "trk",
    "fbclid",
    "gclid",
    "mc_cid",
    "mc_eid",
}

_KNOWN_SKILLS = (
    "Python",
    "Java",
    "JavaScript",
    "TypeScript",
    "React",
    "Next.js",
    "Node.js",
    "FastAPI",
    "Django",
    "Flask",
    "SQL",
    "PostgreSQL",
    "MySQL",
    "SQLite",
    "MongoDB",
    "Redis",
    "AWS",
    "GCP",
    "Azure",
    "Docker",
    "Kubernetes",
    "Terraform",
    "Linux",
    "Git",
    "C++",
    "C#",
    "Go",
    "Rust",
    "Kotlin",
    "Swift",
    "HTML",
    "CSS",
    "Tailwind",
    "Excel",
    "Power BI",
    "Tableau",
    "Machine Learning",
    "Data Analysis",
    "REST API",
    "GraphQL",
)

_COUNTRY_HINTS = {
    "india": "IN",
    "bengaluru": "IN",
    "bangalore": "IN",
    "mumbai": "IN",
    "hyderabad": "IN",
    "pune": "IN",
    "chennai": "IN",
    "delhi": "IN",
    "noida": "IN",
    "gurugram": "IN",
    "gurgaon": "IN",
    "kolkata": "IN",
    "ahmedabad": "IN",
    "united states": "US",
    "usa": "US",
    "u.s.": "US",
    "new york": "US",
    "san francisco": "US",
    "united kingdom": "GB",
    "uk": "GB",
    "london": "GB",
    "canada": "CA",
    "toronto": "CA",
    "vancouver": "CA",
    "germany": "DE",
    "berlin": "DE",
    "munich": "DE",
    "singapore": "SG",
    "dubai": "AE",
    "uae": "AE",
    "united arab emirates": "AE",
    "australia": "AU",
    "sydney": "AU",
    "brazil": "BR",
    "brasil": "BR",
    "france": "FR",
    "paris": "FR",
    "netherlands": "NL",
    "amsterdam": "NL",
    "spain": "ES",
    "madrid": "ES",
    "barcelona": "ES",
    "italy": "IT",
    "poland": "PL",
    "portugal": "PT",
    "ireland": "IE",
    "dublin": "IE",
    "sweden": "SE",
    "switzerland": "CH",
    "japan": "JP",
    "tokyo": "JP",
    "mexico": "MX",
    "philippines": "PH",
    "indonesia": "ID",
    "malaysia": "MY",
    "new zealand": "NZ",
    "europe": "EU",
}


@dataclass
class ExtractedJobData:
    company_name: str
    title: str
    apply_url: str
    source_url: str
    location: str = "Remote"
    country: str = "IN"
    location_state: str | None = None
    location_city: str | None = None
    work_mode: str = "onsite"
    employment_type: str = "Full-time"
    is_fresher: bool = False
    requisition_id: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None
    salary_text: str | None = None
    qualification: str | None = None
    experience_text: str | None = None
    experience_min_years: int | None = None
    experience_max_years: int | None = None
    skills: list[str] = field(default_factory=list)
    graduation_batch: str | None = None
    vacancy_count: int | None = None
    description: str = ""
    posted_at: datetime | None = None
    deadline: date | None = None
    page_type: str = "html"
    ats_provider: str | None = None
    raw_data: dict = field(default_factory=dict)

    @property
    def canonical_apply_url(self) -> str:
        return canonicalize_url(self.apply_url)

    @property
    def dedup_fingerprint(self) -> str:
        return compute_dedup_fingerprint(self.company_name, self.title, self.location)

    @property
    def content_hash(self) -> str:
        return compute_content_hash(self.title, self.description)


def clean_html_text(raw: str | None, max_len: int = 12000) -> str:
    if not raw:
        return ""
    if "<" in raw and ">" in raw:
        soup = BeautifulSoup(raw, "lxml")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        text = soup.get_text("\n", strip=True)
    else:
        text = raw
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    joined = "\n".join(line for line in lines if line)
    return joined[:max_len]


def canonicalize_url(raw_url: str) -> str:
    clean = website(raw_url)
    parts = urlsplit(clean)
    kept_q = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=False)
        if k.lower() not in _TRACKING_PARAMS
    ]
    kept_q.sort()
    path = parts.path or "/"
    if len(path) > 1:
        path = path.rstrip("/")
    return urlunsplit(("https", (parts.hostname or "").lower(), path, urlencode(kept_q), ""))


def normalize_token_text(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", text.lower())).strip()


def compute_dedup_fingerprint(company_name: str, title: str, location: str) -> str:
    base = "|".join(
        [
            normalize_token_text(company_name),
            normalize_token_text(title),
            normalize_token_text(location),
        ]
    )
    return hashlib.sha256(base.encode("utf-8")).hexdigest()


def compute_content_hash(title: str, description: str) -> str:
    norm = normalize_token_text(title + " " + description[:3000])
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


def infer_country(location_text: str | None, fallback: str = "IN") -> str:
    if not location_text:
        return fallback
    low = location_text.lower()
    for token, code in _COUNTRY_HINTS.items():
        if re.search(rf"\b{re.escape(token)}\b", low):
            if code == "EU":
                continue
            return code
    if re.fullmatch(r"[A-Za-z]{2}", location_text.strip()):
        return location_text.strip().upper()
    return fallback


def normalize_work_mode(raw: str | None, text: str = "") -> str:
    combined = f"{raw or ''} {text[:500]}".lower()
    if "hybrid" in combined:
        return "hybrid"
    if "remote" in combined or "work from home" in combined or "wfh" in combined:
        return "remote"
    return "onsite"


def normalize_employment_type(raw: str | None) -> str:
    low = (raw or "").lower()
    if "intern" in low or "apprentice" in low or "trainee" in low:
        return "Internship"
    if "part" in low:
        return "Part-time"
    if "contract" in low or "freelance" in low:
        return "Contract"
    if "temp" in low:
        return "Temporary"
    return "Full-time"


def extract_experience(text: str) -> tuple[str | None, int | None, int | None, bool]:
    low = text.lower()
    is_fresher = any(k in low for k in ("fresher", "0-1 year", "0 - 1 year", "entry level", "entry-level", "graduate trainee", "new grad"))
    m = re.search(r"(\d{1,2})\s*(?:-|to|–)\s*(\d{1,2})\s*\+?\s*years?", low)
    if m:
        lo, hi = int(m.group(1)), int(m.group(2))
        if lo <= hi <= 40:
            return f"{lo}-{hi} years", lo, hi, is_fresher or lo == 0
    m2 = re.search(r"(\d{1,2})\s*\+\s*years?", low)
    if m2:
        lo = int(m2.group(1))
        if lo <= 40:
            return f"{lo}+ years", lo, None, is_fresher or lo == 0
    m3 = re.search(r"minimum\s+(\d{1,2})\s+years?", low)
    if m3:
        lo = int(m3.group(1))
        if lo <= 40:
            return f"{lo}+ years", lo, None, is_fresher or lo == 0
    if is_fresher:
        return "Fresher / 0-1 years", 0, 1, True
    return None, None, None, False


def extract_skills(text: str, extra_skills: list[str] | None = None) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    for s in extra_skills or []:
        clean = s.strip()
        if clean and clean.lower() not in seen:
            seen.add(clean.lower())
            found.append(clean)
    for skill in _KNOWN_SKILLS:
        pattern = rf"(?<![a-z0-9]){re.escape(skill.lower())}(?![a-z0-9])"
        if re.search(pattern, text.lower()) and skill.lower() not in seen:
            seen.add(skill.lower())
            found.append(skill)
    return found[:25]


def extract_qualification(text: str) -> str | None:
    patterns = (
        r"(B\.?E\.?|B\.?Tech|M\.?Tech|BCA|MCA|B\.?Sc|M\.?Sc|MBA|Bachelor'?s(?:\s+degree)?|Master'?s(?:\s+degree)?|Diploma|Graduate|12th\s+Pass|ITI)",
    )
    matches: list[str] = []
    for pat in patterns:
        for m in re.finditer(pat, text, flags=re.IGNORECASE):
            val = re.sub(r"\s+", " ", m.group(0)).strip()
            if val.lower() not in {x.lower() for x in matches}:
                matches.append(val)
    return ", ".join(matches[:5]) if matches else None


def extract_graduation_batch(text: str) -> str | None:
    m = re.search(r"(?:batch|passing out|passout|graduat(?:ing|ion))[^.\n]{0,30}((?:202\d(?:\s*[/,\-]\s*202\d)*))", text, re.IGNORECASE)
    if m:
        return re.sub(r"\s+", " ", m.group(1)).strip()[:80]
    return None


def extract_vacancy_count(text: str) -> int | None:
    m = re.search(r"(\d{1,5})\s+(?:vacancies|openings|posts|positions)\b", text, re.IGNORECASE)
    if m:
        count = int(m.group(1))
        if 1 <= count <= 100000:
            return count
    return None


def parse_date_safe(val: object) -> date | None:
    if isinstance(val, date) and not isinstance(val, datetime):
        return val
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, (int, float)):
        ts = float(val)
        if ts > 1e12:
            ts /= 1000.0
        if 946684800 < ts < 4102444800:
            return datetime.fromtimestamp(ts, tz=timezone.utc).date()
        return None
    if not isinstance(val, str) or not val.strip():
        return None
    text = val.strip()[:32]
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text[:10], fmt).date()
        except ValueError:
            pass
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def parse_datetime_safe(val: object) -> datetime | None:
    if isinstance(val, datetime):
        return val.astimezone(timezone.utc).replace(tzinfo=None) if val.tzinfo else val
    if isinstance(val, (int, float)):
        ts = float(val)
        if ts > 1e12:
            ts /= 1000.0
        if 946684800 < ts < 4102444800:
            return datetime.fromtimestamp(ts, tz=timezone.utc).replace(tzinfo=None)
        return None
    if not isinstance(val, str) or not val.strip():
        return None
    text = val.strip()
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc).replace(tzinfo=None) if dt.tzinfo else dt
    except ValueError:
        d = parse_date_safe(text)
        return datetime(d.year, d.month, d.day) if d else None


def normalize_extracted_job(
    *,
    company_name: str,
    title: str,
    apply_url: str,
    source_url: str,
    location: str | None = None,
    country: str | None = None,
    location_state: str | None = None,
    location_city: str | None = None,
    work_mode: str | None = None,
    employment_type: str | None = None,
    is_fresher: bool | None = None,
    requisition_id: str | None = None,
    salary_min: float | None = None,
    salary_max: float | None = None,
    salary_currency: str | None = None,
    salary_text: str | None = None,
    qualification: str | None = None,
    experience_text: str | None = None,
    experience_min_years: int | None = None,
    experience_max_years: int | None = None,
    skills: list[str] | None = None,
    graduation_batch: str | None = None,
    vacancy_count: int | None = None,
    description: str = "",
    posted_at: object = None,
    deadline: object = None,
    page_type: str = "html",
    ats_provider: str | None = None,
    raw_data: dict | None = None,
) -> ExtractedJobData:
    clean_apply = website(apply_url)
    clean_src = website(source_url)
    clean_title = re.sub(r"\s+", " ", title).strip()[:180]
    clean_company = re.sub(r"\s+", " ", company_name).strip()[:160]
    clean_desc = clean_html_text(description)
    if len(clean_desc) < 10:
        clean_desc = f"{clean_title} at {clean_company}" + (f" ({location})" if location else "")

    loc = re.sub(r"\s+", " ", (location or "Not specified")).strip()[:160]
    norm_country = (country or infer_country(loc)).upper()[:2]
    if not re.fullmatch(r"[A-Z]{2}", norm_country):
        norm_country = "IN"

    city = location_city
    state = location_state
    if norm_country == "IN":
        inf_city, inf_state = infer_indian_location(loc)
        city = city or inf_city
        state = normalize_indian_state(state) or inf_state

    full_text = f"{clean_title}\n{loc}\n{clean_desc}"
    norm_mode = normalize_work_mode(work_mode, full_text)
    norm_emp = normalize_employment_type(employment_type or clean_title)

    exp_txt, exp_min, exp_max, inferred_fresher = extract_experience(full_text)
    if experience_text:
        exp_txt = experience_text.strip()[:160]
    if experience_min_years is not None:
        exp_min = experience_min_years
    if experience_max_years is not None:
        exp_max = experience_max_years

    fresher_flag = bool(is_fresher) if is_fresher is not None else (inferred_fresher or norm_emp == "Internship")
    norm_skills = extract_skills(full_text, skills)
    norm_qual = qualification.strip()[:255] if qualification else extract_qualification(full_text)
    norm_batch = graduation_batch.strip()[:80] if graduation_batch else extract_graduation_batch(full_text)
    norm_vacancies = vacancy_count if vacancy_count is not None else extract_vacancy_count(full_text)

    return ExtractedJobData(
        company_name=clean_company,
        title=clean_title,
        apply_url=clean_apply,
        source_url=clean_src,
        location=loc,
        country=norm_country,
        location_state=state,
        location_city=city,
        work_mode=norm_mode,
        employment_type=norm_emp,
        is_fresher=fresher_flag,
        requisition_id=requisition_id.strip()[:120] if requisition_id else None,
        salary_min=salary_min,
        salary_max=salary_max,
        salary_currency=salary_currency.upper()[:10] if salary_currency else None,
        salary_text=salary_text.strip()[:160] if salary_text else None,
        qualification=norm_qual,
        experience_text=exp_txt,
        experience_min_years=exp_min,
        experience_max_years=exp_max,
        skills=norm_skills,
        graduation_batch=norm_batch,
        vacancy_count=norm_vacancies,
        description=clean_desc,
        posted_at=parse_datetime_safe(posted_at),
        deadline=parse_date_safe(deadline),
        page_type=page_type,
        ats_provider=ats_provider,
        raw_data=raw_data or {},
    )

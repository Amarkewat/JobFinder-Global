"""Normalize raw job payloads into factual JobFinder fields without inventing missing data."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
import hashlib
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from bs4 import BeautifulSoup

from ..discovery.india_geo import CITY_TO_STATE, STATE_ALIASES, infer_indian_location, normalize_indian_state
from ..safety import website

UNKNOWN_COUNTRY = "ZZ"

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

# Full country names and distinct national identifiers mapped to ISO 3166-1 alpha-2 codes
_COUNTRY_NAME_PATTERNS: tuple[tuple[str, str], ...] = (
    ("united states of america", "US"),
    ("united states", "US"),
    ("u.s.a.", "US"),
    ("u.s.", "US"),
    ("usa", "US"),
    ("united kingdom", "GB"),
    ("great britain", "GB"),
    ("england", "GB"),
    ("scotland", "GB"),
    ("wales", "GB"),
    ("india", "IN"),
    ("brazil", "BR"),
    ("brasil", "BR"),
    ("france", "FR"),
    ("germany", "DE"),
    ("deutschland", "DE"),
    ("canada", "CA"),
    ("australia", "AU"),
    ("singapore", "SG"),
    ("united arab emirates", "AE"),
    ("uae", "AE"),
    ("netherlands", "NL"),
    ("spain", "ES"),
    ("italy", "IT"),
    ("poland", "PL"),
    ("portugal", "PT"),
    ("ireland", "IE"),
    ("sweden", "SE"),
    ("switzerland", "CH"),
    ("japan", "JP"),
    ("mexico", "MX"),
    ("philippines", "PH"),
    ("indonesia", "ID"),
    ("malaysia", "MY"),
    ("new zealand", "NZ"),
    ("pakistan", "PK"),
    ("bangladesh", "BD"),
    ("nepal", "NP"),
    ("sri lanka", "LK"),
    ("israel", "IL"),
    ("south africa", "ZA"), ("nigeria", "NG"), ("kenya", "KE"), ("sverige", "SE"),
    ("argentina", "AR"),
    ("colombia", "CO"),
    ("chile", "CL"),
    ("austria", "AT"),
    ("belgium", "BE"),
    ("norway", "NO"),
    ("denmark", "DK"),
    ("finland", "FI"),
    ("czech republic", "CZ"),
    ("czechia", "CZ"),
    ("romania", "RO"),
    ("ukraine", "UA"),
    ("south korea", "KR"),
    ("taiwan", "TW"),
    ("hong kong", "HK"),
    ("saudi arabia", "SA"),
    ("qatar", "QA"),
    ("schweiz", "CH"), ("suisse", "CH"), ("deutschland", "DE"), ("guatemala", "GT"),
    ("u.k.", "GB"), ("kuwait", "KW"),
    ("bahrain", "BH"),
    ("oman", "OM"),
    ("albania", "AL"),
    ("algeria", "DZ"),
    ("angola", "AO"),
    ("antigua and barbuda", "AG"),
    ("botswana", "BW"),
    ("bolivia", "BO"),
    ("bosnia and herzegovina", "BA"),
)

_EXPLICIT_ISO_CODES = {code for _, code in _COUNTRY_NAME_PATTERNS} | {"EU", "UK", "GB"}

# Unambiguous city -> (Canonical City, ISO Country). Ambiguous cities (e.g. Hyderabad, Cambridge, London, Salem)
# are handled via _AMBIGUOUS_CITY_DEFAULT and explicit country context checks.
_CITY_COUNTRY_MAP: dict[str, tuple[str, str]] = {
    **{k: (city, "IN") for k, (city, _) in CITY_TO_STATE.items() if k not in {"hyderabad"}},
    "new york": ("New York", "US"),
    "nyc": ("New York", "US"),
    "san francisco": ("San Francisco", "US"),
    "seattle": ("Seattle", "US"),
    "austin": ("Austin", "US"),
    "boston": ("Boston", "US"),
    "chicago": ("Chicago", "US"),
    "los angeles": ("Los Angeles", "US"),
    "maryland": ("Maryland", "US"),
    "california": ("California", "US"),
    "texas": ("Texas", "US"),
    **{city.lower(): (city, code) for code, cities in {
        "CH": ("Zürich", "Geneva", "Solothurn", "Rotkreuz", "Lucerne", "Nyon", "Basel", "Bern"),
        "DE": ("Magdeburg", "München", "Köln", "Karlsruhe", "Halle (Saale)", "Düsseldorf",
               "Dusseldorf", "Donaueschingen", "Saxony-Anhalt"),
        "FR": ("Villejuif", "Les Ulis"), "GB": ("Stockport", "Staines"), "US": ("Palo Alto",),
    }.items() for city in cities},
    "berlin": ("Berlin", "DE"),
    "munich": ("Munich", "DE"),
    "hamburg": ("Hamburg", "DE"),
    "frankfurt": ("Frankfurt", "DE"),
    "paris": ("Paris", "FR"),
    "lyon": ("Lyon", "FR"),
    "toronto": ("Toronto", "CA"),
    "vancouver": ("Vancouver", "CA"),
    "montreal": ("Montreal", "CA"),
    "ottawa": ("Ottawa", "CA"),
    "sydney": ("Sydney", "AU"),
    "melbourne": ("Melbourne", "AU"),
    "brisbane": ("Brisbane", "AU"),
    "sao paulo": ("Sao Paulo", "BR"),
    "são paulo": ("Sao Paulo", "BR"),
    "rio de janeiro": ("Rio de Janeiro", "BR"),
    "dubai": ("Dubai", "AE"),
    "abu dhabi": ("Abu Dhabi", "AE"),
    "singapore": ("Singapore", "SG"),
    "amsterdam": ("Amsterdam", "NL"),
    "madrid": ("Madrid", "ES"),
    "barcelona": ("Barcelona", "ES"),
    "milan": ("Milan", "IT"),
    "rome": ("Rome", "IT"),
    "dublin": ("Dublin", "IE"),
    "zurich": ("Zurich", "CH"),
    "stockholm": ("Stockholm", "SE"),
    "tokyo": ("Tokyo", "JP"),
    "manchester": ("Manchester", "GB"),
    "edinburgh": ("Edinburgh", "GB"),
    "warsaw": ("Warsaw", "PL"),
    "lisbon": ("Lisbon", "PT"),
    "manila": ("Manila", "PH"),
    "jakarta": ("Jakarta", "ID"),
    "kuala lumpur": ("Kuala Lumpur", "MY"),
    "karachi": ("Karachi", "PK"),
    "lahore": ("Lahore", "PK"),
    "islamabad": ("Islamabad", "PK"),
}

_AMBIGUOUS_CITY_DEFAULTS: dict[str, tuple[str, str]] = {
    # Indian metro default only if no conflicting non-IN country is specified
    "hyderabad": ("Hyderabad", "IN"),
    "london": ("London", "GB"),
}

_WORLDWIDE_HINTS = ("worldwide", "anywhere", "global", "remote anywhere", "work from anywhere", "any location")
_REGIONAL_HINTS = ("emea", "apac", "latam", "europe", "north america", "americas", "asia pacific")
_UNKNOWN_LOCATIONS = {"", "not specified", "unknown", "n/a", "na", "unspecified", "tbd"}

# Context-bounded country restriction cues inside titles/summaries (only when location is unspecified/bare Remote)
_TITLE_COUNTRY_CUES: tuple[tuple[str, str], ...] = (
    (r"\bU\.?S\.?\s*ONLY\b", "US"),
    (r"\bUS[\s\-]+REMOTE\b", "US"),
    (r"\bREMOTE[\s\-]+(?:US|U\.S\.?|USA|UNITED STATES)\b", "US"),
    (r"\(\s*(?:US|U\.S\.?|USA)\s*(?:ONLY|REMOTE)?\s*\)", "US"),
    (r"\bLOCAL\s+MARYLAND\b", "US"),
    (r"\bREMOTE[\s\-]+CANADA\b", "CA"),
    (r"\(\s*CANADA\s*(?:ONLY|REMOTE)?\s*\)", "CA"),
    (r"\bCANADA\s+ONLY\b", "CA"),
    (r"\bREMOTE[\s\-]+(?:UK|UNITED KINGDOM)\b", "GB"),
    (r"\bUK\s+ONLY\b", "GB"),
    (r"\bREMOTE[\s\-]+INDIA\b", "IN"),
    (r"\bINDIA\s+ONLY\b", "IN"),
)


@dataclass
class ExtractedJobData:
    company_name: str
    title: str
    apply_url: str
    source_url: str
    location: str = "Not specified"
    country: str = UNKNOWN_COUNTRY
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
    required_qualification: str | None = None
    preferred_qualification: str | None = None
    remote_scope: str | None = None
    eligibility_countries: str | None = None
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
    job_category: str = "general"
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


def _normalize_iso_code(raw: str | None) -> str | None:
    if not raw:
        return None
    code = raw.strip().upper()
    if code == "UK":
        return "GB"
    if re.fullmatch(r"[A-Z]{2}", code) and code != "EU":
        return code
    return None


def classify_location(
    *,
    location_text: str | None = None,
    explicit_country: str | None = None,
    work_mode: str | None = None,
    title: str = "",
    description: str = "",
) -> dict[str, str | None]:
    """Classify vacancy country, city/state, work_mode, remote_scope and applicant eligibility countries.

    Never defaults ambiguous remote or unspecified locations to India ("IN").
    Returns country="ZZ" when no reliable country evidence is present.
    """
    raw_loc = re.sub(r"\s+", " ", (location_text or "").strip())[:4000]
    mode = normalize_work_mode(work_mode, f"{title}\n{raw_loc}\n{description[:600]}")

    low_loc = raw_loc.lower()
    is_unknown_loc = low_loc in _UNKNOWN_LOCATIONS
    has_worldwide = any(re.search(rf"\b{re.escape(w)}\b", low_loc) for w in _WORLDWIDE_HINTS) or (
        mode == "remote" and any(re.search(rf"\b{re.escape(w)}\b", title.lower()) for w in ("worldwide", "anywhere", "global"))
    )
    has_regional = any(re.search(rf"\b{re.escape(r)}\b", low_loc) for r in _REGIONAL_HINTS)

    # 1. Extract ordered explicit countries mentioned in location_text
    matches: list[tuple[int, str]] = []
    seen_codes: set[str] = set()

    def add_code(pos: int, code: str | None) -> None:
        norm = _normalize_iso_code(code)
        if norm and norm != UNKNOWN_COUNTRY and norm not in seen_codes:
            seen_codes.add(norm)
            matches.append((pos, norm))

    if explicit_country:
        ec = _normalize_iso_code(explicit_country)
        if ec and ec != UNKNOWN_COUNTRY:
            add_code(-1, ec)
        else:
            for name, code in _COUNTRY_NAME_PATTERNS:
                if name == explicit_country.strip().lower():
                    add_code(-1, code)
                    break

    if not is_unknown_loc:
        for name, code in _COUNTRY_NAME_PATTERNS:
            m = re.search(rf"(?<![a-z0-9]){re.escape(name)}(?![a-z0-9])", low_loc)
            if m:
                add_code(m.start(), code)

        # Look for explicit uppercase ISO country tokens separated by punctuation (e.g. "Austin, TX, US" or "London, UK")
        for m in re.finditer(r"(?:^|[,/|(\s])([A-Z]{2})(?=$|[,/|)\s])", raw_loc):
            tok = m.group(1)
            if tok in _EXPLICIT_ISO_CODES:
                add_code(m.start(1), tok)

    # 2. Check unambiguous Indian states & Indian cities
    in_city, in_state = (None, None) if is_unknown_loc else infer_indian_location(raw_loc)
    matched_city: str | None = None
    matched_state: str | None = None
    if in_city or in_state:
        # Guard against "Hyderabad, Pakistan" or explicit non-Indian country override
        non_in_explicit = any(c != "IN" for _, c in matches)
        if not non_in_explicit:
            add_code(raw_loc.lower().find((in_city or in_state or "").lower()), "IN")
            matched_city, matched_state = in_city, in_state

    # 3. Check non-Indian unambiguous cities/regions (and ambiguous cities)
    if not is_unknown_loc:
        for key, (canon_city, code) in _CITY_COUNTRY_MAP.items():
            if code == "IN" and matched_city:
                continue
            m = re.search(rf"\b{re.escape(key)}\b", low_loc)
            if m:
                add_code(m.start(), code)
                if not matched_city and code != "IN":
                    matched_city = canon_city
        if not matches:
            for key, (canon_city, code) in _AMBIGUOUS_CITY_DEFAULTS.items():
                m = re.search(rf"\b{re.escape(key)}\b", low_loc)
                if m:
                    add_code(m.start(), code)
                    matched_city = matched_city or canon_city
                    if code == "IN":
                        matched_state = matched_state or CITY_TO_STATE.get(key, (canon_city, None))[1]

    # 4. If still no country evidence and location is bare Remote / Not specified, inspect safe title restriction markers
    if not matches and (is_unknown_loc or low_loc == "remote"):
        for pat, code in _TITLE_COUNTRY_CUES:
            if re.search(pat, title, re.IGNORECASE):
                add_code(0, code)
                break
        if not matches and raw_loc.lower() == "remote":
            # Also check description/title country restriction phrases if unambiguous
            combined_cue = f"{title}\n{description[:400]}"
            for pat, code in _TITLE_COUNTRY_CUES:
                if re.search(pat, combined_cue, re.IGNORECASE):
                    add_code(0, code)
                    break

    matches.sort(key=lambda item: item[0])
    ordered_codes = [c for _, c in matches]

    # Resolve primary country without inventing "IN"
    if not ordered_codes:
        country = UNKNOWN_COUNTRY
    elif "IN" in ordered_codes and (explicit_country or "").upper() != "US":
        # Prefer explicit Indian eligibility if India is supported, unless explicit country says otherwise
        country = "IN" if explicit_country in (None, "IN") and len(ordered_codes) == 1 else ordered_codes[0]
    else:
        country = ordered_codes[0]

    # Wait: preserve multi-country order starting from first unless explicit_country was provided
    if len(ordered_codes) > 1 and not explicit_country:
        country = ordered_codes[0]

    eligibility_countries = ", ".join(ordered_codes) if ordered_codes else None

    if has_worldwide and not ordered_codes:
        remote_scope = "worldwide"
        mode = "remote"
    elif mode == "remote":
        if len(ordered_codes) > 1:
            remote_scope = "multi_country"
        elif len(ordered_codes) == 1:
            remote_scope = "country_restricted"
        elif has_regional:
            remote_scope = "regional"
        elif has_worldwide:
            remote_scope = "worldwide"
        else:
            remote_scope = "unknown"
    else:
        if len(ordered_codes) > 1:
            remote_scope = "multi_country"
        elif mode in ("hybrid", "onsite") and (ordered_codes or matched_city or matched_state):
            remote_scope = "onsite_only"
        else:
            remote_scope = "unknown"

    if country == "IN":
        matched_state = normalize_indian_state(matched_state)
    else:
        matched_state = None if not is_unknown_loc and country == UNKNOWN_COUNTRY else matched_state

    return {
        "location": raw_loc[:160] or "Not specified",
        "country": country,
        "location_city": matched_city,
        "location_state": matched_state,
        "work_mode": mode,
        "remote_scope": remote_scope,
        "eligibility_countries": eligibility_countries,
    }


def infer_country(location_text: str | None, fallback: str = UNKNOWN_COUNTRY) -> str:
    code = classify_location(location_text=location_text)["country"]
    return fallback if code == UNKNOWN_COUNTRY else str(code)


def normalize_work_mode(raw: str | None, text: str = "") -> str:
    combined = f"{raw or ''} {text[:500]}".lower()
    if "hybrid" in combined:
        return "hybrid"
    if re.search(r"\b(?:remote|work from home|wfh|telecommute|worldwide)\b", combined):
        return "remote"
    return "onsite"


def normalize_employment_type(raw: str | None) -> str:
    low = (raw or "").lower()
    if re.search(r"\bapprentice(?:ships?|s)?\b", low):
        return "Apprenticeship"
    if re.search(r"\b(?:intern(?:ships?|s)?|trainees?)\b", low):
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


_PREFERRED_CUES = re.compile(
    r"\b(?:preferred|nice\s+to\s+have|nice-to-have|bonus|plus|desirable|advantage(?:ous)?|good\s+to\s+have|optional)\b",
    re.IGNORECASE,
)
_REQUIRED_CUES = re.compile(
    r"\b(?:required|requires?|requirements?|must\s+have|essential|mandatory|minimum\s+qualification|eligibility|qualifications?|education)\b",
    re.IGNORECASE,
)
_ENGLISH_BE_ME_CONTEXT_BLOCK = re.compile(
    r"(?i)\b(?:to|must|will|shall|should|would|could|can|may|might|not|never|always|only|please|contact|join|ask|tell|help|for|with|give|send)\s+(?:BE|ME)\b"
)

# Ordered bounded qualification matchers: (CanonicalLabel, CompiledRegex, CaseSensitiveVerbGuard)
_QUAL_SPECS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("B.Tech", re.compile(r"(?<![A-Za-z])B\.?\s*Tech\.?(?![A-Za-z])", re.IGNORECASE)),
    ("M.Tech", re.compile(r"(?<![A-Za-z])M\.?\s*Tech\.?(?![A-Za-z])", re.IGNORECASE)),
    ("B.E.", re.compile(r"(?<![A-Za-z])B\.E\.?(?![A-Za-z])")),
    ("M.E.", re.compile(r"(?<![A-Za-z])M\.E\.?(?![A-Za-z])")),
    (
        "B.E.",
        re.compile(
            r"(?:\b(?:BE)\s*/\s*(?:B\.?\s*Tech|MCA|Diploma)|\b(?:B\.?\s*Tech|MCA)\s*/\s*(?:BE)\b|"
            r"\b(?:Qualification|Education|Degree)\s*[:\-]\s*(?:[^.\n]{0,30}\b)?BE\b|"
            r"\bBE\b\s+(?:degree|graduate|holder|in\s+(?:CS|IT|ECE|EE|Mechanical|Civil|Computer|Engineering)))"
        ),
    ),
    (
        "M.E.",
        re.compile(
            r"(?:\b(?:ME)\s*/\s*(?:M\.?\s*Tech)|\b(?:M\.?\s*Tech)\s*/\s*(?:ME)\b|"
            r"\b(?:Qualification|Education|Degree)\s*[:\-]\s*(?:[^.\n]{0,30}\b)?ME\b|"
            r"\bME\b\s+(?:degree|graduate|holder|in\s+(?:CS|IT|ECE|EE|Mechanical|Civil|Engineering)))"
        ),
    ),
    ("BCA", re.compile(r"(?<![A-Za-z])B\.?C\.?A\.?(?![A-Za-z])", re.IGNORECASE)),
    ("MCA", re.compile(r"(?<![A-Za-z])M\.?C\.?A\.?(?![A-Za-z])", re.IGNORECASE)),
    ("B.Sc.", re.compile(r"(?<![A-Za-z])B\.?\s*Sc\.?(?![A-Za-z])", re.IGNORECASE)),
    ("M.Sc.", re.compile(r"(?<![A-Za-z])M\.?\s*Sc\.?(?![A-Za-z])", re.IGNORECASE)),
    ("MBA", re.compile(r"(?<![A-Za-z])M\.?B\.?A\.?(?![A-Za-z])", re.IGNORECASE)),
    ("B.Com.", re.compile(r"(?<![A-Za-z])B\.?\s*Com\.?(?![A-Za-z])", re.IGNORECASE)),
    ("M.Com.", re.compile(r"(?<![A-Za-z])M\.?\s*Com\.?(?![A-Za-z])", re.IGNORECASE)),
    ("ITI", re.compile(r"(?:(?<![A-Za-z])I\.T\.I\.?(?![A-Za-z])|(?<![A-Za-z])ITI(?![A-Za-z]))")),
    ("Diploma", re.compile(r"\b(?:High\s+School\s+)?Diploma\b", re.IGNORECASE)),
    ("PhD", re.compile(r"(?<![A-Za-z])Ph\.?\s*D\.?(?![A-Za-z])", re.IGNORECASE)),
    ("10th Pass", re.compile(r"\b(?:10th\s+(?:pass|standard|std|grade)|matriculation)\b", re.IGNORECASE)),
    ("12th Pass", re.compile(r"\b(?:12th\s+(?:pass|standard|std|grade)|10\s*\+\s*2|higher\s+secondary|\bHSC\b)\b", re.IGNORECASE)),
    ("Postgraduate", re.compile(r"\bPost[\s-]?Graduate(?:\s+degree)?\b|\bMaster(?:(?:'s|\u2019s)(?:\s+degree)?|\s+(?:degree|of\s+(?:science|arts|engineering|business)|in\s+\w+))\b", re.IGNORECASE)),
    (
        "Graduate",
        re.compile(
            r"\bBachelor(?:'s|\u2019s)?(?:\s+degree)?\b|"
            r"(?<!\bto\s)(?<!\bwill\s)(?<!\bcan\s)(?<!\bmay\s)(?<!\bmight\s)(?<!\bshould\s)(?<!\bwould\s)(?<!\bcould\s)(?<!\bthey\s)(?<!\bwe\s)"
            r"\b(?:Any\s+Graduate|Engineering\s+Graduate|Graduate\s+degree|Graduate\s+in\b|Graduates?\s+(?:preferred|required|eligible|only))\b",
            re.IGNORECASE,
        ),
    ),
)

_RAW_QUAL_ARTIFACT_RE = re.compile(r"^\s*(?:(?:be|be\.|iti|me|me\.)(?:\s*,\s*|$))+", re.IGNORECASE)


def _match_qual_tokens(segment: str) -> list[str]:
    cleaned = _ENGLISH_BE_ME_CONTEXT_BLOCK.sub(" ", segment)
    found: list[str] = []
    seen: set[str] = set()
    for label, pattern in _QUAL_SPECS:
        if pattern.search(cleaned) and label not in seen:
            seen.add(label)
            found.append(label)
    return found


def extract_qualifications_structured(text: str) -> tuple[str | None, str | None, str | None]:
    """Extract (combined, required_qualification, preferred_qualification) cleanly without false positives."""
    if not text or not text.strip():
        return None, None, None

    required: list[str] = []
    preferred: list[str] = []
    section_preferred = False

    for line in re.split(r"[\n\r]+", text):
        stripped = line.strip()
        if not stripped:
            continue
        # Detect standalone section headers cleanly (avoid multi-sentence prose lines)
        if ". " not in stripped and (stripped.endswith(":") or len(stripped) < 45):
            if _PREFERRED_CUES.search(stripped) and not _REQUIRED_CUES.search(stripped):
                section_preferred = True
            elif _REQUIRED_CUES.search(stripped):
                section_preferred = False

        # Split sentences/clauses so inline "B.Tech required, M.Tech preferred" classifies cleanly
        clauses = [c.strip() for c in re.split(r"(?<=[.;])\s+|,\s*(?=(?:or\s+)?(?:M\.?Tech|M\.?E\.?|MBA|Ph\.?D|Post|Master)[^.\n]*\bpreferred\b)", stripped) if c.strip()]
        for clause in clauses:
            if re.search(r"(?i)\b(?:no .{0,32}degree (?:is )?(?:required|needed)|degree (?:is )?not required)\b", clause):
                continue
            tokens = _match_qual_tokens(clause)
            if not tokens:
                continue
            is_pref = bool(_PREFERRED_CUES.search(clause)) and not bool(
                re.search(r"\b(?:required|mandatory|essential|must)\b", clause, re.IGNORECASE)
            )
            if is_pref or (section_preferred and not _REQUIRED_CUES.search(clause)):
                for t in tokens:
                    if t not in preferred and t not in required:
                        preferred.append(t)
            else:
                for t in tokens:
                    if t not in required:
                        required.append(t)
                        if t in preferred:
                            preferred.remove(t)

    req_str = ", ".join(required[:5]) if required else None
    pref_str = ", ".join(preferred[:5]) if preferred else None
    all_tokens = required + [t for t in preferred if t not in required]
    summary = ", ".join(all_tokens[:5]) if all_tokens else None
    return summary, req_str, pref_str


def extract_qualification(text: str) -> str | None:
    return extract_qualifications_structured(text)[0]


def has_suspicious_qualification(raw: str | None) -> bool:
    """Detect legacy unanchored extraction noise (e.g. 'be, iti', 'Be, iti, Master's')."""
    if not raw or not raw.strip():
        return False
    low = raw.strip()
    if low.lower() in {"n/a", "na", "unknown", "not specified", "none"}:
        return True
    parts = [p.strip() for p in low.split(",") if p.strip()]
    return any(p in {"be", "be.", "Be", "Be.", "iti", "Iti", "me", "me."} for p in parts)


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


# --- Fake Vacancy / Non-Job Detection & Rejection Codes ---

_SYNTHETIC_BOARD_NAMES = re.compile(
    r"\b(?:remote\s+job\s+board|free\s+ai\s+job\s+search\s+tools?|job\s+board|job\s+search\s+(?:tools?|engine)|find\s+remote\s+jobs)\b",
    re.IGNORECASE,
)
_AUTH_PATH_RE = re.compile(r"/(?:login|signin|sign-in|signup|sign-up|register|auth|oauth|account|forgot-password)(?:/|$)", re.IGNORECASE)
_SEARCH_PATH_RE = re.compile(r"/(?:search|find-jobs|job-search|jobs/matches|matches|browse-jobs)(?:/|$)", re.IGNORECASE)
_DIRECTORY_PATH_RE = re.compile(
    r"/(?:remote-work-statistics|categories|skills|countries|locations|departments|tags|topics|sectors|companies)(?:/|$)",
    re.IGNORECASE,
)
_AI_TOOL_TITLE_RE = re.compile(
    r"^(?:free\s+)?(?:ai\s+job\s+matching|ai\s+resume\s+\w+|ai\s+cover\s+letter|ai\s+interview\s+\w+|salary\s+calculator|job\s+search\s+tools?)$",
    re.IGNORECASE,
)
_DIRECTORY_TITLE_RE = re.compile(
    r"^(?:top\s+(?:remote\s+)?job\s+(?:categories|skills|countries|companies)|top\s+countries\s+for\s+remote\s+jobs|"
    r"ai\s+training\s+jobs|browse\s+all\s+jobs|remote\s+jobs\s+by\s+\w+|all\s+open\s+positions|all\s+jobs)$",
    re.IGNORECASE,
)
_ADVICE_MARKETING_RE = re.compile(
    r"/(?:blog|articles?|career-advice|advice|guides?|resources|insights|press|news|events|pricing|about|contact|terms|privacy)(?:/|$)",
    re.IGNORECASE,
)
_NAV_TITLES = {
    "home", "about", "about us", "contact", "contact us", "pricing", "blog", "login", "log in", "sign in",
    "sign up", "register", "careers", "jobs", "openings", "search", "search jobs", "apply", "apply now",
    "view all", "read more", "learn more", "privacy", "terms", "faq", "help", "support",
}


def classify_non_vacancy_candidate(
    *,
    title: str,
    apply_url: str,
    company_name: str = "",
    location: str = "",
    description: str = "",
    page_type: str = "html",
    requisition_id: str | None = None,
    posted_at: object = None,
    has_job_signals: bool = True,
) -> tuple[str, str] | None:
    """Return (rejection_code, rejection_reason) when a record is clearly a non-vacancy page/nav link."""
    t_clean = re.sub(r"\s+", " ", (title or "").strip())
    low_t = t_clean.lower()
    parsed = urlsplit(apply_url or "")
    path = (parsed.path or "/").lower().rstrip("/") or "/"
    query = (parsed.query or "").lower()

    if len(t_clean) < 3 or low_t in _NAV_TITLES:
        return ("NAV_LINK", f"Navigation label '{t_clean}' is not an individual job posting")

    if _AUTH_PATH_RE.search(path):
        return ("LOGIN_OR_AUTH_PAGE", f"Authentication route '{path}' is not a vacancy")

    if _AI_TOOL_TITLE_RE.match(t_clean):
        return ("AI_TOOL_PAGE", f"AI tool or marketing feature '{t_clean}' is not a job vacancy")

    if _DIRECTORY_TITLE_RE.match(t_clean) or path.endswith("/jobs/ai-training"):
        return ("CATEGORY_OR_DIRECTORY_PAGE", f"Category or aggregate directory heading '{t_clean}' is not an individual vacancy")

    if _SEARCH_PATH_RE.search(path) or ("?" in (apply_url or "") and any(k in query for k in ("q=", "query=", "keyword=", "search=")) and page_type == "html"):
        return ("SEARCH_OR_FILTER_PAGE", f"Search/matching endpoint '{path}' is not an individual vacancy")

    if _DIRECTORY_PATH_RE.search(path) and page_type in {"html", "playwright_html"}:
        return ("SKILL_OR_COUNTRY_DIRECTORY", f"Directory/statistics route '{path}' is not a job posting")

    if _ADVICE_MARKETING_RE.search(path) and page_type in {"html", "playwright_html"}:
        return ("CAREER_ADVICE_OR_MARKETING", f"Editorial or marketing path '{path}' is not a job posting")

    if _SYNTHETIC_BOARD_NAMES.search(company_name or ""):
        return ("SYNTHETIC_AGGREGATOR_COMPANY", f"Company name '{company_name}' appears to be an aggregator site title")

    if path in {"/", "/jobs", "/careers", "/career", "/vacancies", "/openings", "/join-us", "/recruitment"}:
        return ("COMPANY_HOMEPAGE_ONLY", f"Generic landing path '{path}' lacks an individual job slug or ID")

    if page_type in {"html", "playwright_html"} and not has_job_signals and not requisition_id and not posted_at and location.strip().lower() in _UNKNOWN_LOCATIONS:
        return ("INSUFFICIENT_JOB_EVIDENCE", "HTML anchor lacks structured JobPosting, ATS ID, location, date, or role card details")

    return None


JOB_CATEGORIES = (
    "engineering_it",
    "data_ai",
    "product_design",
    "sales_marketing",
    "operations_support",
    "finance_hr",
    "healthcare_science",
    "education", "manufacturing", "logistics", "retail", "civil_engineering",
    "general",
)

_CATEGORY_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("education", ("teacher", "professor", "lecturer", "teaching", "educator")),
    ("manufacturing", ("manufacturing", "machinist", "production operator", "factory", "welder")),
    ("logistics", ("delivery driver", "supply chain", "warehouse", "logistics", "freight")),
    ("retail", ("cashier", "retail", "store manager", "store associate")),
    ("civil_engineering", ("civil engineer", "structural engineer", "site engineer", "construction engineer")),
    ("data_ai", ("data scientist", "data analyst", "data engineer", "machine learning", "ai engineer", "llm", "mlops", "analytics", "bi engineer")),
    ("engineering_it", ("software", "developer", "engineer", "backend", "frontend", "full stack", "fullstack", "devops", "sre", "cloud", "qa", "test", "security", "android", "ios", "embedded", "firmware", "sysadmin", "it support")),
    ("product_design", ("product manager", "product owner", "designer", "ui/ux", "ux ", "ui ", "graphic design", "figma")),
    ("sales_marketing", ("sales", "marketing", "seo", "growth", "business development", "account executive", "sdr", "bdr", "content writer", "copywriter")),
    ("finance_hr", ("banking", "banker", "credit officer", "accountant", "finance", "financial", "audit", "payroll", "hr ", "human resources", "recruiter", "talent acquisition", "people ops", "legal")),
    ("healthcare_science", ("nurse", "doctor", "medical", "pharma", "clinical", "biotech", "chemist", "biology", "healthcare")),
    ("operations_support", ("customer support", "customer success", "support specialist", "operations", "supply chain", "logistics", "coordinator", "executive assistant", "admin")),
)


def classify_job_category(
    title: str,
    skills: list[str] | None = None,
    description: str = "",
    api_category: str | None = None,
) -> str:
    """Deterministically group a vacancy by role category from factual title/tags/description."""
    if api_category and api_category.strip().lower() in JOB_CATEGORIES:
        return api_category.strip().lower()
    hay = " ".join([title or "", api_category or "", " ".join(skills or []), (description or "")[:600]]).lower()
    for text in (title.lower(), hay):
        for cat, terms in _CATEGORY_RULES:
            if any(re.search(r"(?<!\w)" + re.escape(term.strip()) + r"(?!\w)", text) for term in terms):
                return cat
    return "general"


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
    required_qualification: str | None = None,
    preferred_qualification: str | None = None,
    remote_scope: str | None = None,
    eligibility_countries: str | None = None,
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
    job_category: str | None = None,
    api_category: str | None = None,
    raw_data: dict | None = None,
) -> ExtractedJobData:
    clean_apply = website(apply_url)
    clean_src = website(source_url)
    clean_title = re.sub(r"\s+", " ", title).strip()[:180]
    clean_company = re.sub(r"\s+", " ", company_name).strip()[:160]
    clean_desc = clean_html_text(description)
    if len(clean_desc) < 10:
        clean_desc = f"{clean_title} at {clean_company}" + (f" ({location})" if location else "")

    loc_info = classify_location(
        location_text=location,
        explicit_country=country,
        work_mode=work_mode,
        title=clean_title,
        description=clean_desc,
    )
    loc = str(loc_info["location"] or "Not specified")[:160]
    norm_country = str(loc_info["country"] or UNKNOWN_COUNTRY)[:2].upper()
    city = location_city or (str(loc_info["location_city"]) if loc_info["location_city"] else None)
    state = location_state or (str(loc_info["location_state"]) if loc_info["location_state"] else None)
    if norm_country == "IN" and state:
        state = normalize_indian_state(state)
    norm_mode = str(loc_info["work_mode"])
    norm_remote_scope = remote_scope or (str(loc_info["remote_scope"]) if loc_info["remote_scope"] else None)
    norm_elig_countries = eligibility_countries or (
        str(loc_info["eligibility_countries"]) if loc_info["eligibility_countries"] else None
    )

    full_text = f"{clean_title}\n{loc}\n{clean_desc}"
    norm_emp = normalize_employment_type(employment_type or clean_title)

    exp_txt, exp_min, exp_max, inferred_fresher = extract_experience(full_text)
    if experience_text:
        exp_txt = experience_text.strip()[:160]
    if experience_min_years is not None:
        exp_min = experience_min_years
    if experience_max_years is not None:
        exp_max = experience_max_years

    fresher_flag = bool(is_fresher) if is_fresher is not None else (inferred_fresher or norm_emp == "Internship")
    fresher_flag = fresher_flag and not (exp_min and exp_min > 0)
    norm_skills = extract_skills(full_text, skills)

    # Qualification extraction with explicit required vs preferred handling
    if required_qualification or preferred_qualification:
        norm_req = required_qualification.strip()[:255] if required_qualification else None
        norm_pref = preferred_qualification.strip()[:255] if preferred_qualification else None
        norm_qual = (qualification.strip()[:255] if qualification else None) or norm_req or norm_pref
    elif qualification and not has_suspicious_qualification(qualification):
        raw_q = qualification.strip()[:255]
        # Parse structured degrees out of supplied qualification text if verbose prose (e.g. JSON-LD summary)
        q_sum, q_req, q_pref = extract_qualifications_structured(raw_q)
        if len(raw_q) > 80 and (q_req or q_pref):
            norm_qual, norm_req, norm_pref = q_sum, q_req, q_pref
        else:
            norm_qual = raw_q
            norm_req = q_req or raw_q
            norm_pref = q_pref
    else:
        norm_qual, norm_req, norm_pref = extract_qualifications_structured(f"{clean_title}\n{clean_desc}")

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
        required_qualification=norm_req,
        preferred_qualification=norm_pref,
        remote_scope=norm_remote_scope,
        eligibility_countries=norm_elig_countries,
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
        job_category=classify_job_category(clean_title, norm_skills, clean_desc, api_category or job_category),
        raw_data=raw_data or {},
    )

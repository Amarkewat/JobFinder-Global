"""Canonical Indian states/UTs, city/district mappings and industry normalization."""
from __future__ import annotations

import re

INDIAN_STATES_AND_UTS: tuple[dict[str, str], ...] = (
    # 28 States
    {"code": "AP", "name": "Andhra Pradesh", "kind": "state"},
    {"code": "AR", "name": "Arunachal Pradesh", "kind": "state"},
    {"code": "AS", "name": "Assam", "kind": "state"},
    {"code": "BR", "name": "Bihar", "kind": "state"},
    {"code": "CG", "name": "Chhattisgarh", "kind": "state"},
    {"code": "GA", "name": "Goa", "kind": "state"},
    {"code": "GJ", "name": "Gujarat", "kind": "state"},
    {"code": "HR", "name": "Haryana", "kind": "state"},
    {"code": "HP", "name": "Himachal Pradesh", "kind": "state"},
    {"code": "JH", "name": "Jharkhand", "kind": "state"},
    {"code": "KA", "name": "Karnataka", "kind": "state"},
    {"code": "KL", "name": "Kerala", "kind": "state"},
    {"code": "MP", "name": "Madhya Pradesh", "kind": "state"},
    {"code": "MH", "name": "Maharashtra", "kind": "state"},
    {"code": "MN", "name": "Manipur", "kind": "state"},
    {"code": "ML", "name": "Meghalaya", "kind": "state"},
    {"code": "MZ", "name": "Mizoram", "kind": "state"},
    {"code": "NL", "name": "Nagaland", "kind": "state"},
    {"code": "OD", "name": "Odisha", "kind": "state"},
    {"code": "PB", "name": "Punjab", "kind": "state"},
    {"code": "RJ", "name": "Rajasthan", "kind": "state"},
    {"code": "SK", "name": "Sikkim", "kind": "state"},
    {"code": "TN", "name": "Tamil Nadu", "kind": "state"},
    {"code": "TG", "name": "Telangana", "kind": "state"},
    {"code": "TR", "name": "Tripura", "kind": "state"},
    {"code": "UP", "name": "Uttar Pradesh", "kind": "state"},
    {"code": "UK", "name": "Uttarakhand", "kind": "state"},
    {"code": "WB", "name": "West Bengal", "kind": "state"},
    # 8 Union Territories
    {"code": "AN", "name": "Andaman and Nicobar Islands", "kind": "union_territory"},
    {"code": "CH", "name": "Chandigarh", "kind": "union_territory"},
    {"code": "DN", "name": "Dadra and Nagar Haveli and Daman and Diu", "kind": "union_territory"},
    {"code": "DL", "name": "Delhi", "kind": "union_territory"},
    {"code": "JK", "name": "Jammu and Kashmir", "kind": "union_territory"},
    {"code": "LA", "name": "Ladakh", "kind": "union_territory"},
    {"code": "LD", "name": "Lakshadweep", "kind": "union_territory"},
    {"code": "PY", "name": "Puducherry", "kind": "union_territory"},
)

STATE_ALIASES: dict[str, str] = {
    **{s["name"].lower(): s["name"] for s in INDIAN_STATES_AND_UTS},
    **{s["code"].lower(): s["name"] for s in INDIAN_STATES_AND_UTS},
    "orissa": "Odisha",
    "pondicherry": "Puducherry",
    "uttaranchal": "Uttarakhand",
    "nct of delhi": "Delhi",
    "new delhi": "Delhi",
    "delhi ncr": "Delhi",
    "jammu & kashmir": "Jammu and Kashmir",
    "andaman & nicobar": "Andaman and Nicobar Islands",
    "andaman & nicobar islands": "Andaman and Nicobar Islands",
    "dadra & nagar haveli": "Dadra and Nagar Haveli and Daman and Diu",
    "daman & diu": "Dadra and Nagar Haveli and Daman and Diu",
    "dadra and nagar haveli": "Dadra and Nagar Haveli and Daman and Diu",
    "daman and diu": "Dadra and Nagar Haveli and Daman and Diu",
    "telengana": "Telangana",
    "chattisgarh": "Chhattisgarh",
    "ts": "Telangana",
}

CITY_TO_STATE: dict[str, tuple[str, str]] = {
    "bengaluru": ("Bengaluru", "Karnataka"),
    "bangalore": ("Bengaluru", "Karnataka"),
    "mysuru": ("Mysuru", "Karnataka"),
    "mysore": ("Mysuru", "Karnataka"),
    "mangaluru": ("Mangaluru", "Karnataka"),
    "hubballi": ("Hubballi", "Karnataka"),
    "mumbai": ("Mumbai", "Maharashtra"),
    "pune": ("Pune", "Maharashtra"),
    "nagpur": ("Nagpur", "Maharashtra"),
    "nashik": ("Nashik", "Maharashtra"),
    "thane": ("Thane", "Maharashtra"),
    "navi mumbai": ("Navi Mumbai", "Maharashtra"),
    "hyderabad": ("Hyderabad", "Telangana"),
    "warangal": ("Warangal", "Telangana"),
    "chennai": ("Chennai", "Tamil Nadu"),
    "coimbatore": ("Coimbatore", "Tamil Nadu"),
    "madurai": ("Madurai", "Tamil Nadu"),
    "new delhi": ("New Delhi", "Delhi"),
    "delhi": ("Delhi", "Delhi"),
    "gurugram": ("Gurugram", "Haryana"),
    "gurgaon": ("Gurugram", "Haryana"),
    "faridabad": ("Faridabad", "Haryana"),
    "noida": ("Noida", "Uttar Pradesh"),
    "greater noida": ("Greater Noida", "Uttar Pradesh"),
    "lucknow": ("Lucknow", "Uttar Pradesh"),
    "kanpur": ("Kanpur", "Uttar Pradesh"),
    "ghaziabad": ("Ghaziabad", "Uttar Pradesh"),
    "kolkata": ("Kolkata", "West Bengal"),
    "ahmedabad": ("Ahmedabad", "Gujarat"),
    "surat": ("Surat", "Gujarat"),
    "vadodara": ("Vadodara", "Gujarat"),
    "gandhinagar": ("Gandhinagar", "Gujarat"),
    "jaipur": ("Jaipur", "Rajasthan"),
    "udaipur": ("Udaipur", "Rajasthan"),
    "kochi": ("Kochi", "Kerala"),
    "thiruvananthapuram": ("Thiruvananthapuram", "Kerala"),
    "kozhikode": ("Kozhikode", "Kerala"),
    "chandigarh": ("Chandigarh", "Chandigarh"),
    "mohali": ("Mohali", "Punjab"),
    "ludhiana": ("Ludhiana", "Punjab"),
    "indore": ("Indore", "Madhya Pradesh"),
    "bhopal": ("Bhopal", "Madhya Pradesh"),
    "bhubaneswar": ("Bhubaneswar", "Odisha"),
    "patna": ("Patna", "Bihar"),
    "ranchi": ("Ranchi", "Jharkhand"),
    "guwahati": ("Guwahati", "Assam"),
    "visakhapatnam": ("Visakhapatnam", "Andhra Pradesh"),
    "vijayawada": ("Vijayawada", "Andhra Pradesh"),
    "raipur": ("Raipur", "Chhattisgarh"),
    "dehradun": ("Dehradun", "Uttarakhand"),
    "panaji": ("Panaji", "Goa"),
    "shimla": ("Shimla", "Himachal Pradesh"),
    "srinagar": ("Srinagar", "Jammu and Kashmir"),
    "jammu": ("Jammu", "Jammu and Kashmir"),
    "puducherry": ("Puducherry", "Puducherry"),
    "agartala": ("Agartala", "Tripura"),
    "imphal": ("Imphal", "Manipur"),
    "shillong": ("Shillong", "Meghalaya"),
    "aizawl": ("Aizawl", "Mizoram"),
    "kohima": ("Kohima", "Nagaland"),
    "gangtok": ("Gangtok", "Sikkim"),
    "itanagar": ("Itanagar", "Arunachal Pradesh"),
    "leh": ("Leh", "Ladakh"),
    "port blair": ("Port Blair", "Andaman and Nicobar Islands"),
    "kavaratti": ("Kavaratti", "Lakshadweep"),
    "silvassa": ("Silvassa", "Dadra and Nagar Haveli and Daman and Diu"),
}

INDUSTRIES: tuple[dict[str, str], ...] = (
    {"key": "it_software", "label": "IT and Software"},
    {"key": "startups", "label": "Startups"},
    {"key": "banking_finance", "label": "Banking and Finance"},
    {"key": "bpo_support", "label": "BPO and Customer Support"},
    {"key": "manufacturing", "label": "Manufacturing"},
    {"key": "healthcare", "label": "Healthcare"},
    {"key": "retail", "label": "Retail"},
    {"key": "engineering", "label": "Engineering"},
    {"key": "government", "label": "Government Organizations"},
    {"key": "mnc", "label": "Multinational Companies"},
    {"key": "other", "label": "Other"},
)

INDUSTRY_KEYS = {item["key"] for item in INDUSTRIES}

_INDUSTRY_PATTERNS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("it_software", ("it", "software", "saas", "tech", "information technology", "cloud", "cyber", "ai", "digital")),
    ("startups", ("startup", "startups", "venture", "seed", "fintech startup", "edtech", "healthtech")),
    ("banking_finance", ("bank", "banking", "finance", "financial", "insurance", "fintech", "nbfc", "capital")),
    ("bpo_support", ("bpo", "kpo", "customer support", "call center", "contact center", "outsourcing", "bpm")),
    ("manufacturing", ("manufacturing", "factory", "industrial", "automotive", "textile", "pharma manufacturing", "fmcg")),
    ("healthcare", ("health", "healthcare", "hospital", "pharma", "medical", "biotech", "diagnostics")),
    ("retail", ("retail", "ecommerce", "e-commerce", "consumer", "store", "merchandising")),
    ("engineering", ("engineering", "infrastructure", "construction", "civil", "mechanical", "electrical", "semiconductor")),
    ("government", ("government", "psu", "public sector", "ministry", "municipal", "railways", "defence", "psu")),
    ("mnc", ("mnc", "multinational", "global capability center", "gcc")),
)


_AMBIGUOUS_INDIAN_STATE_CODES = {"ap", "ar", "as", "br", "ch", "ga", "hp", "hr", "in", "la", "ld", "ml", "mn", "mp", "nl", "or", "py", "rj", "sk", "tr", "uk", "up", "wb"}


def normalize_indian_state(value: str | None) -> str | None:
    if not value:
        return None
    cleaned = re.sub(r"\s+", " ", value.strip())
    if not cleaned:
        return None
    return STATE_ALIASES.get(cleaned.lower(), cleaned[:120])


def infer_indian_location(location_text: str | None) -> tuple[str | None, str | None]:
    """Return (city, state) inferred from a location string only when unambiguous."""
    if not location_text:
        return None, None
    tokens = [part.strip() for part in re.split(r"[,/|;\-]+", location_text) if part.strip()]
    lower_tokens = [tok.lower() for tok in tokens]
    has_india_context = any(tok in {"india", "bharat"} or tok.startswith("in-") for tok in lower_tokens) or any(
        tok in CITY_TO_STATE or (len(tok) > 2 and tok in STATE_ALIASES) for tok in lower_tokens
    )
    city = None
    state = None
    for tok in tokens:
        low = tok.lower()
        stripped_in = low.removeprefix("in-") if low.startswith("in-") else None
        if stripped_in and stripped_in in STATE_ALIASES:
            state = state or STATE_ALIASES[stripped_in]
        elif low in CITY_TO_STATE:
            c_name, s_name = CITY_TO_STATE[low]
            city = city or c_name
            state = state or s_name
        elif low in STATE_ALIASES:
            if len(low) <= 2 and (low in _AMBIGUOUS_INDIAN_STATE_CODES or not has_india_context):
                continue
            state = state or STATE_ALIASES[low]
    return city, state


def normalize_industry(value: str | None, *, sector: str = "private") -> str:
    if not value:
        return "government" if sector == "government" else "other"
    low = re.sub(r"\s+", " ", value.strip().lower()).replace("&", "and")
    if low in INDUSTRY_KEYS:
        return low
    for key, keywords in _INDUSTRY_PATTERNS:
        if any(re.search(rf"\b{re.escape(kw)}\b", low) for kw in keywords):
            return key
    return "government" if sector == "government" else "other"

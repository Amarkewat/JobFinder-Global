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

PRIORITY_INDIAN_CITIES: tuple[str, ...] = (
    "Mumbai",
    "Navi Mumbai",
    "Thane",
    "Pune",
    "Bengaluru",
    "Hyderabad",
    "Chennai",
    "Delhi",
    "New Delhi",
    "Noida",
    "Gurugram",
    "Ahmedabad",
    "Surat",
    "Kolkata",
    "Nagpur",
    "Nashik",
)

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
    "rajkot": ("Rajkot", "Gujarat"),
    "ernakulam": ("Ernakulam", "Kerala"),
    "howrah": ("Howrah", "West Bengal"),
    "mohali": ("Mohali", "Punjab"),
    "sahibzada ajit singh nagar": ("Mohali", "Punjab"),
    "erode": ("Erode", "Tamil Nadu"),
    "serilingampally": ("Serilingampally", "Telangana"),
    "seri lingampally": ("Serilingampally", "Telangana"),
    "secunderabad": ("Secunderabad", "Telangana"),
    "rangareddy": ("Rangareddy", "Telangana"),
    "ranga reddy": ("Rangareddy", "Telangana"),
    "gautam buddha nagar": ("Gautam Buddha Nagar", "Uttar Pradesh"),
    "north 24 parganas": ("North 24 Parganas", "West Bengal"),
    "south 24 parganas": ("South 24 Parganas", "West Bengal"),
    "hooghly": ("Hooghly", "West Bengal"),
    "gandhi nagar": ("Gandhinagar", "Gujarat"),
    "kanchipuram": ("Kanchipuram", "Tamil Nadu"),
    "kancheepuram": ("Kanchipuram", "Tamil Nadu"),
    "tiruvallur": ("Tiruvallur", "Tamil Nadu"),
    "thiruvallur": ("Tiruvallur", "Tamil Nadu"),
    "kolhapur": ("Kolhapur", "Maharashtra"),
    "jalandhar": ("Jalandhar", "Punjab"),
    "gwalior": ("Gwalior", "Madhya Pradesh"),
    "amritsar": ("Amritsar", "Punjab"),
    "ambala": ("Ambala", "Haryana"),
    "aligarh": ("Aligarh", "Uttar Pradesh"),
    "ajmer": ("Ajmer", "Rajasthan"),
    "tirupati": ("Tirupati", "Andhra Pradesh"),
    "pulwama": ("Pulwama", "Jammu and Kashmir"),
    "pondicherry": ("Puducherry", "Puducherry"),
    "panipat": ("Panipat", "Haryana"),
    "moradabad": ("Moradabad", "Uttar Pradesh"),
    "meerut": ("Meerut", "Uttar Pradesh"),
    "mangalore": ("Mangaluru", "Karnataka"),
    "kasaragod": ("Kasaragod", "Kerala"),
    "kasargod": ("Kasaragod", "Kerala"),
    "karur": ("Karur", "Tamil Nadu"),
    "karnal": ("Karnal", "Haryana"),
    "jharsuguda": ("Jharsuguda", "Odisha"),
    "jamshedpur": ("Jamshedpur", "Jharkhand"),
    "dindigul": ("Dindigul", "Tamil Nadu"),
    "yamuna nagar": ("Yamuna Nagar", "Haryana"),
    "yamunanagar": ("Yamuna Nagar", "Haryana"),
    "vellore": ("Vellore", "Tamil Nadu"),
    "vapi": ("Vapi", "Gujarat"),
    "valsad": ("Valsad", "Gujarat"),
    "udupi": ("Udupi", "Karnataka"),
    "tonk": ("Tonk", "Rajasthan"),
    "tiruppur": ("Tiruppur", "Tamil Nadu"),
    "solapur": ("Solapur", "Maharashtra"),
    "sikar": ("Sikar", "Rajasthan"),
    "satara": ("Satara", "Maharashtra"),
    "sangli": ("Sangli", "Maharashtra"),
    "saharanpur": ("Saharanpur", "Uttar Pradesh"),
    "rewari": ("Rewari", "Haryana"),
    "patiala": ("Patiala", "Punjab"),
    "nellore": ("Nellore", "Andhra Pradesh"),
    "nagaur": ("Nagaur", "Rajasthan"),
    "kheda": ("Kheda", "Gujarat"),
    "kanpur nagar": ("Kanpur Nagar", "Uttar Pradesh"),
    "jhajjar": ("Jhajjar", "Haryana"),
    "jamnagar": ("Jamnagar", "Gujarat"),
    "gorakhpur": ("Gorakhpur", "Uttar Pradesh"),
    "dhule": ("Dhule", "Maharashtra"),
    "dharwad": ("Dharwad", "Karnataka"),
    "dewas": ("Dewas", "Madhya Pradesh"),
    "cuttack": ("Cuttack", "Odisha"),
    "chittorgarh": ("Chittorgarh", "Rajasthan"),
    "botad": ("Botad", "Gujarat"),
    "bijnor": ("Bijnor", "Uttar Pradesh"),
    "bhilai": ("Bhilai", "Chhattisgarh"),
    "belgaum": ("Belagavi", "Karnataka"),
    "belagavi": ("Belagavi", "Karnataka"),
    "sonipat": ("Sonipat", "Haryana"),
    "kota": ("Kota", "Rajasthan"),
    "jabalpur": ("Jabalpur", "Madhya Pradesh"),
    "bhilwara": ("Bhilwara", "Rajasthan"),
    "agra": ("Agra", "Uttar Pradesh"),
    "alwar": ("Alwar", "Rajasthan"),
    "panchkula": ("Panchkula", "Haryana"),
    "rohtak": ("Rohtak", "Haryana"),
    "siliguri": ("Siliguri", "West Bengal"),
    "bareilly": ("Bareilly", "Uttar Pradesh"),
    "south delhi": ("Delhi", "Delhi"),
    "south west delhi": ("Delhi", "Delhi"),
    "north delhi": ("Delhi", "Delhi"),
    "west delhi": ("Delhi", "Delhi"),
    "east delhi": ("Delhi", "Delhi"),
    "central delhi": ("Delhi", "Delhi"),
    "north west delhi": ("Delhi", "Delhi"),
    "new delhi": ("New Delhi", "Delhi"),
    "mumbai city": ("Mumbai", "Maharashtra"),
    "mumbai suburban": ("Mumbai", "Maharashtra"),
}

PIN3_TO_STATE: dict[str, str] = {
    "160": "Chandigarh",
    "403": "Goa",
    "605": "Puducherry",
    "682": "Lakshadweep",
    "737": "Sikkim",
    "744": "Andaman and Nicobar Islands",
    "790": "Arunachal Pradesh",
    "791": "Arunachal Pradesh",
    "792": "Arunachal Pradesh",
    "793": "Meghalaya",
    "794": "Meghalaya",
    "795": "Manipur",
    "796": "Mizoram",
    "797": "Nagaland",
    "798": "Nagaland",
    "799": "Tripura",
}

PIN2_TO_STATE: dict[str, str] = {
    "11": "Delhi",
    "12": "Haryana",
    "13": "Haryana",
    "14": "Punjab",
    "15": "Punjab",
    "17": "Himachal Pradesh",
    "18": "Jammu and Kashmir",
    "30": "Rajasthan",
    "31": "Rajasthan",
    "32": "Rajasthan",
    "33": "Rajasthan",
    "34": "Rajasthan",
    "36": "Gujarat",
    "37": "Gujarat",
    "38": "Gujarat",
    "40": "Maharashtra",
    "41": "Maharashtra",
    "42": "Maharashtra",
    "43": "Maharashtra",
    "44": "Maharashtra",
    "45": "Madhya Pradesh",
    "46": "Madhya Pradesh",
    "47": "Madhya Pradesh",
    "48": "Madhya Pradesh",
    "49": "Chhattisgarh",
    "50": "Telangana",
    "51": "Andhra Pradesh",
    "52": "Andhra Pradesh",
    "53": "Andhra Pradesh",
    "56": "Karnataka",
    "57": "Karnataka",
    "58": "Karnataka",
    "59": "Karnataka",
    "60": "Tamil Nadu",
    "61": "Tamil Nadu",
    "62": "Tamil Nadu",
    "63": "Tamil Nadu",
    "64": "Tamil Nadu",
    "67": "Kerala",
    "68": "Kerala",
    "69": "Kerala",
    "70": "West Bengal",
    "71": "West Bengal",
    "72": "West Bengal",
    "75": "Odisha",
    "76": "Odisha",
    "77": "Odisha",
    "78": "Assam",
    "80": "Bihar",
    "84": "Bihar",
    "85": "Bihar",
}

# Ambiguous multi-state city names in India that must NEVER be guessed without explicit state evidence.
AMBIGUOUS_INDIAN_CITIES: set[str] = {
    "aurangabad",
    "bilaspur",
    "hamirpur",
    "islampur",
    "pratapgarh",
    "raigarh",
    "ramgarh",
    "shahjahanpur",
}


def infer_state_from_postal_code(postal_code: str | None) -> str | None:
    """Return Indian state/UT from a 6-digit Indian PIN code when unambiguous."""
    if not postal_code:
        return None
    digits = re.sub(r"\D", "", postal_code)
    if len(digits) != 6:
        return None
    if digits[:3] in PIN3_TO_STATE:
        return PIN3_TO_STATE[digits[:3]]
    return PIN2_TO_STATE.get(digits[:2])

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
    ("it_software", ("it", "software", "saas", "tech", "technologies", "infotech", "systems", "information technology", "cloud", "cyber", "cybersecurity", "ai", "analytics", "data analytics", "digital", "computing", "microsystems", "robotics", "telecom", "telecommunications", "edtech")),
    ("startups", ("startup", "startups", "venture", "ventures", "seed")),
    ("banking_finance", ("bank", "banking", "finance", "financial", "insurance", "fintech", "nbfc", "capital", "investments", "securities", "wealth", "broking", "payments", "credit")),
    ("bpo_support", ("bpo", "kpo", "customer support", "call center", "contact center", "outsourcing", "bpm")),
    ("manufacturing", ("manufacturing", "factory", "industrial", "industries", "automotive", "auto", "motors", "pharma manufacturing", "fmcg", "textiles", "steel", "chemicals", "polymers", "plastics", "cement", "tyres", "logistics", "supply chain")),
    ("healthcare", ("health", "healthcare", "hospital", "hospitals", "pharma", "pharmaceuticals", "medical", "biotech", "diagnostics", "medtech", "therapeutics", "life sciences")),
    ("retail", ("retail", "ecommerce", "e-commerce", "consumer", "store", "stores", "merchandising", "apparel", "fashion")),
    ("engineering", ("engineering", "infrastructure", "infra", "construction", "constructions", "civil", "mechanical", "electrical", "semiconductor", "power", "energy", "solar", "projects", "consulting")),
    ("government", ("government", "psu", "public sector", "ministry", "municipal", "railways", "defence")),
    ("mnc", ("mnc", "multinational", "global capability center", "gcc")),
)

_SUB_INDUSTRY_KEYWORDS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("ai_ml", "it_software", ("artificial intelligence", "ai", "machine learning", "genai", "robotics")),
    ("cybersecurity", "it_software", ("cybersecurity", "cyber", "infosec", "security")),
    ("data_analytics", "it_software", ("analytics", "data science", "big data", "observability")),
    ("software_development", "it_software", ("software", "saas", "infotech", "technologies", "systems", "cloud", "digital")),
    ("telecommunications", "engineering", ("telecom", "telecommunications", "network")),
    ("fintech", "banking_finance", ("fintech", "payments", "broking", "digital banking")),
    ("insurance", "banking_finance", ("insurance", "insurtech", "assurance")),
    ("banking", "banking_finance", ("bank", "banking")),
    ("financial_services", "banking_finance", ("finance", "financial", "capital", "wealth", "securities", "investments", "nbfc")),
    ("pharmaceuticals", "healthcare", ("pharma", "pharmaceuticals", "biotech", "therapeutics", "life sciences")),
    ("healthcare_services", "healthcare", ("healthcare", "hospital", "diagnostics", "medical", "medtech")),
    ("automotive", "manufacturing", ("automotive", "motors", "ev", "mobility")),
    ("logistics", "manufacturing", ("logistics", "supply chain", "freight", "cargo")),
    ("manufacturing_industrial", "manufacturing", ("manufacturing", "textiles", "steel", "chemicals", "polymers", "industries")),
    ("ecommerce", "retail", ("ecommerce", "e-commerce", "d2c", "marketplace")),
    ("retail_consumer", "retail", ("retail", "stores", "apparel", "fashion", "merchandising")),
    ("consulting", "engineering", ("consulting", "advisory", "advisors")),
    ("education", "it_software", ("edtech", "education", "learning")),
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
        elif low in STATE_ALIASES and low not in AMBIGUOUS_INDIAN_CITIES:
            if len(low) <= 2 and (low in _AMBIGUOUS_INDIAN_STATE_CODES or not has_india_context):
                continue
            state = state or STATE_ALIASES[low]
    return city, state


def infer_industry_from_evidence(
    name: str,
    *,
    description: str | None = None,
    sector: str = "private",
) -> tuple[str, str | None]:
    """Infer evidence-based (canonical_industry, sub_industry) from factual name/description without guessing."""
    if sector == "government":
        return "government", "government"
    combined = re.sub(r"\s+", " ", f"{name} {description or ''}".lower()).replace("&", " and ")
    # Require explicit domain words; avoid turning 'techcity realty' into IT software when 'realty' is dominant.
    if re.search(r"\b(?:realty|real estate|developers|builders|housing)\b", combined) and not re.search(
        r"\b(?:software|saas|fintech|cloud|cybersecurity|artificial intelligence)\b", combined
    ):
        return "other", None
    for sub, parent, kws in _SUB_INDUSTRY_KEYWORDS:
        if any(re.search(rf"\b{re.escape(kw)}\b", combined) for kw in kws):
            return parent, sub
    canon = normalize_industry(combined, sector=sector)
    return canon, None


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

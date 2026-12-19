"""Rule-based standardized job summary generator from verified factual fields only."""
from __future__ import annotations

from datetime import date, datetime


def generate_job_summary(
    *,
    title: str,
    company_name: str,
    location: str,
    country: str,
    work_mode: str,
    employment_type: str,
    apply_url: str,
    source_name: str,
    source_url: str | None = None,
    location_city: str | None = None,
    location_state: str | None = None,
    is_fresher: bool = False,
    qualification: str | None = None,
    required_qualification: str | None = None,
    preferred_qualification: str | None = None,
    remote_scope: str | None = None,
    eligibility_countries: str | None = None,
    graduation_batch: str | None = None,
    skills: list[str] | str | None = None,
    experience_text: str | None = None,
    salary_text: str | None = None,
    salary_min: float | None = None,
    salary_max: float | None = None,
    salary_currency: str | None = None,
    vacancy_count: int | None = None,
    deadline: date | str | None = None,
    verified_at: datetime | str | None = None,
) -> str:
    """Build an original standardized factual summary without inventing undisclosed fields."""
    lines: list[str] = [
        f"{title} — {company_name}",
        "",
        f"Role & Employment: {employment_type} ({work_mode.capitalize()})",
    ]

    loc_parts = [p for p in (location_city, location_state) if p]
    loc_line = ", ".join(loc_parts) if loc_parts else location
    if country and country != "ZZ" and country not in loc_line:
        loc_line = f"{loc_line} ({country})"
    if remote_scope == "worldwide" and "worldwide" not in loc_line.lower():
        loc_line = f"{loc_line} — Worldwide Remote"
    elif remote_scope == "country_restricted" and eligibility_countries:
        loc_line = f"{loc_line} (Eligible: {eligibility_countries})"
    elif remote_scope == "multi_country" and eligibility_countries:
        loc_line = f"{loc_line} (Eligible: {eligibility_countries})"
    lines.append(f"Location: {loc_line}")

    elig_parts: list[str] = []
    if required_qualification:
        elig_parts.append(f"Required: {required_qualification}")
    elif qualification:
        elig_parts.append(qualification)
    if preferred_qualification and preferred_qualification != required_qualification:
        elig_parts.append(f"Preferred: {preferred_qualification}")
    if graduation_batch:
        elig_parts.append(f"Batch: {graduation_batch}")
    if is_fresher:
        elig_parts.append("Open to freshers")
    if elig_parts:
        lines.append("Eligibility: " + " | ".join(elig_parts))

    if experience_text:
        lines.append(f"Experience: {experience_text}")

    if isinstance(skills, str):
        skill_list = [s.strip() for s in skills.split(",") if s.strip()]
    else:
        skill_list = list(skills or [])
    if skill_list:
        lines.append("Key Skills: " + ", ".join(skill_list[:15]))

    if salary_text:
        lines.append(f"Compensation: {salary_text}")
    elif salary_min is not None or salary_max is not None:
        cur = salary_currency or ""
        if salary_min is not None and salary_max is not None:
            lines.append(f"Compensation: {cur} {salary_min:,.0f} – {salary_max:,.0f}".strip())
        elif salary_min is not None:
            lines.append(f"Compensation: {cur} {salary_min:,.0f}+".strip())
        else:
            lines.append(f"Compensation: Up to {cur} {salary_max:,.0f}".strip())

    if vacancy_count is not None:
        lines.append(f"Vacancies: {vacancy_count}")

    if deadline:
        lines.append(f"Application Deadline: {deadline} (UTC)")

    lines.extend(
        [
            "",
            f"How to Apply: Submit your application directly through the official link: {apply_url}",
            f"Source Attribution: {source_name}" + (f" ({source_url})" if source_url else ""),
        ]
    )

    if verified_at:
        ver_str = verified_at.strftime("%Y-%m-%d %H:%M UTC") if isinstance(verified_at, datetime) else str(verified_at)
        lines.append(f"Last Verified: {ver_str}")
    else:
        lines.append("Verification Status: Pending manual review")

    return "\n".join(lines)

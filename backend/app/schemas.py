from datetime import date
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from .safety import domain, website

RecordId = Annotated[int, Field(gt=0, le=2**53 - 1)]
Url = Annotated[str, Field(max_length=2048), AfterValidator(website)]
Country = Annotated[str, StringConstraints(to_upper=True, pattern=r"^[a-zA-Z]{2}$")]
Name = Annotated[str, Field(min_length=2, max_length=160)]
Notes = Annotated[str, Field(min_length=3, max_length=2000)]
Category = Literal["government", "private", "remote", "fresher", "international"]
State = Literal["pending", "verified", "queued", "published", "rejected", "archived"]


class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", strict=True)


class CompanyIn(Input):
    name: Name
    sector: Literal["government", "private"]
    country: Country
    website: Url
    description: str = Field(default="", max_length=5000)


class SourceIn(Input):
    name: Name
    kind: Literal["official", "third_party", "ats", "rss", "api"]
    url: Url
    enabled: bool = False


class PermissionIn(Input):
    source_id: RecordId
    collection_allowed: bool
    reuse_allowed: bool
    evidence_url: Url
    notes: Notes
    expires_on: Annotated[date, Field(strict=False)] | None = None


class CareerIn(Input):
    company_id: RecordId
    source_id: RecordId
    url: Url
    enabled: bool = False


class BlockIn(Input):
    host: Annotated[str, AfterValidator(domain)]
    reason: Notes


class JobIn(Input):
    company_id: RecordId
    source_id: RecordId
    title: Name
    location: Name
    country: Country
    work_mode: Literal["onsite", "remote", "hybrid"]
    employment_type: Literal["Full-time", "Part-time", "Contract", "Internship", "Temporary"]
    is_fresher: bool = False
    description: str = Field(min_length=10, max_length=20000)
    apply_url: Url
    deadline: Annotated[date, Field(strict=False)] | None = None


class ScanIn(Input):
    source_id: RecordId
    result: Literal["success", "failed", "skipped"]
    found: int = Field(ge=0, le=1000000)
    notes: Notes


class SettingsIn(Input):
    publishing_enabled: bool
    page_size: int = Field(ge=1, le=50)


class MessageIn(Input):
    email: str = Field(max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    message: Notes

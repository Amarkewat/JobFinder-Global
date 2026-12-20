from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, model_validator

from .safety import domain, website

RecordId = Annotated[int, Field(gt=0, le=2**53 - 1)]
Url = Annotated[str, Field(max_length=2048), AfterValidator(website)]
Country = Annotated[str, StringConstraints(to_upper=True, pattern=r"^[a-zA-Z]{2}$")]
Name = Annotated[str, Field(min_length=2, max_length=160)]
Notes = Annotated[str, Field(min_length=3, max_length=2000)]
Category = Literal["government", "private", "remote", "fresher", "international"]
State = Literal["pending", "verified", "queued", "published", "quarantined", "rejected", "archived", "expired"]
Industry = Literal[
    "it_software",
    "startups",
    "banking_finance",
    "bpo_support",
    "manufacturing",
    "healthcare",
    "retail",
    "engineering",
    "government",
    "mnc",
    "other",
]
CompanyStatus = Literal["discovered", "verified", "actively_hiring", "quarantined"]
WebsiteStatus = Literal[
    "unknown",
    "candidate",
    "under_review",
    "verified",
    "rejected",
    "inactive",
    "suspicious",
    "unreachable",
    "invalid",
]
PriorityTier = Literal["P0", "P1", "P2", "P3", "P4"]
SourceStatus = Literal["candidate", "validated", "approved", "restricted", "blocked"]
EvidenceQuality = Literal["unverified", "robots_only", "terms_documented", "explicit_written", "official_employer"]
PermittedMethod = Literal[
    "manual_only",
    "external_search_link",
    "rss",
    "api",
    "ats_api",
    "html_permitted",
    "playwright_permitted",
]
RobotsStatus = Literal["unchecked", "allowed", "disallowed", "partial", "unreachable"]
TaskType = Literal["company_discovery", "source_scan", "incremental_refresh", "website_verify", "source_validate", "career_discovery", "job_verify", "publish", "expiry_check", "backup"]


class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", strict=True)


class CompanyIn(Input):
    name: Name
    sector: Literal["government", "private"]
    country: Country
    website: Url | None = None
    description: str = Field(default="", max_length=5000)
    state: str | None = Field(default=None, max_length=120)
    district: str | None = Field(default=None, max_length=120)
    city: str | None = Field(default=None, max_length=120)
    industry: Industry = "other"
    is_mnc: bool = False
    company_status: CompanyStatus = "discovered"
    website_status: WebsiteStatus | None = None
    verification_evidence: str | None = Field(default=None, max_length=2000)
    verification_confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    discovery_source: str | None = Field(default=None, max_length=120)


class SourceIn(Input):
    name: Name
    kind: Literal["official", "third_party", "ats", "rss", "api"]
    url: Url
    enabled: bool = False
    category_group: Literal[
        "private_fresher", "government", "international", "major_platform", "employer", "ats", "other"
    ] | None = None
    country: Country | None = None
    status: SourceStatus | None = None
    permitted_method: PermittedMethod | None = None
    external_search_template: str | None = Field(default=None, max_length=512)
    priority: int | None = Field(default=None, ge=1, le=100)
    scan_frequency_minutes: int | None = Field(default=None, ge=5, le=10080)
    validation_notes: str | None = Field(default=None, max_length=2000)


class PermissionIn(Input):
    source_id: RecordId
    collection_allowed: bool
    reuse_allowed: bool
    evidence_url: Url
    notes: Notes
    expires_on: Annotated[date, Field(strict=False)] | None = None
    storage_allowed: bool | None = None
    commercial_reuse_allowed: bool = False
    republication_allowed: bool | None = None
    api_available: bool = False
    rss_available: bool = False
    robots_status: RobotsStatus = "unchecked"
    terms_summary: str | None = Field(default=None, max_length=4000)
    rate_limit_rpm: int = Field(default=10, ge=1, le=120)
    playwright_allowed: bool = False
    evidence_quality: EvidenceQuality | None = None
    revoked_at: Annotated[datetime, Field(strict=False)] | None = None
    revocation_reason: str | None = Field(default=None, max_length=500)
    attribution_requirements: str | None = Field(default=None, max_length=500)
    discovered_policy_url: Url | None = None
    local_display_allowed: bool = False

    @model_validator(mode="after")
    def sync_defaults(self):
        if self.storage_allowed is None:
            self.storage_allowed = False
        if self.republication_allowed is None:
            self.republication_allowed = False
        return self


class CareerIn(Input):
    company_id: RecordId
    source_id: RecordId
    url: Url
    enabled: bool = False
    page_type: Literal["career_page", "ats_board", "rss_feed", "sitemap", "api_endpoint"] = "career_page"
    ats_provider: str | None = Field(default=None, max_length=32)
    notes: str | None = Field(default=None, max_length=2000)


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
    requisition_id: str | None = Field(default=None, max_length=120)
    location_state: str | None = Field(default=None, max_length=120)
    location_city: str | None = Field(default=None, max_length=120)
    salary_min: float | None = Field(default=None, ge=0)
    salary_max: float | None = Field(default=None, ge=0)
    salary_currency: str | None = Field(default=None, max_length=10)
    salary_text: str | None = Field(default=None, max_length=160)
    qualification: str | None = Field(default=None, max_length=255)
    required_qualification: str | None = Field(default=None, max_length=255)
    preferred_qualification: str | None = Field(default=None, max_length=255)
    remote_scope: str | None = Field(default=None, max_length=64)
    eligibility_countries: str | None = Field(default=None, max_length=255)
    experience_text: str | None = Field(default=None, max_length=160)
    experience_min_years: int | None = Field(default=None, ge=0, le=50)
    experience_max_years: int | None = Field(default=None, ge=0, le=50)
    skills: str | None = Field(default=None, max_length=2000)
    graduation_batch: str | None = Field(default=None, max_length=80)
    vacancy_count: int | None = Field(default=None, ge=1, le=100000)
    posted_at: Annotated[datetime, Field(strict=False)] | None = None
    source_url: Url | None = None
    job_category: str | None = Field(default=None, max_length=64)
    visibility_scope: Literal["private_local", "public_export"] = "private_local"
    source_evidence: str | None = Field(default=None, max_length=2000)


class ScanIn(Input):
    source_id: RecordId
    result: Literal["success", "failed", "skipped"]
    found: int = Field(ge=0, le=1000000)
    notes: Notes


class SettingsIn(Input):
    auto_publish: bool | None = None
    freshness_days: int | None = Field(None, ge=1, le=90)
    publishing_enabled: bool
    page_size: int = Field(ge=1, le=50)
    automation_enabled: bool | None = None
    emergency_stop: bool | None = None
    http_worker_limit: int | None = Field(default=None, ge=1, le=4)
    browser_worker_limit: int | None = Field(default=None, ge=0, le=1)


class MessageIn(Input):
    email: str = Field(max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    message: Notes


class ImportMappingIn(Input):
    mapping: dict[str, str]


class WebsiteVerifyIn(Input):
    candidate_url: Url | None = None
    use_wikidata: bool = False


class BulkWebsiteVerifyIn(Input):
    limit: int = Field(default=20, ge=1, le=200)
    use_wikidata: bool = False


class CareerDiscoverIn(Input):
    base_url: Url | None = None
    save: bool = False
    max_candidates: int = Field(default=12, ge=1, le=30)


class DatasetDiscoveryIn(Input):
    dataset_path: str = Field(min_length=1, max_length=512)
    adapter_name: str = Field(default="authorized_dataset", max_length=64)
    country: Country = "IN"
    state_filter: str | None = Field(default=None, max_length=120)
    industry_filter: Industry | None = None
    cursor: str | None = Field(default=None, max_length=64)
    limit: int = Field(default=1000, ge=1, le=20000)
    mapping: dict[str, str] | None = None


class ScanCreateIn(Input):
    urls: list[Url] = Field(min_length=1, max_length=200)
    mode: Literal["single", "multi", "bulk", "source"] = "single"
    source_id: RecordId | None = None
    company_id: RecordId | None = None
    operator_confirmed_permission: bool = False
    use_playwright: bool = False
    run_immediately: bool = True


class ScanApproveIn(Input):
    extracted_ids: list[RecordId] | None = None
    source_id: RecordId | None = None
    company_id: RecordId | None = None


class BulkSourceScanIn(Input):
    source_ids: list[RecordId] = Field(min_length=1, max_length=100)


class ScheduledTaskIn(Input):
    name: Name
    task_type: TaskType
    source_id: RecordId | None = None
    interval_minutes: int = Field(default=1440, ge=5, le=43200)
    enabled: bool = False
    max_retries: int = Field(default=3, ge=0, le=10)
    backoff_seconds: int = Field(default=60, ge=10, le=3600)
    payload: dict | None = None


class AutomationToggleIn(Input):
    automation_enabled: bool
    http_worker_limit: int = Field(default=4, ge=1, le=4)
    browser_worker_limit: int = Field(default=1, ge=0, le=1)


class PriorityWeightsIn(Input):
    country_india: float = Field(ge=0.0, le=30.0)
    priority_state_city: float = Field(ge=0.0, le=30.0)
    industry_priority: float = Field(ge=0.0, le=30.0)
    legal_identity: float = Field(ge=0.0, le=30.0)
    website_signal: float = Field(ge=0.0, le=30.0)
    career_and_ats: float = Field(ge=0.0, le=30.0)
    hiring_and_rights: float = Field(ge=0.0, le=30.0)
    freshness_and_completeness: float = Field(ge=0.0, le=30.0)


class DiscoveryBatchIn(Input):
    name: Name = "Phase 3.1C Pilot Batch"
    batch_size: int = Field(default=25, ge=1, le=50)
    max_requests: int = Field(default=100, ge=1, le=200)
    max_duration_seconds: int = Field(default=1200, ge=10, le=1800)
    company_ids: list[RecordId] | None = Field(default=None, max_length=100)
    use_wikidata: bool = False
    require_candidate: Literal[True] = True
    discover_careers: bool = True
    discover_permissions: bool = True
    run_immediately: bool = False


class BatchItemReviewIn(Input):
    reviewed: bool = True
    note: str | None = Field(default=None, max_length=500)


class CompanyMergeIn(Input):
    canonical_company_id: RecordId
    reason: Notes


class DatasetSourceIn(Input):
    name: Name
    official_url: Url
    download_url: Url | None = None
    dataset_format: Literal["csv", "xlsx", "json", "xml", "html", "api", "unknown"] = "unknown"
    country: Country = "IN"
    geographic_coverage: str = Field(default="India", max_length=200)
    industry_coverage: str = Field(default="All industries", max_length=200)
    estimated_record_count: int | None = Field(default=None, ge=0)
    available_fields: list[str] = Field(default_factory=list, max_length=50)
    includes_websites: bool = False
    dataset_role: Literal["website_acquisition", "identity_enrichment", "blocked", "manual_review"] = "manual_review"
    license_name: str = Field(min_length=2, max_length=120)
    commercial_reuse_conditions: str = Field(min_length=2, max_length=2000)
    attribution_requirements: str | None = Field(default=None, max_length=500)
    access_restrictions: str | None = Field(default=None, max_length=2000)
    last_updated_source: str | None = Field(default=None, max_length=64)
    verification_status: Literal[
        "verified_open", "manual_required", "restricted", "robots_disallowed", "unreachable", "unverified"
    ] = "unverified"
    import_eligibility: Literal["eligible", "manual_download", "enrichment_only", "ineligible"] = "ineligible"
    evidence_url: Url | None = None
    manual_instructions: str | None = Field(default=None, max_length=4000)
    notes: str | None = Field(default=None, max_length=4000)


class SeedImportExecuteIn(Input):
    dataset_source_id: RecordId | None = None
    license_name: str | None = Field(default=None, max_length=120)
    license_verified: bool = False
    dry_run: bool = False
    max_rows: int = Field(default=500, ge=1, le=500)


class SeedMatchDecisionIn(Input):
    action: Literal["approve", "reject"]
    canonical_company_id: RecordId | None = None
    note: str | None = Field(default=None, max_length=500)


class ManualSeedSubmitIn(Input):
    candidate_url: Url
    evidence_source: str = Field(min_length=4, max_length=500)
    career_url: Url | None = None
    notes: str | None = Field(default=None, max_length=1000)


class PermissionRequestDraftIn(Input):
    company_id: RecordId
    source_id: RecordId | None = None
    template_key: Literal["direct_employer_careers", "ats_board_owner", "open_dataset_clarification"] = "direct_employer_careers"
    recipient_label: Name = "Employer Recruitment / Legal Team"
    recipient_contact: str | None = Field(default=None, max_length=255)
    channel: Literal["email", "portal_form", "written_agreement"] = "email"
    proposed_rpm: int = Field(default=10, ge=1, le=60)
    proposed_attribution: str | None = Field(default=None, max_length=500)


class PermissionRequestStatusIn(Input):
    status: Literal["draft", "ready_for_operator_send", "sent_manually", "granted", "declined", "withdrawn"]
    response_notes: str | None = Field(default=None, max_length=2000)
    evidence_url: Url | None = None


class ManualJobImportIn(Input):
    company_name: Name | None = None
    company_id: RecordId | None = None
    source_id: RecordId | None = None
    title: Name
    location: Name
    country: Country = "IN"
    location_state: str | None = Field(default=None, max_length=120)
    location_city: str | None = Field(default=None, max_length=120)
    work_mode: Literal["onsite", "remote", "hybrid"] = "onsite"
    employment_type: Literal["Full-time", "Part-time", "Contract", "Internship", "Temporary"] = "Full-time"
    job_category: str | None = Field(default=None, max_length=64)
    is_fresher: bool = False
    qualification: str | None = Field(default=None, max_length=255)
    required_qualification: str | None = Field(default=None, max_length=255)
    preferred_qualification: str | None = Field(default=None, max_length=255)
    experience_text: str | None = Field(default=None, max_length=160)
    experience_min_years: int | None = Field(default=None, ge=0, le=50)
    experience_max_years: int | None = Field(default=None, ge=0, le=50)
    skills: str | None = Field(default=None, max_length=2000)
    graduation_batch: str | None = Field(default=None, max_length=80)
    salary_min: float | None = Field(default=None, ge=0)
    salary_max: float | None = Field(default=None, ge=0)
    salary_currency: str | None = Field(default=None, max_length=10)
    salary_text: str | None = Field(default=None, max_length=160)
    requisition_id: str | None = Field(default=None, max_length=120)
    posted_at: Annotated[datetime, Field(strict=False)] | None = None
    deadline: Annotated[date, Field(strict=False)] | None = None
    apply_url: Url
    source_url: Url | None = None
    source_evidence: Notes
    description: str = Field(min_length=10, max_length=20000)
    activate_local: bool = False


class JobUrlImportIn(Input):
    urls: list[Url] = Field(min_length=1, max_length=100)
    source_id: RecordId | None = None
    company_id: RecordId | None = None
    manual_reference_only: bool = True
    default_company_name: Name | None = None
    default_title_prefix: str | None = Field(default=None, max_length=120)
    default_location: str = Field(default="India", max_length=120)
    default_country: Country = "IN"
    default_work_mode: Literal["onsite", "remote", "hybrid"] = "onsite"
    default_employment_type: Literal["Full-time", "Part-time", "Contract", "Internship", "Temporary"] = "Full-time"
    source_evidence: Notes
    activate_local: bool = False


class JobImportExecuteIn(Input):
    source_id: RecordId | None = None
    source_evidence: str | None = Field(default=None, max_length=2000)
    dry_run: bool = False
    activate_local: bool = False
    max_rows: int = Field(default=500, ge=1, le=500)

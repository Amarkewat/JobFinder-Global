from datetime import date, datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base, now


class Record(Base):
    __abstract__ = True
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(default=now)


class Company(Record):
    __tablename__ = "companies"
    __table_args__ = (
        CheckConstraint("sector IN ('government','private')"),
        CheckConstraint(
            "industry IN ('it_software','startups','banking_finance','bpo_support',"
            "'manufacturing','healthcare','retail','engineering','government','mnc','other')"
        ),
        CheckConstraint("company_status IN ('discovered','verified','actively_hiring','quarantined')"),
        CheckConstraint(
            "website_status IN ('unknown','candidate','under_review','verified','rejected','inactive','suspicious','unreachable','invalid')"
        ),
        CheckConstraint("priority_tier IN ('P0','P1','P2','P3','P4')"),
        CheckConstraint("verification_confidence >= 0.0 AND verification_confidence <= 1.0"),
        CheckConstraint("priority_score >= 0.0 AND priority_score <= 100.0"),
    )
    name: Mapped[str] = mapped_column(String(160, collation="NOCASE"), unique=True)
    sector: Mapped[str] = mapped_column(index=True)
    country: Mapped[str] = mapped_column(String(2), index=True)
    website: Mapped[str | None] = mapped_column(String(2048), unique=True, nullable=True, default=None)
    description: Mapped[str] = mapped_column(Text, default="", server_default=text("''"))
    state: Mapped[str | None] = mapped_column(String(120), index=True, default=None)
    district: Mapped[str | None] = mapped_column(String(120), index=True, default=None)
    city: Mapped[str | None] = mapped_column(String(120), index=True, default=None)
    industry: Mapped[str] = mapped_column(
        String(64), index=True, default="other", server_default=text("'other'")
    )
    is_mnc: Mapped[bool] = mapped_column(default=False, server_default=text("0"))
    company_status: Mapped[str] = mapped_column(
        String(32), index=True, default="discovered", server_default=text("'discovered'")
    )
    official_domain: Mapped[str | None] = mapped_column(String(255), index=True, default=None)
    website_status: Mapped[str] = mapped_column(
        String(32), index=True, default="unknown", server_default=text("'unknown'")
    )
    verification_evidence: Mapped[str | None] = mapped_column(Text, default=None)
    verification_confidence: Mapped[float] = mapped_column(default=0.0, server_default=text("0.0"))
    last_verified_at: Mapped[datetime | None] = mapped_column(default=None)
    discovery_source: Mapped[str | None] = mapped_column(String(120), default=None)
    discovery_metadata: Mapped[str | None] = mapped_column(Text, default=None)
    quarantine_reason: Mapped[str | None] = mapped_column(String(500), default=None)
    priority_score: Mapped[float] = mapped_column(index=True, default=0.0, server_default=text("0.0"))
    priority_tier: Mapped[str] = mapped_column(
        String(4), index=True, default="P4", server_default=text("'P4'")
    )
    priority_reasons_json: Mapped[str | None] = mapped_column(Text, default=None)
    priority_version: Mapped[str | None] = mapped_column(String(32), default=None)
    priority_calculated_at: Mapped[datetime | None] = mapped_column(default=None)
    discovery_attempts: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    discovery_cooldown_until: Mapped[datetime | None] = mapped_column(default=None)
    last_discovery_error: Mapped[str | None] = mapped_column(String(500), default=None)
    display_name: Mapped[str | None] = mapped_column(String(160), default=None)
    legal_name: Mapped[str | None] = mapped_column(String(160), default=None)
    registration_id: Mapped[str | None] = mapped_column(String(64), index=True, default=None)
    postal_code: Mapped[str | None] = mapped_column(String(20), default=None)
    address_line: Mapped[str | None] = mapped_column(String(500), default=None)
    parent_company_id: Mapped[int | None] = mapped_column(index=True, default=None)
    parent_company_name: Mapped[str | None] = mapped_column(String(160), default=None)
    duplicate_of_company_id: Mapped[int | None] = mapped_column(index=True, default=None)
    updated_at: Mapped[datetime | None] = mapped_column(default=now, onupdate=now)
    jobs: Mapped[list["Job"]] = relationship(back_populates="company", passive_deletes="all")
    careers: Mapped[list["CareerSite"]] = relationship(back_populates="company", passive_deletes="all")
    website_candidates: Mapped[list["CompanyWebsiteCandidate"]] = relationship(
        back_populates="company", passive_deletes="all"
    )


class Source(Record):
    __tablename__ = "sources"
    __table_args__ = (
        CheckConstraint("kind IN ('official','third_party','ats','rss','api')"),
        CheckConstraint("status IN ('candidate','validated','approved','restricted','blocked')"),
        CheckConstraint(
            "permitted_method IN ('manual_only','external_search_link','rss','api',"
            "'ats_api','html_permitted','playwright_permitted')"
        ),
        CheckConstraint("availability_status IN ('unchecked','reachable','unreachable','restricted','error')"),
        CheckConstraint("priority BETWEEN 1 AND 100"),
        CheckConstraint("scan_frequency_minutes >= 5"),
    )
    name: Mapped[str] = mapped_column(String(160, collation="NOCASE"), unique=True)
    kind: Mapped[str] = mapped_column(index=True)
    url: Mapped[str] = mapped_column(unique=True)
    host: Mapped[str] = mapped_column(index=True)
    enabled: Mapped[bool]
    category_group: Mapped[str | None] = mapped_column(String(32), index=True, default=None)
    country: Mapped[str | None] = mapped_column(String(2), index=True, default=None)
    status: Mapped[str] = mapped_column(
        String(32), index=True, default="candidate", server_default=text("'candidate'")
    )
    permitted_method: Mapped[str] = mapped_column(
        String(32), default="manual_only", server_default=text("'manual_only'")
    )
    external_search_template: Mapped[str | None] = mapped_column(String(512), default=None)
    priority: Mapped[int] = mapped_column(default=50, server_default=text("50"))
    scan_frequency_minutes: Mapped[int] = mapped_column(default=1440, server_default=text("1440"))
    last_validated_at: Mapped[datetime | None] = mapped_column(default=None)
    last_scanned_at: Mapped[datetime | None] = mapped_column(default=None)
    availability_status: Mapped[str] = mapped_column(
        String(32), default="unchecked", server_default=text("'unchecked'")
    )
    validation_notes: Mapped[str | None] = mapped_column(Text, default=None)
    permission: Mapped["Permission | None"] = relationship(back_populates="source", passive_deletes="all")


class Permission(Record):
    __tablename__ = "permissions"
    __table_args__ = (
        CheckConstraint("robots_status IN ('unchecked','allowed','disallowed','partial','unreachable')"),
        CheckConstraint("rate_limit_rpm BETWEEN 1 AND 120"),
        CheckConstraint(
            "evidence_quality IN ('unverified','robots_only','terms_documented','explicit_written','official_employer')"
        ),
    )
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id", ondelete="CASCADE"), unique=True)
    collection_allowed: Mapped[bool]
    reuse_allowed: Mapped[bool]
    evidence_url: Mapped[str]
    notes: Mapped[str]
    expires_on: Mapped[date | None]
    storage_allowed: Mapped[bool] = mapped_column(default=False, server_default=text("0"))
    commercial_reuse_allowed: Mapped[bool] = mapped_column(default=False, server_default=text("0"))
    republication_allowed: Mapped[bool] = mapped_column(default=False, server_default=text("0"))
    api_available: Mapped[bool] = mapped_column(default=False, server_default=text("0"))
    rss_available: Mapped[bool] = mapped_column(default=False, server_default=text("0"))
    robots_status: Mapped[str] = mapped_column(
        String(32), default="unchecked", server_default=text("'unchecked'")
    )
    terms_summary: Mapped[str | None] = mapped_column(Text, default=None)
    rate_limit_rpm: Mapped[int] = mapped_column(default=10, server_default=text("10"))
    playwright_allowed: Mapped[bool] = mapped_column(default=False, server_default=text("0"))
    revoked_at: Mapped[datetime | None] = mapped_column(default=None)
    revocation_reason: Mapped[str | None] = mapped_column(String(500), default=None)
    evidence_quality: Mapped[str] = mapped_column(
        String(32), default="unverified", server_default=text("'unverified'")
    )
    attribution_requirements: Mapped[str | None] = mapped_column(String(500), default=None)
    discovered_policy_url: Mapped[str | None] = mapped_column(String(2048), default=None)
    local_display_allowed: Mapped[bool] = mapped_column(default=False, server_default=text("0"))
    source: Mapped[Source] = relationship(back_populates="permission")


class CareerSite(Record):
    __tablename__ = "career_sites"
    __table_args__ = (
        CheckConstraint("page_type IN ('career_page','ats_board','rss_feed','sitemap','api_endpoint')"),
        CheckConstraint("verification_status IN ('candidate','verified','rejected','disabled')"),
    )
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"), index=True)
    url: Mapped[str] = mapped_column(unique=True)
    host: Mapped[str] = mapped_column(index=True)
    enabled: Mapped[bool]
    page_type: Mapped[str] = mapped_column(
        String(32), default="career_page", server_default=text("'career_page'")
    )
    ats_provider: Mapped[str | None] = mapped_column(String(32), default=None)
    discovery_method: Mapped[str | None] = mapped_column(
        String(64), default="manual", server_default=text("'manual'")
    )
    http_status: Mapped[int | None] = mapped_column(default=None)
    last_verified_at: Mapped[datetime | None] = mapped_column(default=None)
    notes: Mapped[str | None] = mapped_column(Text, default=None)
    confidence: Mapped[float] = mapped_column(default=0.0, server_default=text("0.0"))
    verification_status: Mapped[str] = mapped_column(
        String(32), default="candidate", server_default=text("'candidate'")
    )
    employer_relationship: Mapped[str | None] = mapped_column(String(64), default=None)
    evidence: Mapped[str | None] = mapped_column(Text, default=None)
    board_identifier: Mapped[str | None] = mapped_column(String(120), default=None)
    company: Mapped[Company] = relationship(back_populates="careers")


class Block(Record):
    __tablename__ = "blocked_websites"
    host: Mapped[str] = mapped_column(unique=True)
    reason: Mapped[str]


class Job(Record):
    __tablename__ = "jobs"
    __table_args__ = (
        CheckConstraint(
            "state IN ('pending','verified','queued','published','quarantined','rejected','archived','expired')"
        ),
        CheckConstraint("work_mode IN ('onsite','hybrid','remote','unknown')"),
        CheckConstraint("visibility_scope IN ('private_local','public_export')"),
        Index("ix_jobs_review", "state", "last_checked_at", "id"),
        Index("ix_jobs_pay", "salary_currency", "salary_min", "salary_max"),
        Index("ix_jobs_req", "company_id", "requisition_id"),
        Index("ix_jobs_feed", "state", "published_at"),
        Index("uq_jobs_application", "apply_url", unique=True,
              sqlite_where=text("ingestion_method NOT IN ('government_manual','government_rss')")),
        Index("uq_jobs_advertisement", "source_id", "requisition_id", unique=True,
              sqlite_where=text("ingestion_method IN ('government_manual','government_rss')")),
        Index("ix_jobs_country_mode", "country", "work_mode"),
        Index("ix_jobs_visibility_local", "visibility_scope", "local_published_at"),
    )
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"), index=True)
    title: Mapped[str] = mapped_column(String(180), index=True)
    location: Mapped[str]
    country: Mapped[str] = mapped_column(String(2))
    work_mode: Mapped[str]
    employment_type: Mapped[str]
    is_fresher: Mapped[bool] = mapped_column(index=True)
    description: Mapped[str] = mapped_column(Text)
    apply_url: Mapped[str]
    apply_host: Mapped[str] = mapped_column(index=True)
    deadline: Mapped[date | None] = mapped_column(index=True)
    state: Mapped[str] = mapped_column(default="pending")
    verified_at: Mapped[datetime | None]
    published_at: Mapped[datetime | None]
    requisition_id: Mapped[str | None] = mapped_column(String(120), index=True, default=None)
    location_state: Mapped[str | None] = mapped_column(String(120), index=True, default=None)
    location_city: Mapped[str | None] = mapped_column(String(120), index=True, default=None)
    salary_min: Mapped[float | None] = mapped_column(default=None)
    salary_max: Mapped[float | None] = mapped_column(default=None)
    salary_currency: Mapped[str | None] = mapped_column(String(10), default=None)
    salary_text: Mapped[str | None] = mapped_column(String(160), default=None)
    qualification: Mapped[str | None] = mapped_column(String(255), default=None)
    required_qualification: Mapped[str | None] = mapped_column(String(255), default=None)
    preferred_qualification: Mapped[str | None] = mapped_column(String(255), default=None)
    remote_scope: Mapped[str | None] = mapped_column(String(64), default=None)
    eligibility_countries: Mapped[str | None] = mapped_column(String(255), default=None)
    rejection_code: Mapped[str | None] = mapped_column(String(64), default=None)
    rejection_reason: Mapped[str | None] = mapped_column(String(500), default=None)
    experience_text: Mapped[str | None] = mapped_column(String(160), default=None)
    experience_min_years: Mapped[int | None] = mapped_column(index=True, default=None)
    experience_max_years: Mapped[int | None] = mapped_column(default=None)
    skills: Mapped[str | None] = mapped_column(Text, default=None)
    graduation_batch: Mapped[str | None] = mapped_column(String(80), default=None)
    vacancy_count: Mapped[int | None] = mapped_column(default=None)
    expires_at: Mapped[datetime | None]
    posted_at: Mapped[datetime | None] = mapped_column(index=True, default=None)
    source_url: Mapped[str | None] = mapped_column(String(2048), default=None)
    canonical_apply_url: Mapped[str | None] = mapped_column(String(2048), index=True, default=None)
    dedup_fingerprint: Mapped[str | None] = mapped_column(String(64), index=True, default=None)
    content_hash: Mapped[str | None] = mapped_column(String(64), index=True, default=None)
    generated_summary: Mapped[str | None] = mapped_column(Text, default=None)
    last_checked_at: Mapped[datetime | None] = mapped_column(default=None)
    quarantine_reason: Mapped[str | None] = mapped_column(String(500), default=None)
    visibility_scope: Mapped[str] = mapped_column(
        String(24), default="public_export", server_default=text("'public_export'")
    )
    local_published_at: Mapped[datetime | None] = mapped_column(default=None)
    job_category: Mapped[str | None] = mapped_column(String(64), index=True, default=None)
    ingestion_method: Mapped[str] = mapped_column(
        String(32), default="scanner", server_default=text("'scanner'")
    )
    source_evidence: Mapped[str | None] = mapped_column(Text, default=None)
    company: Mapped[Company] = relationship(back_populates="jobs")
    source: Mapped[Source] = relationship()
    notice: Mapped["GovernmentNotice | None"] = relationship(back_populates="job", passive_deletes="all")
    source_references: Mapped[list["JobSourceReference"]] = relationship(
        back_populates="job", passive_deletes="all"
    )


class QueueItem(Record):
    __tablename__ = "publishing_queue"
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), unique=True)
    job: Mapped[Job] = relationship()


class ScanJob(Record):
    __tablename__ = "scan_jobs"
    __table_args__ = (
        CheckConstraint("mode IN ('single','multi','bulk','source')"),
        CheckConstraint("status IN ('queued','running','paused','completed','cancelled','failed')"),
        CheckConstraint("total_urls >= 0"),
        CheckConstraint("processed_urls >= 0"),
    )
    source_id: Mapped[int | None] = mapped_column(ForeignKey("sources.id", ondelete="SET NULL"), index=True, default=None)
    company_id: Mapped[int | None] = mapped_column(ForeignKey("companies.id", ondelete="SET NULL"), index=True, default=None)
    mode: Mapped[str] = mapped_column(String(16), default="single")
    target_urls_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(24), index=True, default="queued")
    total_urls: Mapped[int] = mapped_column(default=0)
    processed_urls: Mapped[int] = mapped_column(default=0)
    career_pages_found: Mapped[int] = mapped_column(default=0)
    jobs_extracted: Mapped[int] = mapped_column(default=0)
    jobs_duplicates: Mapped[int] = mapped_column(default=0)
    jobs_saved: Mapped[int] = mapped_column(default=0)
    error_count: Mapped[int] = mapped_column(default=0)
    cursor_index: Mapped[int] = mapped_column(default=0)
    operator_confirmed_permission: Mapped[bool] = mapped_column(default=False)
    use_playwright: Mapped[bool] = mapped_column(default=False)
    jobs_rejected: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    rejection_diagnostics_json: Mapped[str | None] = mapped_column(Text, default=None)
    notes: Mapped[str | None] = mapped_column(Text, default=None)
    updated_at: Mapped[datetime | None] = mapped_column(default=now, onupdate=now)


class ScanExtractedJob(Record):
    __tablename__ = "scan_extracted_jobs"
    __table_args__ = (
        CheckConstraint("review_status IN ('preview','approved','saved','rejected','duplicate')"),
        CheckConstraint("work_mode IN ('onsite','hybrid','remote')"),
    )
    scan_job_id: Mapped[int] = mapped_column(ForeignKey("scan_jobs.id", ondelete="CASCADE"), index=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("sources.id", ondelete="SET NULL"), index=True, default=None)
    company_id: Mapped[int | None] = mapped_column(ForeignKey("companies.id", ondelete="SET NULL"), index=True, default=None)
    source_url: Mapped[str] = mapped_column(String(2048))
    page_type: Mapped[str] = mapped_column(String(32), default="html")
    ats_provider: Mapped[str | None] = mapped_column(String(32), default=None)
    company_name: Mapped[str] = mapped_column(String(160))
    title: Mapped[str] = mapped_column(String(180))
    requisition_id: Mapped[str | None] = mapped_column(String(120), default=None)
    location: Mapped[str] = mapped_column(String(255), default="Remote")
    location_city: Mapped[str | None] = mapped_column(String(120), default=None)
    location_state: Mapped[str | None] = mapped_column(String(120), default=None)
    country: Mapped[str] = mapped_column(String(2), default="IN")
    work_mode: Mapped[str] = mapped_column(String(16), default="onsite")
    employment_type: Mapped[str] = mapped_column(String(32), default="Full-time")
    is_fresher: Mapped[bool] = mapped_column(default=False)
    salary_min: Mapped[float | None] = mapped_column(default=None)
    salary_max: Mapped[float | None] = mapped_column(default=None)
    salary_currency: Mapped[str | None] = mapped_column(String(10), default=None)
    salary_text: Mapped[str | None] = mapped_column(String(160), default=None)
    qualification: Mapped[str | None] = mapped_column(String(255), default=None)
    required_qualification: Mapped[str | None] = mapped_column(String(255), default=None)
    preferred_qualification: Mapped[str | None] = mapped_column(String(255), default=None)
    remote_scope: Mapped[str | None] = mapped_column(String(64), default=None)
    eligibility_countries: Mapped[str | None] = mapped_column(String(255), default=None)
    rejection_code: Mapped[str | None] = mapped_column(String(64), default=None)
    rejection_reason: Mapped[str | None] = mapped_column(String(500), default=None)
    experience_text: Mapped[str | None] = mapped_column(String(160), default=None)
    experience_min_years: Mapped[int | None] = mapped_column(default=None)
    experience_max_years: Mapped[int | None] = mapped_column(default=None)
    skills_json: Mapped[str | None] = mapped_column(Text, default=None)
    graduation_batch: Mapped[str | None] = mapped_column(String(80), default=None)
    vacancy_count: Mapped[int | None] = mapped_column(default=None)
    description: Mapped[str] = mapped_column(Text, default="")
    generated_summary: Mapped[str | None] = mapped_column(Text, default=None)
    apply_url: Mapped[str] = mapped_column(String(2048))
    canonical_apply_url: Mapped[str] = mapped_column(String(2048), index=True)
    posted_at: Mapped[datetime | None] = mapped_column(default=None)
    deadline: Mapped[date | None] = mapped_column(default=None)
    dedup_fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    duplicate_of_job_id: Mapped[int | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"), default=None)
    review_status: Mapped[str] = mapped_column(String(24), index=True, default="preview")
    saved_job_id: Mapped[int | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"), default=None)
    raw_json: Mapped[str | None] = mapped_column(Text, default=None)


class JobSourceReference(Record):
    __tablename__ = "job_source_references"
    __table_args__ = (
        UniqueConstraint("job_id", "source_id", "source_url", name="uq_job_source_url"),
    )
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id", ondelete="CASCADE"), index=True)
    source_url: Mapped[str] = mapped_column(String(2048))
    requisition_id: Mapped[str | None] = mapped_column(String(120), default=None)
    raw_title: Mapped[str] = mapped_column(String(180))
    raw_location: Mapped[str | None] = mapped_column(String(255), default=None)
    raw_apply_url: Mapped[str] = mapped_column(String(2048))
    raw_payload_hash: Mapped[str] = mapped_column(String(64))
    extraction_method: Mapped[str] = mapped_column(String(32), default="manual")
    last_seen_at: Mapped[datetime] = mapped_column(default=now)
    job: Mapped[Job] = relationship(back_populates="source_references")
    source: Mapped[Source] = relationship()


class Scan(Record):
    __tablename__ = "scans"
    __table_args__ = (
        CheckConstraint("result IN ('success','failed','skipped')"),
        CheckConstraint("found >= 0"),
        Index("ix_scans_recent", "source_id", "created_at"),
    )
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"))
    result: Mapped[str]
    found: Mapped[int]
    notes: Mapped[str]
    scan_job_id: Mapped[int | None] = mapped_column(
        ForeignKey("scan_jobs.id", ondelete="SET NULL"), index=True, default=None
    )
    extracted_count: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    duplicates_count: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    saved_count: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    error_message: Mapped[str | None] = mapped_column(Text, default=None)


class CompanyImportJob(Record):
    __tablename__ = "company_import_jobs"
    __table_args__ = (
        CheckConstraint("file_format IN ('csv','xlsx','json')"),
        CheckConstraint("import_kind IN ('company_bulk','website_seed')"),
        CheckConstraint("status IN ('uploaded','mapped','running','paused','completed','cancelled','failed','rolled_back')"),
        CheckConstraint("total_rows >= 0"),
        CheckConstraint("processed_rows >= 0"),
    )
    filename: Mapped[str] = mapped_column(String(255))
    file_format: Mapped[str] = mapped_column(String(16))
    file_path: Mapped[str] = mapped_column(String(1024))
    file_size_bytes: Mapped[int] = mapped_column(default=0)
    column_mapping_json: Mapped[str | None] = mapped_column(Text, default=None)
    status: Mapped[str] = mapped_column(String(24), index=True, default="uploaded")
    import_kind: Mapped[str] = mapped_column(String(32), default="company_bulk", server_default=text("'company_bulk'"))
    dataset_source_id: Mapped[int | None] = mapped_column(default=None)
    license_verified: Mapped[bool] = mapped_column(default=False, server_default=text("0"))
    dry_run: Mapped[bool] = mapped_column(default=False, server_default=text("0"))
    total_rows: Mapped[int] = mapped_column(default=0)
    processed_rows: Mapped[int] = mapped_column(default=0)
    inserted_rows: Mapped[int] = mapped_column(default=0)
    updated_rows: Mapped[int] = mapped_column(default=0)
    matched_rows: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    possible_rows: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    conflicting_rows: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    duplicate_rows: Mapped[int] = mapped_column(default=0)
    error_rows: Mapped[int] = mapped_column(default=0)
    cursor_offset: Mapped[int] = mapped_column(default=0)
    error_report_json: Mapped[str | None] = mapped_column(Text, default=None)
    rolled_back_at: Mapped[datetime | None] = mapped_column(default=None)
    updated_at: Mapped[datetime | None] = mapped_column(default=now, onupdate=now)


class CompanyDiscoveryRun(Record):
    __tablename__ = "company_discovery_runs"
    __table_args__ = (
        CheckConstraint("status IN ('running','paused','completed','cancelled','failed')"),
    )
    adapter_name: Mapped[str] = mapped_column(String(64), index=True)
    country: Mapped[str] = mapped_column(String(2), default="IN")
    state_filter: Mapped[str | None] = mapped_column(String(120), default=None)
    industry_filter: Mapped[str | None] = mapped_column(String(64), default=None)
    cursor: Mapped[str | None] = mapped_column(String(255), default=None)
    status: Mapped[str] = mapped_column(String(24), index=True, default="running")
    discovered_count: Mapped[int] = mapped_column(default=0)
    inserted_count: Mapped[int] = mapped_column(default=0)
    updated_count: Mapped[int] = mapped_column(default=0)
    skipped_count: Mapped[int] = mapped_column(default=0)
    notes: Mapped[str | None] = mapped_column(Text, default=None)
    finished_at: Mapped[datetime | None] = mapped_column(default=None)


class ScheduledTask(Record):
    __tablename__ = "scheduled_tasks"
    __table_args__ = (
        CheckConstraint(
            "task_type IN ('company_discovery','source_scan','incremental_refresh','website_verify','source_validate','career_discovery','job_verify','publish','expiry_check','backup')"
        ),
        CheckConstraint("status IN ('idle','queued','running','paused','cancelled','failed')"),
        CheckConstraint("interval_minutes >= 5"),
        CheckConstraint("retry_count >= 0"),
        CheckConstraint("max_retries >= 0"),
    )
    name: Mapped[str] = mapped_column(String(160, collation="NOCASE"), unique=True)
    task_type: Mapped[str] = mapped_column(String(32), index=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("sources.id", ondelete="SET NULL"), index=True, default=None)
    payload_json: Mapped[str | None] = mapped_column(Text, default=None)
    interval_minutes: Mapped[int] = mapped_column(default=1440)
    enabled: Mapped[bool] = mapped_column(default=False)
    status: Mapped[str] = mapped_column(String(24), index=True, default="idle")
    cursor: Mapped[str | None] = mapped_column(String(255), default=None)
    next_run_at: Mapped[datetime] = mapped_column(default=now, index=True)
    last_run_at: Mapped[datetime | None] = mapped_column(default=None)
    last_success_at: Mapped[datetime | None] = mapped_column(default=None)
    retry_count: Mapped[int] = mapped_column(default=0)
    max_retries: Mapped[int] = mapped_column(default=3)
    backoff_seconds: Mapped[int] = mapped_column(default=60)
    last_error: Mapped[str | None] = mapped_column(Text, default=None)
    updated_at: Mapped[datetime | None] = mapped_column(default=now, onupdate=now)


class TaskExecution(Record):
    __tablename__ = "task_executions"
    __table_args__ = (
        CheckConstraint("status IN ('queued','running','paused','completed','failed','cancelled','retrying','interrupted')"),
        CheckConstraint("worker_kind IN ('http','browser','local')"),
    )
    task_id: Mapped[int | None] = mapped_column(ForeignKey("scheduled_tasks.id", ondelete="CASCADE"), index=True, default=None)
    scan_job_id: Mapped[int | None] = mapped_column(ForeignKey("scan_jobs.id", ondelete="SET NULL"), index=True, default=None)
    task_type: Mapped[str] = mapped_column(String(32), index=True)
    status: Mapped[str] = mapped_column(String(24), index=True, default="queued")
    worker_kind: Mapped[str] = mapped_column(String(16), default="local")
    started_at: Mapped[datetime | None] = mapped_column(default=None)
    finished_at: Mapped[datetime | None] = mapped_column(default=None)
    attempt: Mapped[int] = mapped_column(default=1)
    items_processed: Mapped[int] = mapped_column(default=0)
    items_succeeded: Mapped[int] = mapped_column(default=0)
    items_failed: Mapped[int] = mapped_column(default=0)
    cursor_before: Mapped[str | None] = mapped_column(String(255), default=None)
    cursor_after: Mapped[str | None] = mapped_column(String(255), default=None)
    error_message: Mapped[str | None] = mapped_column(Text, default=None)
    log_text: Mapped[str | None] = mapped_column(Text, default=None)
    memory_mb: Mapped[float | None] = mapped_column(default=None)


class AppSettings(Base):
    __tablename__ = "settings"
    __table_args__ = (
        CheckConstraint("id = 1"),
        CheckConstraint("page_size BETWEEN 1 AND 50"),
        CheckConstraint("http_worker_limit BETWEEN 1 AND 4"),
        CheckConstraint("browser_worker_limit BETWEEN 0 AND 1"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    local_automation: Mapped[str] = mapped_column(default="stopped", server_default=text("'stopped'"))
    auto_publish: Mapped[bool] = mapped_column(default=False, server_default=text("0"))
    freshness_days: Mapped[int] = mapped_column(default=30, server_default=text("30"))
    publishing_enabled: Mapped[bool]
    page_size: Mapped[int]
    automation_enabled: Mapped[bool] = mapped_column(default=False, server_default=text("0"))
    emergency_stop: Mapped[bool] = mapped_column(default=False, server_default=text("0"))
    http_worker_limit: Mapped[int] = mapped_column(default=4, server_default=text("4"))
    browser_worker_limit: Mapped[int] = mapped_column(default=1, server_default=text("1"))
    priority_weights_json: Mapped[str | None] = mapped_column(Text, default=None)


class Message(Record):
    __tablename__ = "messages"
    email: Mapped[str]
    message: Mapped[str] = mapped_column(Text)


class ReviewEvent(Record):
    """Append-only decision record. Store findings, never raw pages or credentials."""
    __tablename__ = "review_events"
    __table_args__ = (
        CheckConstraint("subject IN ('job','company','source','backup')"),
        Index("ix_events_history", "subject", "record_id", "id"),
        Index("ix_events_action", "action", "created_at"),
    )
    subject: Mapped[str]
    record_id: Mapped[int]
    action: Mapped[str]
    before: Mapped[str | None]
    after: Mapped[str | None]
    evidence: Mapped[str] = mapped_column(Text)


class CompanyWebsiteCandidate(Record):
    """Tracked official website candidates and verification attempts per company."""
    __tablename__ = "company_website_candidates"
    __table_args__ = (
        CheckConstraint(
            "verification_status IN ('unknown','candidate','under_review','verified','rejected','inactive','suspicious','unreachable','invalid')"
        ),
        UniqueConstraint("company_id", "candidate_url", name="uq_company_candidate_url"),
    )
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    candidate_url: Mapped[str] = mapped_column(String(2048))
    normalized_domain: Mapped[str] = mapped_column(String(255), index=True)
    discovery_method: Mapped[str] = mapped_column(String(64), default="manual")
    evidence_source: Mapped[str] = mapped_column(String(500), default="")
    evidence_details_json: Mapped[str | None] = mapped_column(Text, default=None)
    confidence_score: Mapped[float] = mapped_column(default=0.0, server_default=text("0.0"))
    discovered_at: Mapped[datetime] = mapped_column(default=now)
    verification_status: Mapped[str] = mapped_column(
        String(32), index=True, default="candidate", server_default=text("'candidate'")
    )
    rejection_reason: Mapped[str | None] = mapped_column(String(500), default=None)
    last_verified_at: Mapped[datetime | None] = mapped_column(default=None)
    company: Mapped[Company] = relationship(back_populates="website_candidates")


class DiscoveryBatch(Record):
    """Controlled, resumable external website/career/ATS/permission discovery batch."""
    __tablename__ = "discovery_batches"
    __table_args__ = (
        CheckConstraint(
            "status IN ('queued','running','paused','completed','cancelled','failed','stopped_budget','stopped_security')"
        ),
        CheckConstraint("batch_size BETWEEN 1 AND 100"),
        CheckConstraint("max_requests BETWEEN 1 AND 500"),
        CheckConstraint("max_duration_seconds BETWEEN 10 AND 7200"),
    )
    name: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(24), index=True, default="queued")
    batch_size: Mapped[int] = mapped_column(default=25)
    max_requests: Mapped[int] = mapped_column(default=100)
    max_duration_seconds: Mapped[int] = mapped_column(default=1200)
    requests_made: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    processed_count: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    verified_count: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    candidate_count: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    rejected_count: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    failed_count: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    skipped_count: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    cursor_index: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    stop_reason: Mapped[str | None] = mapped_column(String(500), default=None)
    use_wikidata: Mapped[bool] = mapped_column(default=True, server_default=text("1"))
    discover_careers: Mapped[bool] = mapped_column(default=True, server_default=text("1"))
    discover_permissions: Mapped[bool] = mapped_column(default=True, server_default=text("1"))
    started_at: Mapped[datetime | None] = mapped_column(default=None)
    finished_at: Mapped[datetime | None] = mapped_column(default=None)
    updated_at: Mapped[datetime | None] = mapped_column(default=now, onupdate=now)
    items: Mapped[list["DiscoveryBatchItem"]] = relationship(
        back_populates="batch", passive_deletes="all"
    )


class DiscoveryBatchItem(Record):
    """Per-company item state and outbound request audit log inside a DiscoveryBatch."""
    __tablename__ = "discovery_batch_items"
    __table_args__ = (
        CheckConstraint("status IN ('pending','running','completed','failed','skipped','reviewed')"),
        UniqueConstraint("batch_id", "company_id", name="uq_batch_company"),
    )
    batch_id: Mapped[int] = mapped_column(ForeignKey("discovery_batches.id", ondelete="CASCADE"), index=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    sequence_no: Mapped[int] = mapped_column(default=0)
    status: Mapped[str] = mapped_column(String(24), index=True, default="pending")
    attempt_count: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    requests_used: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    website_result: Mapped[str | None] = mapped_column(String(32), default=None)
    career_pages_found: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    ats_detected: Mapped[str | None] = mapped_column(String(120), default=None)
    permission_status: Mapped[str | None] = mapped_column(String(64), default=None)
    error_message: Mapped[str | None] = mapped_column(String(500), default=None)
    request_log_json: Mapped[str | None] = mapped_column(Text, default=None)
    reviewed: Mapped[bool] = mapped_column(default=False, server_default=text("0"))
    updated_at: Mapped[datetime | None] = mapped_column(default=now, onupdate=now)
    batch: Mapped[DiscoveryBatch] = relationship(back_populates="items")


class DatasetSource(Record):
    """Registry of public, government, incubator, and directory company datasets with license evidence."""
    __tablename__ = "dataset_sources"
    __table_args__ = (
        CheckConstraint("dataset_format IN ('csv','xlsx','json','xml','html','api','unknown')"),
        CheckConstraint("dataset_role IN ('website_acquisition','identity_enrichment','blocked','manual_review')"),
        CheckConstraint(
            "verification_status IN ('verified_open','manual_required','restricted','robots_disallowed','unreachable','unverified')"
        ),
        CheckConstraint("import_eligibility IN ('eligible','manual_download','enrichment_only','ineligible')"),
    )
    name: Mapped[str] = mapped_column(String(160, collation="NOCASE"), unique=True)
    official_url: Mapped[str] = mapped_column(String(2048))
    download_url: Mapped[str | None] = mapped_column(String(2048), default=None)
    dataset_format: Mapped[str] = mapped_column(String(32), default="unknown", server_default=text("'unknown'"))
    country: Mapped[str] = mapped_column(String(2), default="IN", server_default=text("'IN'"))
    geographic_coverage: Mapped[str] = mapped_column(String(200), default="India")
    industry_coverage: Mapped[str] = mapped_column(String(200), default="All industries")
    estimated_record_count: Mapped[int | None] = mapped_column(default=None)
    available_fields_json: Mapped[str] = mapped_column(Text, default="[]", server_default=text("'[]'"))
    includes_websites: Mapped[bool] = mapped_column(default=False, server_default=text("0"))
    dataset_role: Mapped[str] = mapped_column(
        String(32), default="manual_review", server_default=text("'manual_review'")
    )
    license_name: Mapped[str] = mapped_column(String(120), default="Unverified / Unknown")
    commercial_reuse_conditions: Mapped[str] = mapped_column(Text, default="Requires operator license verification")
    attribution_requirements: Mapped[str | None] = mapped_column(String(500), default=None)
    access_restrictions: Mapped[str | None] = mapped_column(Text, default=None)
    last_updated_source: Mapped[str | None] = mapped_column(String(64), default=None)
    verification_status: Mapped[str] = mapped_column(
        String(32), index=True, default="unverified", server_default=text("'unverified'")
    )
    import_eligibility: Mapped[str] = mapped_column(
        String(32), index=True, default="ineligible", server_default=text("'ineligible'")
    )
    evidence_url: Mapped[str | None] = mapped_column(String(2048), default=None)
    manual_instructions: Mapped[str | None] = mapped_column(Text, default=None)
    notes: Mapped[str | None] = mapped_column(Text, default=None)
    last_researched_at: Mapped[datetime | None] = mapped_column(default=None)


class CompanySeedMatch(Record):
    """Row-level provenance, matching classification, review queue, and rollback tracking for website seed imports."""
    __tablename__ = "company_seed_matches"
    __table_args__ = (
        CheckConstraint(
            "match_category IN ('exact_match','strong_match','possible_match','conflicting_match','new_company','rejected')"
        ),
        CheckConstraint(
            "applied_action IN ('created_company','attached_candidate','queued_review','preserved_verified','dry_run','rejected','rolled_back')"
        ),
        CheckConstraint("review_status IN ('pending','approved','rejected','auto_applied','rolled_back')"),
    )
    import_job_id: Mapped[int] = mapped_column(ForeignKey("company_import_jobs.id", ondelete="CASCADE"), index=True)
    row_number: Mapped[int] = mapped_column(default=0)
    raw_company_name: Mapped[str] = mapped_column(String(160))
    raw_legal_name: Mapped[str | None] = mapped_column(String(160), default=None)
    raw_brand_name: Mapped[str | None] = mapped_column(String(160), default=None)
    raw_website: Mapped[str | None] = mapped_column(String(2048), default=None)
    raw_career_url: Mapped[str | None] = mapped_column(String(2048), default=None)
    raw_registration_id: Mapped[str | None] = mapped_column(String(64), default=None)
    raw_country: Mapped[str] = mapped_column(String(2), default="IN")
    raw_state: Mapped[str | None] = mapped_column(String(120), default=None)
    raw_city: Mapped[str | None] = mapped_column(String(120), default=None)
    raw_industry: Mapped[str | None] = mapped_column(String(64), default=None)
    dataset_source_name: Mapped[str | None] = mapped_column(String(160), default=None)
    source_url: Mapped[str | None] = mapped_column(String(2048), default=None)
    license_name: Mapped[str | None] = mapped_column(String(120), default=None)
    evidence_note: Mapped[str | None] = mapped_column(Text, default=None)
    dataset_updated_at: Mapped[str | None] = mapped_column(String(64), default=None)
    match_category: Mapped[str] = mapped_column(String(32), index=True)
    match_score: Mapped[float] = mapped_column(default=0.0, server_default=text("0.0"))
    matched_company_id: Mapped[int | None] = mapped_column(ForeignKey("companies.id", ondelete="SET NULL"), index=True, default=None)
    match_reason: Mapped[str | None] = mapped_column(String(500), default=None)
    applied_action: Mapped[str] = mapped_column(String(32), default="dry_run", server_default=text("'dry_run'"))
    review_status: Mapped[str] = mapped_column(String(24), index=True, default="pending", server_default=text("'pending'"))
    created_company_id: Mapped[int | None] = mapped_column(default=None)
    created_candidate_id: Mapped[int | None] = mapped_column(default=None)


class EmployerPermissionRequest(Record):
    """Operator-controlled permission outreach templates & manual consent tracking (never auto-sends messages)."""
    __tablename__ = "employer_permission_requests"
    __table_args__ = (
        CheckConstraint("channel IN ('email','portal_form','written_agreement')"),
        CheckConstraint("status IN ('draft','ready_for_operator_send','sent_manually','granted','declined','withdrawn')"),
        CheckConstraint("proposed_rpm BETWEEN 1 AND 60"),
    )
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("sources.id", ondelete="SET NULL"), index=True, default=None)
    recipient_label: Mapped[str] = mapped_column(String(160))
    recipient_contact: Mapped[str | None] = mapped_column(String(255), default=None)
    channel: Mapped[str] = mapped_column(String(32), default="email", server_default=text("'email'"))
    template_key: Mapped[str] = mapped_column(String(64), default="direct_employer_careers")
    subject: Mapped[str] = mapped_column(String(255))
    body_text: Mapped[str] = mapped_column(Text)
    requested_rights_json: Mapped[str] = mapped_column(Text, default="{}")
    proposed_attribution: Mapped[str] = mapped_column(String(500), default="Direct link and attribution to employer")
    proposed_rpm: Mapped[int] = mapped_column(default=10, server_default=text("10"))
    status: Mapped[str] = mapped_column(String(32), index=True, default="draft", server_default=text("'draft'"))
    response_notes: Mapped[str | None] = mapped_column(Text, default=None)
    evidence_url: Mapped[str | None] = mapped_column(String(2048), default=None)
    updated_at: Mapped[datetime | None] = mapped_column(default=now, onupdate=now)


class JobImportBatch(Record):
    """Audit trail and rollback/error metadata for manual CSV/XLSX/JSON and URL job imports."""
    __tablename__ = "job_import_batches"
    __table_args__ = (
        CheckConstraint("import_kind IN ('manual_entry','url_list','csv','xlsx','json')"),
        CheckConstraint("status IN ('uploaded','previewed','completed','failed')"),
    )
    import_kind: Mapped[str] = mapped_column(String(24), default="csv")
    filename: Mapped[str] = mapped_column(String(255), default="manual-entry")
    file_path: Mapped[str | None] = mapped_column(String(500), default=None)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("sources.id", ondelete="SET NULL"), index=True, default=None)
    column_mapping_json: Mapped[str | None] = mapped_column(Text, default=None)
    total_rows: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    valid_rows: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    inserted_rows: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    duplicate_rows: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    expired_rows: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    rejected_rows: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    errors_json: Mapped[str | None] = mapped_column(Text, default=None)
    status: Mapped[str] = mapped_column(String(24), default="uploaded", server_default=text("'uploaded'"))


class LocalSchedule(Base):
    """A grant for a single reviewed feed. It has no authority over general tasks."""
    __tablename__ = "local_schedules"
    __table_args__ = (CheckConstraint("interval_minutes >= 5"),)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id", ondelete="CASCADE"), primary_key=True)
    permission_id: Mapped[int] = mapped_column(ForeignKey("permissions.id", ondelete="CASCADE"))
    endpoint: Mapped[str]
    grant_digest: Mapped[str]
    interval_minutes: Mapped[int]
    next_run_at: Mapped[datetime] = mapped_column(default=now, index=True)
    blocked_until: Mapped[datetime | None]
    last_attempt_at: Mapped[datetime | None]
    scan_id: Mapped[int | None] = mapped_column(ForeignKey("scan_jobs.id", ondelete="SET NULL"))
    failures: Mapped[int] = mapped_column(default=0)
    successes: Mapped[int] = mapped_column(default=0)
    duplicates: Mapped[int] = mapped_column(default=0)
    retry_count: Mapped[int] = mapped_column(default=0)
    last_error: Mapped[str | None]
    suspended: Mapped[bool] = mapped_column(default=False)


class Member(Record):
    __tablename__ = "members"
    email: Mapped[str] = mapped_column(String(254, collation="NOCASE"), unique=True)
    verifier: Mapped[str]
    profile: Mapped[str] = mapped_column(Text, default="{}")
    operator: Mapped[bool] = mapped_column(default=False)
    disabled: Mapped[bool] = mapped_column(default=False)
    trial_at: Mapped[datetime | None]
    plan: Mapped[str] = mapped_column(default="free")
    until: Mapped[datetime | None]
    day: Mapped[date | None]
    analyses: Mapped[int] = mapped_column(default=0)


class MemberSession(Record):
    __tablename__ = "member_sessions"
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id", ondelete="CASCADE"), index=True)
    digest: Mapped[str] = mapped_column(unique=True)
    until: Mapped[datetime]


class TrackedOpening(Record):
    __tablename__ = "tracked_openings"
    __table_args__ = (UniqueConstraint("member_id", "job_id"),)
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id", ondelete="CASCADE"))
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"))
    stage: Mapped[str]
    interview: Mapped[datetime | None]
    notes: Mapped[str] = mapped_column(Text, default="")


class SandboxOrder(Record):
    __tablename__ = "sandbox_orders"
    __table_args__ = (UniqueConstraint("member_id", "reference"),)
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id", ondelete="CASCADE"))
    reference: Mapped[str]
    plan: Mapped[str]
    amount: Mapped[int]
    coupon: Mapped[str]
    until: Mapped[datetime]
    refunded_at: Mapped[datetime | None]


class Article(Record):
    __tablename__ = "articles"
    slug: Mapped[str] = mapped_column(unique=True)
    topic: Mapped[str]
    title: Mapped[str]
    body: Mapped[str] = mapped_column(Text)
    stage: Mapped[str] = mapped_column(default="draft")
    release: Mapped[datetime | None] = mapped_column(index=True)


class SupportCase(Record):
    __tablename__ = "support_cases"
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id", ondelete="CASCADE"), index=True)
    subject: Mapped[str]
    message: Mapped[str] = mapped_column(Text)
    stage: Mapped[str] = mapped_column(default="open")
    response: Mapped[str] = mapped_column(Text, default="")


class EmployerAccess(Record):
    __tablename__ = "employer_access"
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id", ondelete="CASCADE"), unique=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), index=True)
    evidence: Mapped[str]
    approved: Mapped[bool] = mapped_column(default=False)
    decision: Mapped[str] = mapped_column(default="")


class HiringDraft(Record):
    __tablename__ = "hiring_drafts"
    access_id: Mapped[int] = mapped_column(ForeignKey("employer_access.id", ondelete="CASCADE"), index=True)
    title: Mapped[str]
    description: Mapped[str] = mapped_column(Text)
    apply_url: Mapped[str] = mapped_column(unique=True)
    closing: Mapped[date]
    event: Mapped[datetime | None]
    venue: Mapped[str]
    job_id: Mapped[int | None] = mapped_column(ForeignKey("jobs.id", ondelete="SET NULL"), unique=True)
    featured: Mapped[bool] = mapped_column(default=False)


class ExpressionOfInterest(Record):
    __tablename__ = "expressions_of_interest"
    __table_args__ = (UniqueConstraint("draft_id", "member_id"),)
    draft_id: Mapped[int] = mapped_column(ForeignKey("hiring_drafts.id", ondelete="CASCADE"))
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id", ondelete="CASCADE"), index=True)
    introduction: Mapped[str] = mapped_column(Text)
    stage: Mapped[str] = mapped_column(default="received")


class GovernmentNotice(Record):
    """One searchable job per issuer/advertisement, even for a shared application portal."""
    __tablename__ = "government_notices"
    identity: Mapped[str] = mapped_column(unique=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), unique=True)
    digest: Mapped[str]
    payload: Mapped[str] = mapped_column(Text)
    status: Mapped[str]
    checked: Mapped[datetime]
    job: Mapped[Job] = relationship(back_populates="notice")


class GovernmentReview(Record):
    __tablename__ = "government_reviews"
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"), index=True)
    digest: Mapped[str]
    permission_digest: Mapped[str]
    payload: Mapped[str] = mapped_column(Text)
    stage: Mapped[str] = mapped_column(index=True)
    reason: Mapped[str] = mapped_column(default="")
    attempts: Mapped[int] = mapped_column(default=0)
    due: Mapped[datetime] = mapped_column(default=now)
    processed: Mapped[datetime | None]


class RecruitmentFile(Record):
    """Private receipt keyed on the bytes, independent of filenames or worker lifetimes."""
    __tablename__ = "recruitment_files"
    fingerprint: Mapped[str] = mapped_column(unique=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("sources.id", ondelete="SET NULL"))
    review_id: Mapped[int | None] = mapped_column(ForeignKey("government_reviews.id", ondelete="SET NULL"))
    stage: Mapped[str] = mapped_column(index=True)
    reason: Mapped[str] = mapped_column(default="")
    permission_digest: Mapped[str | None]
    payload: Mapped[str] = mapped_column(Text, default="{}")
    archive: Mapped[str | None]
    received: Mapped[datetime | None]
    duplicates: Mapped[int] = mapped_column(default=0)


class Campaign(Record):
    """Local drafts and explicitly entered, aggregate campaign outcomes only."""
    __tablename__ = "campaigns"
    name: Mapped[str]
    channel: Mapped[str]
    content: Mapped[str] = mapped_column(Text)
    stage: Mapped[str] = mapped_column(default="draft")
    visits: Mapped[int] = mapped_column(default=0)
    conversions: Mapped[int] = mapped_column(default=0)
    __table_args__ = (CheckConstraint("conversions >= 0 AND visits >= conversions"),)


class Invite(Record):
    __tablename__ = "member_invites"
    owner_id: Mapped[int] = mapped_column(ForeignKey("members.id", ondelete="CASCADE"),unique=True)
    code: Mapped[str] = mapped_column(unique=True)


class Referral(Record):
    __tablename__ = "member_referrals"
    invite_id: Mapped[int] = mapped_column(ForeignKey("member_invites.id", ondelete="CASCADE"))
    member_id: Mapped[int] = mapped_column(ForeignKey("members.id", ondelete="CASCADE"),unique=True)


class SecurityEvent(Record):
    __tablename__ = "security_events"
    member_id: Mapped[int | None] = mapped_column(ForeignKey("members.id", ondelete="CASCADE"),index=True)
    action: Mapped[str]

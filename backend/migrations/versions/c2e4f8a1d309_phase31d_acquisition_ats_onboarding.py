"""Phase 3.1D dataset source registry, website seed import matching/rollback, and permission outreach."""
from alembic import op
import sqlalchemy as sa

revision = "c2e4f8a1d309"
down_revision = "a4c8d1e2b709"
branch_labels = depends_on = None

IMPORT_STATUS_OLD = "'uploaded','mapped','running','paused','completed','cancelled','failed'"
IMPORT_STATUS_NEW = "'uploaded','mapped','running','paused','completed','cancelled','failed','rolled_back'"


def upgrade():
    with op.batch_alter_table(
        "company_import_jobs",
        recreate="always",
        table_args=(
            sa.CheckConstraint("file_format IN ('csv','xlsx','json')"),
            sa.CheckConstraint("import_kind IN ('company_bulk','website_seed')"),
            sa.CheckConstraint(f"status IN ({IMPORT_STATUS_NEW})"),
            sa.CheckConstraint("total_rows >= 0"),
            sa.CheckConstraint("processed_rows >= 0"),
        ),
    ) as batch_op:
        batch_op.add_column(
            sa.Column("import_kind", sa.String(length=32), nullable=False, server_default=sa.text("'company_bulk'"))
        )
        batch_op.add_column(sa.Column("dataset_source_id", sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column("license_verified", sa.Boolean(), nullable=False, server_default=sa.text("0"))
        )
        batch_op.add_column(sa.Column("dry_run", sa.Boolean(), nullable=False, server_default=sa.text("0")))
        batch_op.add_column(sa.Column("matched_rows", sa.Integer(), nullable=False, server_default=sa.text("0")))
        batch_op.add_column(sa.Column("possible_rows", sa.Integer(), nullable=False, server_default=sa.text("0")))
        batch_op.add_column(sa.Column("conflicting_rows", sa.Integer(), nullable=False, server_default=sa.text("0")))
        batch_op.add_column(sa.Column("rolled_back_at", sa.DateTime(), nullable=True))

    op.create_table(
        "dataset_sources",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("name", sa.String(length=160, collation="NOCASE"), nullable=False, unique=True),
        sa.Column("official_url", sa.String(length=2048), nullable=False),
        sa.Column("download_url", sa.String(length=2048), nullable=True),
        sa.Column("dataset_format", sa.String(length=32), nullable=False, server_default=sa.text("'unknown'")),
        sa.Column("country", sa.String(length=2), nullable=False, server_default=sa.text("'IN'")),
        sa.Column("geographic_coverage", sa.String(length=200), nullable=False),
        sa.Column("industry_coverage", sa.String(length=200), nullable=False),
        sa.Column("estimated_record_count", sa.Integer(), nullable=True),
        sa.Column("available_fields_json", sa.Text(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column("includes_websites", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("dataset_role", sa.String(length=32), nullable=False, server_default=sa.text("'manual_review'")),
        sa.Column("license_name", sa.String(length=120), nullable=False),
        sa.Column("commercial_reuse_conditions", sa.Text(), nullable=False),
        sa.Column("attribution_requirements", sa.String(length=500), nullable=True),
        sa.Column("access_restrictions", sa.Text(), nullable=True),
        sa.Column("last_updated_source", sa.String(length=64), nullable=True),
        sa.Column("verification_status", sa.String(length=32), nullable=False, server_default=sa.text("'unverified'")),
        sa.Column("import_eligibility", sa.String(length=32), nullable=False, server_default=sa.text("'ineligible'")),
        sa.Column("evidence_url", sa.String(length=2048), nullable=True),
        sa.Column("manual_instructions", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("last_researched_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint("dataset_format IN ('csv','xlsx','json','xml','html','api','unknown')"),
        sa.CheckConstraint("dataset_role IN ('website_acquisition','identity_enrichment','blocked','manual_review')"),
        sa.CheckConstraint(
            "verification_status IN ('verified_open','manual_required','restricted','robots_disallowed','unreachable','unverified')"
        ),
        sa.CheckConstraint("import_eligibility IN ('eligible','manual_download','enrichment_only','ineligible')"),
    )
    op.create_index("ix_dataset_sources_verification_status", "dataset_sources", ["verification_status"], unique=False)
    op.create_index("ix_dataset_sources_import_eligibility", "dataset_sources", ["import_eligibility"], unique=False)

    op.create_table(
        "company_seed_matches",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("import_job_id", sa.Integer(), sa.ForeignKey("company_import_jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("row_number", sa.Integer(), nullable=False),
        sa.Column("raw_company_name", sa.String(length=160), nullable=False),
        sa.Column("raw_legal_name", sa.String(length=160), nullable=True),
        sa.Column("raw_brand_name", sa.String(length=160), nullable=True),
        sa.Column("raw_website", sa.String(length=2048), nullable=True),
        sa.Column("raw_career_url", sa.String(length=2048), nullable=True),
        sa.Column("raw_registration_id", sa.String(length=64), nullable=True),
        sa.Column("raw_country", sa.String(length=2), nullable=False),
        sa.Column("raw_state", sa.String(length=120), nullable=True),
        sa.Column("raw_city", sa.String(length=120), nullable=True),
        sa.Column("raw_industry", sa.String(length=64), nullable=True),
        sa.Column("dataset_source_name", sa.String(length=160), nullable=True),
        sa.Column("source_url", sa.String(length=2048), nullable=True),
        sa.Column("license_name", sa.String(length=120), nullable=True),
        sa.Column("evidence_note", sa.Text(), nullable=True),
        sa.Column("dataset_updated_at", sa.String(length=64), nullable=True),
        sa.Column("match_category", sa.String(length=32), nullable=False),
        sa.Column("match_score", sa.Double(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("matched_company_id", sa.Integer(), sa.ForeignKey("companies.id", ondelete="SET NULL"), nullable=True),
        sa.Column("match_reason", sa.String(length=500), nullable=True),
        sa.Column("applied_action", sa.String(length=32), nullable=False, server_default=sa.text("'dry_run'")),
        sa.Column("review_status", sa.String(length=24), nullable=False, server_default=sa.text("'pending'")),
        sa.Column("created_company_id", sa.Integer(), nullable=True),
        sa.Column("created_candidate_id", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "match_category IN ('exact_match','strong_match','possible_match','conflicting_match','new_company','rejected')"
        ),
        sa.CheckConstraint(
            "applied_action IN ('created_company','attached_candidate','queued_review','preserved_verified','dry_run','rejected','rolled_back')"
        ),
        sa.CheckConstraint("review_status IN ('pending','approved','rejected','auto_applied','rolled_back')"),
    )
    op.create_index("ix_company_seed_matches_import_job_id", "company_seed_matches", ["import_job_id"], unique=False)
    op.create_index("ix_company_seed_matches_match_category", "company_seed_matches", ["match_category"], unique=False)
    op.create_index("ix_company_seed_matches_matched_company_id", "company_seed_matches", ["matched_company_id"], unique=False)
    op.create_index("ix_company_seed_matches_review_status", "company_seed_matches", ["review_status"], unique=False)

    op.create_table(
        "employer_permission_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_id", sa.Integer(), sa.ForeignKey("sources.id", ondelete="SET NULL"), nullable=True),
        sa.Column("recipient_label", sa.String(length=160), nullable=False),
        sa.Column("recipient_contact", sa.String(length=255), nullable=True),
        sa.Column("channel", sa.String(length=32), nullable=False, server_default=sa.text("'email'")),
        sa.Column("template_key", sa.String(length=64), nullable=False),
        sa.Column("subject", sa.String(length=255), nullable=False),
        sa.Column("body_text", sa.Text(), nullable=False),
        sa.Column("requested_rights_json", sa.Text(), nullable=False),
        sa.Column("proposed_attribution", sa.String(length=500), nullable=False),
        sa.Column("proposed_rpm", sa.Integer(), nullable=False, server_default=sa.text("10")),
        sa.Column("status", sa.String(length=32), nullable=False, server_default=sa.text("'draft'")),
        sa.Column("response_notes", sa.Text(), nullable=True),
        sa.Column("evidence_url", sa.String(length=2048), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint("channel IN ('email','portal_form','written_agreement')"),
        sa.CheckConstraint("status IN ('draft','ready_for_operator_send','sent_manually','granted','declined','withdrawn')"),
        sa.CheckConstraint("proposed_rpm BETWEEN 1 AND 60"),
    )
    op.create_index(
        "ix_employer_permission_requests_company_id", "employer_permission_requests", ["company_id"], unique=False
    )
    op.create_index(
        "ix_employer_permission_requests_source_id", "employer_permission_requests", ["source_id"], unique=False
    )
    op.create_index("ix_employer_permission_requests_status", "employer_permission_requests", ["status"], unique=False)


def downgrade():
    op.drop_table("employer_permission_requests")
    op.drop_table("company_seed_matches")
    op.drop_table("dataset_sources")

    op.execute("UPDATE company_import_jobs SET status='completed' WHERE status='rolled_back'")
    with op.batch_alter_table(
        "company_import_jobs",
        recreate="always",
        table_args=(
            sa.CheckConstraint("file_format IN ('csv','xlsx','json')"),
            sa.CheckConstraint(f"status IN ({IMPORT_STATUS_OLD})"),
            sa.CheckConstraint("total_rows >= 0"),
            sa.CheckConstraint("processed_rows >= 0"),
        ),
    ) as batch_op:
        batch_op.drop_column("rolled_back_at")
        batch_op.drop_column("conflicting_rows")
        batch_op.drop_column("possible_rows")
        batch_op.drop_column("matched_rows")
        batch_op.drop_column("dry_run")
        batch_op.drop_column("license_verified")
        batch_op.drop_column("dataset_source_id")
        batch_op.drop_column("import_kind")

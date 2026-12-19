"""Phase 3.1C priority scoring, multi-candidate website verification, ATS & permission evidence, and discovery batches."""
from alembic import op
import sqlalchemy as sa

revision = "a4c8d1e2b709"
down_revision = "f3b19c4d2e10"
branch_labels = depends_on = None

WEB_OLD = "'unknown','candidate','verified','unreachable','invalid'"
WEB_NEW = "'unknown','candidate','under_review','verified','rejected','inactive','suspicious','unreachable','invalid'"
COLUMNS = "title, skills, location, location_city, location_state, country, qualification, experience_text, work_mode, description"
FTS_INSERT = f"""INSERT INTO job_fts(rowid, {COLUMNS}, employer, industry)
                 SELECT j.id, {', '.join('j.' + col for col in COLUMNS.split(', '))}, c.name, c.industry
                 FROM jobs j JOIN companies c ON j.company_id=c.id"""


def _drop_fts_triggers():
    for name in ("jobs_fts_add", "jobs_fts_change", "jobs_fts_remove", "companies_fts_change"):
        op.execute(f"DROP TRIGGER IF EXISTS {name}")


def _create_fts_triggers():
    op.execute(f"CREATE TRIGGER jobs_fts_add AFTER INSERT ON jobs BEGIN {FTS_INSERT} WHERE j.id=new.id; END")
    op.execute(
        f"CREATE TRIGGER jobs_fts_change AFTER UPDATE OF {COLUMNS}, company_id ON jobs BEGIN "
        f"DELETE FROM job_fts WHERE rowid=old.id; {FTS_INSERT} WHERE j.id=new.id; END"
    )
    op.execute("CREATE TRIGGER jobs_fts_remove AFTER DELETE ON jobs BEGIN DELETE FROM job_fts WHERE rowid=old.id; END")
    op.execute(
        "CREATE TRIGGER companies_fts_change AFTER UPDATE OF name, industry ON companies BEGIN "
        "UPDATE job_fts SET employer=new.name, industry=new.industry "
        "WHERE rowid IN (SELECT id FROM jobs WHERE company_id=new.id); END"
    )


def upgrade():
    _drop_fts_triggers()

    with op.batch_alter_table(
        "companies",
        schema=None,
        table_args=(sa.CheckConstraint("sector IN ('government','private')"),),
    ) as batch_op:
        batch_op.drop_constraint("ck_companies_website_status", type_="check")
        batch_op.create_check_constraint("ck_companies_website_status", f"website_status IN ({WEB_NEW})")
        batch_op.create_check_constraint("ck_companies_priority_tier", "priority_tier IN ('P0','P1','P2','P3','P4')")
        batch_op.create_check_constraint("ck_companies_priority_score", "priority_score >= 0.0 AND priority_score <= 100.0")
        batch_op.add_column(sa.Column("priority_score", sa.Double(), nullable=False, server_default=sa.text("0.0")))
        batch_op.add_column(sa.Column("priority_tier", sa.String(length=4), nullable=False, server_default=sa.text("'P4'")))
        batch_op.add_column(sa.Column("priority_reasons_json", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("priority_version", sa.String(length=32), nullable=True))
        batch_op.add_column(sa.Column("priority_calculated_at", sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column("discovery_attempts", sa.Integer(), nullable=False, server_default=sa.text("0")))
        batch_op.add_column(sa.Column("discovery_cooldown_until", sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column("last_discovery_error", sa.String(length=500), nullable=True))
        batch_op.add_column(sa.Column("display_name", sa.String(length=160), nullable=True))
        batch_op.add_column(sa.Column("legal_name", sa.String(length=160), nullable=True))
        batch_op.add_column(sa.Column("registration_id", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("postal_code", sa.String(length=20), nullable=True))
        batch_op.add_column(sa.Column("address_line", sa.String(length=500), nullable=True))
        batch_op.add_column(sa.Column("parent_company_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("parent_company_name", sa.String(length=160), nullable=True))
        batch_op.add_column(sa.Column("duplicate_of_company_id", sa.Integer(), nullable=True))
        batch_op.create_index("ix_companies_priority_score", ["priority_score"], unique=False)
        batch_op.create_index("ix_companies_priority_tier", ["priority_tier"], unique=False)
        batch_op.create_index("ix_companies_registration_id", ["registration_id"], unique=False)
        batch_op.create_index("ix_companies_parent_company_id", ["parent_company_id"], unique=False)
        batch_op.create_index("ix_companies_duplicate_of_company_id", ["duplicate_of_company_id"], unique=False)

    with op.batch_alter_table(
        "career_sites",
        schema=None,
        table_args=(
            sa.CheckConstraint(
                "page_type IN ('career_page','ats_board','rss_feed','sitemap','api_endpoint')",
                name="ck_career_sites_page_type",
            ),
        ),
    ) as batch_op:
        batch_op.add_column(sa.Column("confidence", sa.Double(), nullable=False, server_default=sa.text("0.0")))
        batch_op.add_column(
            sa.Column("verification_status", sa.String(length=32), nullable=False, server_default=sa.text("'candidate'"))
        )
        batch_op.create_check_constraint(
            "ck_career_sites_verification_status",
            "verification_status IN ('candidate','verified','rejected','disabled')",
        )
        batch_op.add_column(sa.Column("employer_relationship", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("evidence", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("board_identifier", sa.String(length=120), nullable=True))

    op.add_column("permissions", sa.Column("attribution_requirements", sa.String(length=500), nullable=True))
    op.add_column("permissions", sa.Column("discovered_policy_url", sa.String(length=2048), nullable=True))
    op.add_column("settings", sa.Column("priority_weights_json", sa.Text(), nullable=True))

    op.create_table(
        "company_website_candidates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("candidate_url", sa.String(length=2048), nullable=False),
        sa.Column("normalized_domain", sa.String(length=255), nullable=False),
        sa.Column("discovery_method", sa.String(length=64), nullable=False),
        sa.Column("evidence_source", sa.String(length=500), nullable=False),
        sa.Column("evidence_details_json", sa.Text(), nullable=True),
        sa.Column("confidence_score", sa.Double(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("discovered_at", sa.DateTime(), nullable=False),
        sa.Column("verification_status", sa.String(length=32), nullable=False, server_default=sa.text("'candidate'")),
        sa.Column("rejection_reason", sa.String(length=500), nullable=True),
        sa.Column("last_verified_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint(f"verification_status IN ({WEB_NEW})", name="ck_candidate_website_status"),
        sa.UniqueConstraint("company_id", "candidate_url", name="uq_company_candidate_url"),
    )
    op.create_index("ix_company_website_candidates_company_id", "company_website_candidates", ["company_id"], unique=False)
    op.create_index(
        "ix_company_website_candidates_normalized_domain", "company_website_candidates", ["normalized_domain"], unique=False
    )
    op.create_index(
        "ix_company_website_candidates_verification_status",
        "company_website_candidates",
        ["verification_status"],
        unique=False,
    )

    op.create_table(
        "discovery_batches",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("batch_size", sa.Integer(), nullable=False),
        sa.Column("max_requests", sa.Integer(), nullable=False),
        sa.Column("max_duration_seconds", sa.Integer(), nullable=False),
        sa.Column("requests_made", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("processed_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("verified_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("candidate_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("rejected_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("failed_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("skipped_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("cursor_index", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("stop_reason", sa.String(length=500), nullable=True),
        sa.Column("use_wikidata", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("discover_careers", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("discover_permissions", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("finished_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint(
            "status IN ('queued','running','paused','completed','cancelled','failed','stopped_budget','stopped_security')",
            name="ck_discovery_batch_status",
        ),
        sa.CheckConstraint("batch_size BETWEEN 1 AND 100", name="ck_discovery_batch_size"),
        sa.CheckConstraint("max_requests BETWEEN 1 AND 500", name="ck_discovery_batch_max_requests"),
        sa.CheckConstraint("max_duration_seconds BETWEEN 10 AND 7200", name="ck_discovery_batch_duration"),
    )
    op.create_index("ix_discovery_batches_status", "discovery_batches", ["status"], unique=False)

    op.create_table(
        "discovery_batch_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("batch_id", sa.Integer(), sa.ForeignKey("discovery_batches.id", ondelete="CASCADE"), nullable=False),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("sequence_no", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("requests_used", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("website_result", sa.String(length=32), nullable=True),
        sa.Column("career_pages_found", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("ats_detected", sa.String(length=120), nullable=True),
        sa.Column("permission_status", sa.String(length=64), nullable=True),
        sa.Column("error_message", sa.String(length=500), nullable=True),
        sa.Column("request_log_json", sa.Text(), nullable=True),
        sa.Column("reviewed", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint(
            "status IN ('pending','running','completed','failed','skipped','reviewed')",
            name="ck_discovery_batch_item_status",
        ),
        sa.UniqueConstraint("batch_id", "company_id", name="uq_batch_company"),
    )
    op.create_index("ix_discovery_batch_items_batch_id", "discovery_batch_items", ["batch_id"], unique=False)
    op.create_index("ix_discovery_batch_items_company_id", "discovery_batch_items", ["company_id"], unique=False)
    op.create_index("ix_discovery_batch_items_status", "discovery_batch_items", ["status"], unique=False)

    _create_fts_triggers()


def downgrade():
    _drop_fts_triggers()

    op.drop_table("discovery_batch_items")
    op.drop_table("discovery_batches")
    op.drop_table("company_website_candidates")

    with op.batch_alter_table(
        "settings",
        schema=None,
        table_args=(
            sa.CheckConstraint("id = 1"),
            sa.CheckConstraint("page_size BETWEEN 1 AND 50"),
            sa.CheckConstraint("http_worker_limit BETWEEN 1 AND 4", name="ck_settings_http_workers"),
            sa.CheckConstraint("browser_worker_limit BETWEEN 0 AND 1", name="ck_settings_browser_workers"),
        ),
    ) as batch_op:
        batch_op.drop_column("priority_weights_json")

    with op.batch_alter_table("permissions", schema=None) as batch_op:
        batch_op.drop_column("discovered_policy_url")
        batch_op.drop_column("attribution_requirements")

    with op.batch_alter_table(
        "career_sites",
        schema=None,
        table_args=(
            sa.CheckConstraint(
                "page_type IN ('career_page','ats_board','rss_feed','sitemap','api_endpoint')",
                name="ck_career_sites_page_type",
            ),
        ),
    ) as batch_op:
        batch_op.drop_constraint("ck_career_sites_verification_status", type_="check")
        batch_op.drop_column("board_identifier")
        batch_op.drop_column("evidence")
        batch_op.drop_column("employer_relationship")
        batch_op.drop_column("verification_status")
        batch_op.drop_column("confidence")

    op.execute("UPDATE companies SET website_status='candidate' WHERE website_status='under_review'")
    op.execute("UPDATE companies SET website_status='invalid' WHERE website_status IN ('rejected','inactive','suspicious')")
    with op.batch_alter_table(
        "companies",
        schema=None,
        table_args=(sa.CheckConstraint("sector IN ('government','private')"),),
    ) as batch_op:
        batch_op.drop_index("ix_companies_duplicate_of_company_id")
        batch_op.drop_index("ix_companies_parent_company_id")
        batch_op.drop_index("ix_companies_registration_id")
        batch_op.drop_index("ix_companies_priority_tier")
        batch_op.drop_index("ix_companies_priority_score")
        batch_op.drop_constraint("ck_companies_priority_score", type_="check")
        batch_op.drop_constraint("ck_companies_priority_tier", type_="check")
        batch_op.drop_constraint("ck_companies_website_status", type_="check")
        batch_op.create_check_constraint("ck_companies_website_status", f"website_status IN ({WEB_OLD})")
        for col in (
            "duplicate_of_company_id",
            "parent_company_name",
            "parent_company_id",
            "address_line",
            "postal_code",
            "registration_id",
            "legal_name",
            "display_name",
            "last_discovery_error",
            "discovery_cooldown_until",
            "discovery_attempts",
            "priority_calculated_at",
            "priority_version",
            "priority_reasons_json",
            "priority_tier",
            "priority_score",
        ):
            batch_op.drop_column(col)

    _create_fts_triggers()

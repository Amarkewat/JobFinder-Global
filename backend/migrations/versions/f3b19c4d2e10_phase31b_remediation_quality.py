"""Phase 3.1B quarantine states, permission evidence quality, and extraction quality fields."""
from alembic import op
import sqlalchemy as sa

revision = "f3b19c4d2e10"
down_revision = "c0326b7d3aa1"
branch_labels = depends_on = None

COMP_STATES_OLD = "'discovered','verified','actively_hiring'"
COMP_STATES_NEW = "'discovered','verified','actively_hiring','quarantined'"
JOB_STATES_OLD = "'pending','verified','queued','published','rejected','archived','expired'"
JOB_STATES_NEW = "'pending','verified','queued','published','quarantined','rejected','archived','expired'"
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
        batch_op.drop_constraint("ck_companies_status", type_="check")
        batch_op.create_check_constraint("ck_companies_status", f"company_status IN ({COMP_STATES_NEW})")
        batch_op.add_column(sa.Column("quarantine_reason", sa.String(length=500), nullable=True))

    with op.batch_alter_table("permissions", schema=None) as batch_op:
        batch_op.add_column(sa.Column("revoked_at", sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column("revocation_reason", sa.String(length=500), nullable=True))
        batch_op.add_column(
            sa.Column("evidence_quality", sa.String(length=32), nullable=False, server_default=sa.text("'unverified'"))
        )
        batch_op.create_check_constraint(
            "ck_permissions_evidence_quality",
            "evidence_quality IN ('unverified','robots_only','terms_documented','explicit_written','official_employer')",
        )

    with op.batch_alter_table(
        "jobs",
        recreate="always",
        table_args=(
            sa.CheckConstraint(f"state IN ({JOB_STATES_NEW})"),
            sa.CheckConstraint("work_mode IN ('onsite','hybrid','remote')"),
        ),
    ) as batch_op:
        batch_op.add_column(sa.Column("quarantine_reason", sa.String(length=500), nullable=True))
        batch_op.add_column(sa.Column("rejection_code", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("rejection_reason", sa.String(length=500), nullable=True))
        batch_op.add_column(sa.Column("required_qualification", sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column("preferred_qualification", sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column("remote_scope", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("eligibility_countries", sa.String(length=255), nullable=True))

    for col in (
        sa.Column("required_qualification", sa.String(length=255), nullable=True),
        sa.Column("preferred_qualification", sa.String(length=255), nullable=True),
        sa.Column("remote_scope", sa.String(length=64), nullable=True),
        sa.Column("eligibility_countries", sa.String(length=255), nullable=True),
        sa.Column("rejection_code", sa.String(length=64), nullable=True),
        sa.Column("rejection_reason", sa.String(length=500), nullable=True),
    ):
        op.add_column("scan_extracted_jobs", col)

    op.add_column("scan_jobs", sa.Column("jobs_rejected", sa.Integer(), nullable=False, server_default=sa.text("0")))
    op.add_column("scan_jobs", sa.Column("rejection_diagnostics_json", sa.Text(), nullable=True))

    with op.batch_alter_table(
        "review_events",
        recreate="always",
        table_args=(sa.CheckConstraint("subject IN ('job','company','source','backup')"),),
    ):
        pass

    _create_fts_triggers()


def downgrade():
    _drop_fts_triggers()

    op.execute("UPDATE review_events SET subject='company' WHERE subject='source'")
    with op.batch_alter_table(
        "review_events",
        recreate="always",
        table_args=(sa.CheckConstraint("subject IN ('job','company','backup')"),),
    ):
        pass

    with op.batch_alter_table(
        "scan_jobs",
        schema=None,
        table_args=(
            sa.CheckConstraint("mode IN ('single','multi','bulk','source')"),
            sa.CheckConstraint("status IN ('queued','running','paused','completed','cancelled','failed')"),
            sa.CheckConstraint("total_urls >= 0"),
            sa.CheckConstraint("processed_urls >= 0"),
        ),
    ) as batch_op:
        batch_op.drop_column("rejection_diagnostics_json")
        batch_op.drop_column("jobs_rejected")

    with op.batch_alter_table(
        "scan_extracted_jobs",
        schema=None,
        table_args=(
            sa.CheckConstraint("review_status IN ('preview','approved','saved','rejected','duplicate')"),
            sa.CheckConstraint("work_mode IN ('onsite','hybrid','remote')"),
        ),
    ) as batch_op:
        batch_op.drop_column("rejection_reason")
        batch_op.drop_column("rejection_code")
        batch_op.drop_column("eligibility_countries")
        batch_op.drop_column("remote_scope")
        batch_op.drop_column("preferred_qualification")
        batch_op.drop_column("required_qualification")

    op.execute("UPDATE jobs SET state='pending' WHERE state='quarantined'")
    with op.batch_alter_table(
        "jobs",
        recreate="always",
        table_args=(
            sa.CheckConstraint(f"state IN ({JOB_STATES_OLD})"),
            sa.CheckConstraint("work_mode IN ('onsite','hybrid','remote')"),
        ),
    ) as batch_op:
        batch_op.drop_column("eligibility_countries")
        batch_op.drop_column("remote_scope")
        batch_op.drop_column("preferred_qualification")
        batch_op.drop_column("required_qualification")
        batch_op.drop_column("rejection_reason")
        batch_op.drop_column("rejection_code")
        batch_op.drop_column("quarantine_reason")

    with op.batch_alter_table("permissions", schema=None) as batch_op:
        batch_op.drop_constraint("ck_permissions_evidence_quality", type_="check")
        batch_op.drop_column("evidence_quality")
        batch_op.drop_column("revocation_reason")
        batch_op.drop_column("revoked_at")

    op.execute("UPDATE companies SET company_status='discovered' WHERE company_status='quarantined'")
    with op.batch_alter_table(
        "companies",
        schema=None,
        table_args=(sa.CheckConstraint("sector IN ('government','private')"),),
    ) as batch_op:
        batch_op.drop_constraint("ck_companies_status", type_="check")
        batch_op.create_check_constraint("ck_companies_status", f"company_status IN ({COMP_STATES_OLD})")
        batch_op.drop_column("quarantine_reason")

    _create_fts_triggers()

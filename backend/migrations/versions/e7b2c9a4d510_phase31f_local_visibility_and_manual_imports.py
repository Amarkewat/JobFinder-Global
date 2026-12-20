"""Phase 3.1F separate local private visibility, local_display_allowed right, and manual job import batches."""
from alembic import op
import sqlalchemy as sa

revision = "e7b2c9a4d510"
down_revision = "c2e4f8a1d309"
branch_labels = depends_on = None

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

    op.add_column(
        "permissions",
        sa.Column("local_display_allowed", sa.Boolean(), nullable=False, server_default=sa.text("0")),
    )

    with op.batch_alter_table(
        "jobs",
        recreate="always",
        table_args=(
            sa.CheckConstraint(
                "state IN ('pending','verified','queued','published','quarantined','rejected','archived','expired')"
            ),
            sa.CheckConstraint("work_mode IN ('onsite','hybrid','remote')"),
            sa.CheckConstraint("visibility_scope IN ('private_local','public_export')"),
        ),
    ) as batch_op:
        batch_op.add_column(
            sa.Column("visibility_scope", sa.String(length=24), nullable=False, server_default=sa.text("'public_export'"))
        )
        batch_op.add_column(sa.Column("local_published_at", sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column("job_category", sa.String(length=64), nullable=True))
        batch_op.add_column(
            sa.Column("ingestion_method", sa.String(length=32), nullable=False, server_default=sa.text("'scanner'"))
        )
        batch_op.add_column(sa.Column("source_evidence", sa.Text(), nullable=True))

    op.create_index("ix_jobs_job_category", "jobs", ["job_category"], unique=False)
    op.create_index("ix_jobs_visibility_local", "jobs", ["visibility_scope", "local_published_at"], unique=False)

    op.create_table(
        "job_import_batches",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("import_kind", sa.String(length=24), nullable=False, server_default=sa.text("'csv'")),
        sa.Column("filename", sa.String(length=255), nullable=False, server_default=sa.text("'manual-entry'")),
        sa.Column("file_path", sa.String(length=500), nullable=True),
        sa.Column("source_id", sa.Integer(), sa.ForeignKey("sources.id", ondelete="SET NULL"), nullable=True),
        sa.Column("column_mapping_json", sa.Text(), nullable=True),
        sa.Column("total_rows", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("valid_rows", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("inserted_rows", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("duplicate_rows", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("expired_rows", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("rejected_rows", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("errors_json", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False, server_default=sa.text("'uploaded'")),
        sa.CheckConstraint("import_kind IN ('manual_entry','url_list','csv','xlsx','json')"),
        sa.CheckConstraint("status IN ('uploaded','previewed','completed','failed')"),
    )
    op.create_index("ix_job_import_batches_source_id", "job_import_batches", ["source_id"], unique=False)

    _create_fts_triggers()


def downgrade():
    _drop_fts_triggers()

    op.drop_table("job_import_batches")
    op.drop_index("ix_jobs_visibility_local", table_name="jobs")
    op.drop_index("ix_jobs_job_category", table_name="jobs")

    with op.batch_alter_table(
        "jobs",
        recreate="always",
        table_args=(
            sa.CheckConstraint(
                "state IN ('pending','verified','queued','published','quarantined','rejected','archived','expired')"
            ),
            sa.CheckConstraint("work_mode IN ('onsite','hybrid','remote')"),
        ),
    ) as batch_op:
        batch_op.drop_column("source_evidence")
        batch_op.drop_column("ingestion_method")
        batch_op.drop_column("job_category")
        batch_op.drop_column("local_published_at")
        batch_op.drop_column("visibility_scope")

    op.drop_column("permissions", "local_display_allowed")
    _create_fts_triggers()

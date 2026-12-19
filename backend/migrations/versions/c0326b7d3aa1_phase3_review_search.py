"""Review history, publishing controls, expiry, local schedules and incremental FTS."""
from alembic import op
import sqlalchemy as sa

revision = "c0326b7d3aa1"
down_revision = "0b236a32d828"
branch_labels = depends_on = None

STATES = "'pending','verified','queued','published','rejected','archived'"
TASKS = "'company_discovery','source_scan','incremental_refresh','website_verify','source_validate'"
NEW = "'career_discovery','job_verify','publish','expiry_check','backup'"
INDEXES = {"ix_jobs_review": ["state", "last_checked_at", "id"],
           "ix_jobs_pay": ["salary_currency", "salary_min", "salary_max"],
           "ix_jobs_req": ["company_id", "requisition_id"]}
COLUMNS = "title, skills, location, location_city, location_state, country, qualification, experience_text, work_mode, description"


def constraints(up):
    states = STATES + (",'expired'" if up else "")
    tasks = TASKS + ("," + NEW if up else "")
    # Re-declare all unnamed checks. Alembic skips these during SQLite reflection.
    for name, checks in {
        "jobs": [f"state IN ({states})", "work_mode IN ('onsite','hybrid','remote')"],
        "scheduled_tasks": [f"task_type IN ({tasks})", "interval_minutes >= 5",
                            "status IN ('idle','queued','running','paused','cancelled','failed')",
                            "retry_count >= 0", "max_retries >= 0"],
    }.items():
        with op.batch_alter_table(name, recreate="always",
                                  table_args=tuple(sa.CheckConstraint(c) for c in checks)):
            pass


def upgrade():
    constraints(True)
    op.add_column("settings", sa.Column("auto_publish", sa.Boolean(), nullable=False, server_default="0"))
    op.add_column("settings", sa.Column("freshness_days", sa.Integer(), nullable=False, server_default="30"))
    for name, cols in INDEXES.items():
        op.create_index(name, "jobs", cols)
    op.create_table("review_events", sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("created_at", sa.DateTime, nullable=False),
                    sa.Column("subject", sa.String, nullable=False),
                    sa.Column("record_id", sa.Integer, nullable=False),
                    sa.Column("action", sa.String, nullable=False),
                    sa.Column("before", sa.String), sa.Column("after", sa.String),
                    sa.Column("evidence", sa.Text, nullable=False),
                    sa.CheckConstraint("subject IN ('job','company','backup')"))
    op.create_index("ix_events_history", "review_events", ["subject", "record_id", "id"])
    op.create_index("ix_events_action", "review_events", ["action", "created_at"])
    op.execute(f"CREATE VIRTUAL TABLE job_fts USING fts5({COLUMNS}, employer, industry, tokenize='unicode61 remove_diacritics 2')")
    fields = ", ".join("j." + col for col in COLUMNS.split(", "))
    insert = f"""INSERT INTO job_fts(rowid, {COLUMNS}, employer, industry)
                 SELECT j.id, {fields}, c.name, c.industry FROM jobs j JOIN companies c ON j.company_id=c.id"""
    op.execute(insert)
    op.execute(f"""CREATE TRIGGER jobs_fts_add AFTER INSERT ON jobs BEGIN
                   {insert} WHERE j.id=new.id; END""")
    op.execute(f"""CREATE TRIGGER jobs_fts_change AFTER UPDATE OF {COLUMNS}, company_id ON jobs BEGIN
                   DELETE FROM job_fts WHERE rowid=old.id;
                   {insert} WHERE j.id=new.id; END""")
    op.execute("""CREATE TRIGGER jobs_fts_remove AFTER DELETE ON jobs BEGIN
                  DELETE FROM job_fts WHERE rowid=old.id; END""")
    op.execute("""CREATE TRIGGER companies_fts_change AFTER UPDATE OF name, industry ON companies BEGIN
                  UPDATE job_fts SET employer=new.name, industry=new.industry
                  WHERE rowid IN (SELECT id FROM jobs WHERE company_id=new.id); END""")


def downgrade():
    if op.get_bind().exec_driver_sql(f"SELECT 1 FROM scheduled_tasks WHERE task_type IN ({NEW})").first():
        raise ValueError("Export and retire Phase 3 schedules before downgrading a disposable copy")
    for name in ("jobs_fts_add", "jobs_fts_change", "jobs_fts_remove", "companies_fts_change"):
        op.execute(f"DROP TRIGGER {name}")
    op.execute("DROP TABLE job_fts")
    op.drop_table("review_events")
    for name in INDEXES:
        op.drop_index(name, table_name="jobs")
    op.drop_column("settings", "auto_publish")
    op.drop_column("settings", "freshness_days")
    op.execute("UPDATE jobs SET state='archived' WHERE state='expired'")
    constraints(False)

"""Private feed schedule grants and queue. No implicit enrollment or network calls."""
import sqlalchemy as sa
from alembic import op

revision = "f31a70c4d982"
down_revision = "e7b2c9a4d510"
branch_labels = depends_on = None
depends_on = None


def upgrade():
    op.add_column("settings", sa.Column("local_automation", sa.String(), nullable=False,
                                       server_default=sa.text("'stopped'")))
    op.add_column("jobs", sa.Column("expires_at", sa.DateTime()))
    op.create_table(
        "local_schedules",
        sa.Column("source_id", sa.Integer(), sa.ForeignKey("sources.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("permission_id", sa.Integer(), sa.ForeignKey("permissions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("endpoint", sa.String(), nullable=False),
        sa.Column("grant_digest", sa.String(), nullable=False),
        sa.Column("interval_minutes", sa.Integer(), nullable=False),
        sa.Column("next_run_at", sa.DateTime(), nullable=False),
        sa.Column("blocked_until", sa.DateTime()),
        sa.Column("last_attempt_at", sa.DateTime()),
        sa.Column("scan_id", sa.Integer(), sa.ForeignKey("scan_jobs.id", ondelete="SET NULL")),
        *(sa.Column(name, sa.Integer(), nullable=False)
          for name in ("failures", "successes", "duplicates", "retry_count")),
        sa.Column("last_error", sa.String()),
        sa.Column("suspended", sa.Boolean(), nullable=False),
        sa.CheckConstraint("interval_minutes >= 5"),
    )
    op.create_index("ix_local_schedules_next_run_at", "local_schedules", ["next_run_at"])


def downgrade():
    op.drop_table("local_schedules")
    op.drop_column("jobs", "expires_at")
    op.drop_column("settings", "local_automation")

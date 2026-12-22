"""government_recruitment

Revision ID: 09fb14061272
Revises: bd521ae2c483
Create Date: 2026-12-21 22:27:26.602622

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '09fb14061272'
down_revision: Union[str, Sequence[str], None] = 'bd521ae2c483'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def change_jobs(up):
    # Preserve all FTS triggers including the employer rename trigger during SQLite table replacement.
    db = op.get_bind()
    jobs = sa.Table("jobs", sa.MetaData(), autoload_with=db)
    triggers = db.exec_driver_sql(
        "SELECT name,sql FROM sqlite_master WHERE type='trigger' AND (tbl_name='jobs' OR sql LIKE '%job_fts%')"
    ).all()
    for name, sql in triggers:
        db.exec_driver_sql('DROP TRIGGER "' + name.replace('"', '""') + '"')
    for constraint in list(jobs.constraints):
        if isinstance(constraint, sa.CheckConstraint) and 'work_mode' in str(constraint.sqltext):
            jobs.constraints.remove(constraint)
        if isinstance(constraint, sa.UniqueConstraint) and list(constraint.columns.keys()) == ['apply_url']:
            jobs.constraints.remove(constraint)
    for index in list(jobs.indexes):
        if index.name in ('uq_jobs_advertisement', 'uq_jobs_application'):
            jobs.indexes.remove(index)
    modes = "'onsite','hybrid','remote'" + (",'unknown'" if up else "")
    jobs.append_constraint(sa.CheckConstraint(f"work_mode IN ({modes})", name="ck_job_mode"))
    if not up:
        jobs.append_constraint(sa.UniqueConstraint("apply_url"))
    with op.batch_alter_table('jobs', recreate='always', copy_from=jobs):
        pass
    for name, sql in triggers:
        db.exec_driver_sql(sql)


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('government_reviews',
    sa.Column('source_id', sa.Integer(), nullable=False),
    sa.Column('digest', sa.String(), nullable=False),
    sa.Column('permission_digest', sa.String(), nullable=False),
    sa.Column('payload', sa.Text(), nullable=False),
    sa.Column('stage', sa.String(), nullable=False),
    sa.Column('reason', sa.String(), nullable=False),
    sa.Column('attempts', sa.Integer(), nullable=False),
    sa.Column('due', sa.DateTime(), nullable=False),
    sa.Column('processed', sa.DateTime(), nullable=True),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['source_id'], ['sources.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('government_reviews', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_government_reviews_source_id'), ['source_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_government_reviews_stage'), ['stage'], unique=False)

    op.create_table('government_notices',
    sa.Column('identity', sa.String(), nullable=False),
    sa.Column('job_id', sa.Integer(), nullable=False),
    sa.Column('digest', sa.String(), nullable=False),
    sa.Column('payload', sa.Text(), nullable=False),
    sa.Column('status', sa.String(), nullable=False),
    sa.Column('checked', sa.DateTime(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['job_id'], ['jobs.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('identity'),
    sa.UniqueConstraint('job_id')
    )
    change_jobs(True)
    with op.batch_alter_table('jobs', schema=None) as batch_op:
        batch_op.create_index('uq_jobs_advertisement', ['source_id', 'requisition_id'], unique=True, sqlite_where=sa.text("ingestion_method IN ('government_manual','government_rss')"))
        batch_op.create_index('uq_jobs_application', ['apply_url'], unique=True, sqlite_where=sa.text("ingestion_method NOT IN ('government_manual','government_rss')"))



def downgrade() -> None:
    """Downgrade schema."""
    if op.get_bind().exec_driver_sql("SELECT 1 FROM government_notices UNION ALL SELECT 1 FROM government_reviews LIMIT 1").first():
        raise RuntimeError("Preserve recruitment records before downgrading.")
    change_jobs(False)
    op.drop_table('government_notices')
    with op.batch_alter_table('government_reviews', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_government_reviews_stage'))
        batch_op.drop_index(batch_op.f('ix_government_reviews_source_id'))

    op.drop_table('government_reviews')

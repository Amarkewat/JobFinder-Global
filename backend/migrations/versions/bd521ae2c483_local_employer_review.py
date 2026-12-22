"""local_employer_review

Revision ID: bd521ae2c483
Revises: a40c826bd091
Create Date: 2026-12-21 22:11:17.183530

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'bd521ae2c483'
down_revision = 'a40c826bd091'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('employer_access',
    sa.Column('member_id', sa.Integer(), nullable=False),
    sa.Column('company_id', sa.Integer(), nullable=False),
    sa.Column('evidence', sa.String(), nullable=False),
    sa.Column('approved', sa.Boolean(), nullable=False),
    sa.Column('decision', sa.String(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['member_id'], ['members.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('member_id')
    )
    with op.batch_alter_table('employer_access', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_employer_access_company_id'), ['company_id'], unique=False)

    op.create_table('hiring_drafts',
    sa.Column('access_id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('apply_url', sa.String(), nullable=False),
    sa.Column('closing', sa.Date(), nullable=False),
    sa.Column('event', sa.DateTime(), nullable=True),
    sa.Column('venue', sa.String(), nullable=False),
    sa.Column('job_id', sa.Integer(), nullable=True),
    sa.Column('featured', sa.Boolean(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['access_id'], ['employer_access.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['job_id'], ['jobs.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('apply_url'),
    sa.UniqueConstraint('job_id')
    )
    with op.batch_alter_table('hiring_drafts', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_hiring_drafts_access_id'), ['access_id'], unique=False)

    op.create_table('expressions_of_interest',
    sa.Column('draft_id', sa.Integer(), nullable=False),
    sa.Column('member_id', sa.Integer(), nullable=False),
    sa.Column('introduction', sa.Text(), nullable=False),
    sa.Column('stage', sa.String(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['draft_id'], ['hiring_drafts.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['member_id'], ['members.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('draft_id', 'member_id')
    )
    with op.batch_alter_table('expressions_of_interest', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_expressions_of_interest_member_id'), ['member_id'], unique=False)



def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('expressions_of_interest', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_expressions_of_interest_member_id'))

    op.drop_table('expressions_of_interest')
    with op.batch_alter_table('hiring_drafts', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_hiring_drafts_access_id'))

    op.drop_table('hiring_drafts')
    with op.batch_alter_table('employer_access', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_employer_access_company_id'))

    op.drop_table('employer_access')

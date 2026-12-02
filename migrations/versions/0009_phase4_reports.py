"""B4-8: persist generated case and statistical reports."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0009_phase4_reports"
down_revision = "0008_phase4_assessments"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "phase4_reports",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "run_id",
            sa.Uuid(),
            sa.ForeignKey("target_runs.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index("ix_phase4_reports_run_id", "phase4_reports", ["run_id"])


def downgrade():
    op.drop_table("phase4_reports")

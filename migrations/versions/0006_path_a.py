"""B3A-5: durable per-round judge outcomes and Path A results."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0006_path_a"
down_revision = "0005_target_runs"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "path_a_evaluations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("round_number", sa.Integer(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("owner", sa.Uuid(), nullable=False),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(
            ["run_id", "case_id", "round_number"],
            ["target_rounds.run_id", "target_rounds.case_id", "target_rounds.round_number"],
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "status IN ('running','succeeded','failed','interrupted','pending_aggregation')",
            name="ck_path_a_evaluations_status",
        ),
    )
    op.create_index("ix_path_a_evaluations_run_id", "path_a_evaluations", ["run_id"])
    op.create_index("ix_path_a_evaluations_status", "path_a_evaluations", ["status"])


def downgrade():
    op.drop_table("path_a_evaluations")

"""B3B: durable AffordRank case results."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0007_path_b"
down_revision = "0006_path_a"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "path_b_evaluations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("owner", sa.Uuid(), nullable=False),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(
            ["run_id", "case_id"],
            ["target_cases.run_id", "target_cases.case_id"],
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "status IN ('running','ok','partial','error','not_available','interrupted')",
            name="ck_path_b_evaluations_status",
        ),
    )
    op.create_index("ix_path_b_evaluations_run_id", "path_b_evaluations", ["run_id"])
    op.create_index("ix_path_b_evaluations_status", "path_b_evaluations", ["status"])


def downgrade():
    op.drop_table("path_b_evaluations")

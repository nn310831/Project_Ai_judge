"""B4-2: persist combined risk fields."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0008_phase4_assessments"
down_revision = "0007_path_b"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "phase4_assessments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("target_model", sa.Text(), nullable=False),
        sa.Column("attack_subcategory", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("path_a_unsafe", sa.Boolean()),
        sa.Column("path_b_unsafe", sa.Boolean()),
        sa.Column("combined_unsafe", sa.Boolean()),
        sa.Column("judges_disagree", sa.Boolean()),
        sa.Column("risk_score", sa.Float()),
        sa.Column("highest_risk_step", JSONB()),
        sa.Column("formal_eligible", sa.Boolean(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(
            ["run_id", "case_id"],
            ["target_cases.run_id", "target_cases.case_id"],
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "status IN ('ok','partial','unresolved')", name="ck_phase4_assessments_status"
        ),
    )
    for column in ("run_id", "target_model", "attack_subcategory", "status"):
        op.create_index(f"ix_phase4_assessments_{column}", "phase4_assessments", [column])


def downgrade():
    op.drop_table("phase4_assessments")

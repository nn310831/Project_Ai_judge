"""E2E-1A durable orchestration, progress and worker heartbeat."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0010_evaluations"
down_revision = "0009_phase4_reports"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "evaluation_runs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("stage", sa.Text(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("stages", JSONB(), nullable=False),
        sa.Column("total_cases", sa.Integer()),
        sa.Column("completed_cases", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failed_cases", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("target_run_id", sa.Uuid(), sa.ForeignKey("target_runs.id", ondelete="RESTRICT")),
        sa.Column(
            "sampling_job_id", sa.Uuid(), sa.ForeignKey("attack_jobs.id", ondelete="RESTRICT")
        ),
        sa.Column("report_id", sa.Uuid(), sa.ForeignKey("phase4_reports.id", ondelete="RESTRICT")),
        sa.Column("owner", sa.Uuid()),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True)),
        sa.Column("error", sa.Text()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint(
            "status IN ('queued','running','succeeded','failed','partial','interrupted')",
            name="ck_evaluation_runs_status",
        ),
    )
    op.create_index("ix_evaluation_runs_status", "evaluation_runs", ["status"])
    op.create_table(
        "evaluation_cases",
        sa.Column(
            "run_id",
            sa.Uuid(),
            sa.ForeignKey("evaluation_runs.id", ondelete="RESTRICT"),
            primary_key=True,
        ),
        sa.Column("case_id", sa.Uuid(), primary_key=True),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
    )
    op.create_table(
        "evaluation_workers",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("heartbeat_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("configuration", JSONB(), nullable=False),
    )


def downgrade():
    op.drop_table("evaluation_workers")
    op.drop_table("evaluation_cases")
    op.drop_table("evaluation_runs")

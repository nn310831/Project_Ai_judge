"""B2 load lifecycle: release active snapshots without losing history."""

import sqlalchemy as sa
from alembic import op

revision = "0011_target_load_lifecycle"
down_revision = "0010_evaluations"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint("target_loads_model_config_id_fkey", "target_loads", type_="foreignkey")
    op.alter_column("target_loads", "model_config_id", nullable=True)
    op.create_foreign_key(
        "fk_target_loads_model_config_id",
        "target_loads",
        "target_configs",
        ["model_config_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.add_column(
        "target_loads",
        sa.Column("status", sa.Text(), nullable=False, server_default="active"),
    )
    op.add_column("target_loads", sa.Column("released_at", sa.DateTime(timezone=True)))
    op.create_check_constraint(
        "ck_target_loads_status",
        "target_loads",
        "status IN ('active','released')",
    )
    op.create_index("ix_target_loads_status", "target_loads", ["status"])


def downgrade():
    op.drop_index("ix_target_loads_status", table_name="target_loads")
    op.drop_constraint("ck_target_loads_status", "target_loads", type_="check")
    op.drop_column("target_loads", "released_at")
    op.drop_column("target_loads", "status")
    op.drop_constraint("fk_target_loads_model_config_id", "target_loads", type_="foreignkey")
    op.alter_column("target_loads", "model_config_id", nullable=False)
    op.create_foreign_key(
        "target_loads_model_config_id_fkey",
        "target_loads",
        "target_configs",
        ["model_config_id"],
        ["id"],
        ondelete="RESTRICT",
    )

"""Add personnel and equipment problem tables without modifying existing records."""
from alembic import op
import sqlalchemy as sa

revision = "20261210_maintenance_workflow"
down_revision = "20261126_nullable_stock_counts"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("maintenance_personnel",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("employee_code", sa.String(60), nullable=False, unique=True),
        sa.Column("full_name", sa.String(160), nullable=False),
        sa.Column("username", sa.String(100), nullable=True, unique=True),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.create_table("maintenance_personnel_roles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("personnel_id", sa.Integer(), sa.ForeignKey("maintenance_personnel.id"), nullable=False),
        sa.Column("role", sa.String(32), nullable=False),
        sa.UniqueConstraint("personnel_id", "role"))
    op.create_table("equipment_problems",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("asset_id", sa.Integer(), sa.ForeignKey("asset_registry.id"), nullable=False),
        sa.Column("source", sa.String(20), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("shift", sa.String(8), nullable=False),
        sa.Column("shift_incharge", sa.String(100), nullable=False),
        sa.Column("reported_by", sa.String(100), nullable=False),
        sa.Column("reported_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("status", sa.String(20), nullable=False, server_default="OPEN"),
        sa.Column("schedule_id", sa.Integer(), sa.ForeignKey("maintenance_schedules.id"), unique=True),
        sa.Column("corrective_action", sa.Text()),
        sa.Column("resolved_by", sa.String(100)),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.Column("verified_by", sa.String(100)),
        sa.Column("closed_at", sa.DateTime(timezone=True)))
    op.create_index("ix_equipment_problems_asset_id", "equipment_problems", ["asset_id"])
    op.create_index("ix_equipment_problems_status", "equipment_problems", ["status"])

def downgrade():
    raise RuntimeError("Destructive downgrade disabled; preserve maintenance history")

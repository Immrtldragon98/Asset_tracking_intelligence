from alembic import op
import sqlalchemy as sa
revision = "20261210_llf_inspections"
down_revision = "20261210_breakdown_metrics"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("llf_inspections",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("asset_id",sa.Integer(),sa.ForeignKey("asset_registry.id"),nullable=False),
        sa.Column("shift_date",sa.Date(),nullable=False),
        sa.Column("shift",sa.String(8),nullable=False),
        sa.Column("condition",sa.String(20),nullable=False),
        sa.Column("notes",sa.Text(),nullable=False),
        sa.Column("inspected_by",sa.String(100),nullable=False),
        sa.Column("shift_incharge",sa.String(100),nullable=False),
        sa.Column("inspected_at",sa.DateTime(timezone=True),nullable=False),
        sa.Column("problem_id",sa.Integer(),sa.ForeignKey("equipment_problems.id"),nullable=True),
        sa.UniqueConstraint("asset_id","shift_date","shift",name="uq_llf_asset_shift"),
        sa.CheckConstraint("condition IN ('NORMAL','ABNORMAL')",name="ck_llf_condition"),
        sa.CheckConstraint("(condition = 'NORMAL' AND problem_id IS NULL) OR (condition = 'ABNORMAL' AND problem_id IS NOT NULL)",name="ck_llf_problem"))
def downgrade():
    raise RuntimeError("Preserve inspection history")

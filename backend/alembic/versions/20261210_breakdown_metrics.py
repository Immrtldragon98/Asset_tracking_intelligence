"""Add breakdown metrics without rewriting historical data."""
from alembic import op
import sqlalchemy as sa

revision = "20261210_breakdown_metrics"
down_revision = "20261210_maintenance_workflow"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("equipment_problems", sa.Column("downtime_minutes", sa.Integer(), nullable=True))
    op.add_column("equipment_problems", sa.Column("production_loss_tonnes", sa.Float(), nullable=True))
    op.create_check_constraint("ck_problem_downtime_nonnegative", "equipment_problems", "downtime_minutes >= 0")
    op.create_check_constraint("ck_problem_loss_nonnegative", "equipment_problems", "production_loss_tonnes >= 0")

def downgrade():
    raise RuntimeError("Destructive downgrade disabled; preserve breakdown metrics")

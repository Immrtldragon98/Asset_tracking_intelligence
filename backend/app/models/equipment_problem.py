from sqlalchemy import Column, DateTime, ForeignKey, Float, Integer, String, Text, func
from app.database.session import Base

class EquipmentProblem(Base):
    __tablename__ = "equipment_problems"
    id = Column(Integer, primary_key=True)
    asset_id = Column(Integer, ForeignKey("asset_registry.id"), nullable=False, index=True)
    source = Column(String(20), nullable=False)
    description = Column(Text, nullable=False)
    shift = Column(String(8), nullable=False)
    shift_incharge = Column(String(100), nullable=False)
    reported_by = Column(String(100), nullable=False)
    reported_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    status = Column(String(20), nullable=False, default="OPEN", index=True)
    schedule_id = Column(Integer, ForeignKey("maintenance_schedules.id"), nullable=True, unique=True)
    corrective_action = Column(Text)
    resolved_by = Column(String(100))
    resolved_at = Column(DateTime(timezone=True))
    verified_by = Column(String(100))
    closed_at = Column(DateTime(timezone=True))

    downtime_minutes = Column(Integer)
    production_loss_tonnes = Column(Float)

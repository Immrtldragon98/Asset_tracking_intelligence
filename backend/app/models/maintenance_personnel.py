from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, UniqueConstraint
from app.database.session import Base

class MaintenancePersonnel(Base):
    __tablename__ = "maintenance_personnel"
    id = Column(Integer, primary_key=True)
    employee_code = Column(String(60), nullable=False, unique=True)
    full_name = Column(String(160), nullable=False)
    username = Column(String(100), nullable=True, unique=True)
    active = Column(Boolean, nullable=False, default=True)

class MaintenancePersonnelRole(Base):
    __tablename__ = "maintenance_personnel_roles"
    __table_args__ = (UniqueConstraint("personnel_id", "role"),)
    id = Column(Integer, primary_key=True)
    personnel_id = Column(Integer, ForeignKey("maintenance_personnel.id"), nullable=False)
    role = Column(String(32), nullable=False)

from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, AwareDatetime, field_validator
from sqlalchemy.orm import Session
from app.auth.dependencies import require_operator, get_current_user
from app.api.routes.maintenance_personnel import authorize
from app.models.maintenance_personnel import MaintenancePersonnel, MaintenancePersonnelRole
from app.services.shift_clock import shift_windows
from app.database.session import get_db
from app.models.asset_registry import AssetRegistry
from app.models.equipment_problem import EquipmentProblem
from app.models.maintenance_schedule import MaintenanceSchedule
from app.models.user import User

router = APIRouter()

class ProblemInput(BaseModel):
    asset_id: int
    source: Literal["BREAKDOWN", "LLF", "OBSERVATION"]
    description: str = Field(min_length=1, max_length=4000)
    shift: Literal["A", "B", "C", "G"]
    shift_incharge: str = Field(min_length=1, max_length=100)

    @field_validator("description", "shift_incharge")
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError("Required")
        return value.strip()

class PlanInput(BaseModel):
    start_at: AwareDatetime
    end_at: AwareDatetime
    assigned_to: str = Field(min_length=1, max_length=100)
    work_scope: str = Field(min_length=1, max_length=4000)

class ResolutionInput(BaseModel):
    corrective_action: str = Field(min_length=1, max_length=4000)
    resolved_by: str = Field(min_length=1, max_length=100)
    resolved_at: AwareDatetime
    downtime_minutes: int | None = Field(default=None, ge=0, le=2147483647)
    production_loss_tonnes: float | None = Field(default=None, ge=0, allow_inf_nan=False)

    @field_validator("corrective_action", "resolved_by")
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError("Required")
        return value.strip()

def locked_problem(db, problem_id):
    row = db.query(EquipmentProblem).filter_by(id=problem_id).with_for_update().first()
    if not row:
        raise HTTPException(404, "Problem not found")
    if row.status == "CLOSED":
        raise HTTPException(409, "Closed problem is immutable")
    return row

def output(row):
    return {c.name: getattr(row, c.name) for c in row.__table__.columns}

@router.get("")
def list_problems(asset_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(EquipmentProblem)
    if asset_id is not None:
        q = q.filter_by(asset_id=asset_id)
    return [output(row) for row in q.order_by(EquipmentProblem.id.desc()).all()]

@router.post("", status_code=201)
def report(payload: ProblemInput, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    authorize(db, user, {"SUPERVISOR", "SHIFT_INCHARGE"})
    person = db.query(MaintenancePersonnel).filter_by(username=payload.shift_incharge, active=True).first()
    if not person or not db.query(MaintenancePersonnelRole).filter_by(personnel_id=person.id, role="SHIFT_INCHARGE").first():
        raise HTTPException(422, "Select a registered shift in-charge")
    if payload.shift not in {w["shift"] for w in shift_windows(datetime.now(timezone.utc))}:
        raise HTTPException(422, "Selected shift is not currently active")
    if not db.get(AssetRegistry, payload.asset_id):
        raise HTTPException(404, "Equipment not found")
    row = EquipmentProblem(**payload.model_dump(), reported_by=user.username)
    db.add(row)
    db.commit()
    db.refresh(row)
    return output(row)

@router.post("/{problem_id}/schedule")
def schedule(problem_id: int, payload: PlanInput, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    authorize(db, user, {"MAINTENANCE_ENGINEER"}, admin=True)
    if not db.query(MaintenancePersonnel).filter_by(employee_code=payload.assigned_to.strip(), active=True).first():
        raise HTTPException(422, "Select a registered assignee employee code")
    row = locked_problem(db, problem_id)
    if row.status != "OPEN" or row.schedule_id:
        raise HTTPException(409, "Problem already scheduled")
    if payload.end_at <= payload.start_at or not payload.assigned_to.strip() or not payload.work_scope.strip():
        raise HTTPException(422, "Valid time window, assignee and scope required")
    asset = db.get(AssetRegistry, row.asset_id)
    work = MaintenanceSchedule(title=f"Problem #{row.id}", module_code=asset.module_code,
        line_name=asset.location, equipment=asset.asset_code, schedule_type="CORRECTIVE",
        start_at=payload.start_at, end_at=payload.end_at, assigned_to=payload.assigned_to.strip(),
        work_scope=payload.work_scope.strip(), status="PLANNED", created_by=user.username)
    db.add(work)
    db.flush()
    row.schedule_id = work.id
    row.status = "SCHEDULED"
    db.commit()
    db.refresh(row)
    return output(row)

@router.post("/{problem_id}/resolve")
def resolve(problem_id: int, payload: ResolutionInput, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    authorize(db, user, {"SUPERVISOR", "SHIFT_INCHARGE", "MAINTENANCE_ENGINEER"})
    if not db.query(MaintenancePersonnel).filter_by(employee_code=payload.resolved_by, active=True).first():
        raise HTTPException(422, "Select a registered resolver employee code")
    row = locked_problem(db, problem_id)
    if row.status not in {"OPEN", "SCHEDULED"}:
        raise HTTPException(409, "Problem already resolved")
    if payload.resolved_at > datetime.now(timezone.utc):
        raise HTTPException(422, "Resolution cannot be in the future")
    if row.source == "BREAKDOWN":
        if payload.downtime_minutes is None or payload.production_loss_tonnes is None:
            raise HTTPException(422, "Breakdown downtime and production loss required")
        row.downtime_minutes = payload.downtime_minutes
        row.production_loss_tonnes = payload.production_loss_tonnes
    elif payload.downtime_minutes is not None or payload.production_loss_tonnes is not None:
        raise HTTPException(422, "Metrics apply only to breakdowns")
    if not row.schedule_id:
        if row.source != "BREAKDOWN":
            raise HTTPException(409, "Schedule maintenance first")
        asset = db.get(AssetRegistry, row.asset_id)
        work = MaintenanceSchedule(title=f"Breakdown #{row.id}", module_code=asset.module_code,
            line_name=asset.location, equipment=asset.asset_code, schedule_type="CORRECTIVE",
            start_at=payload.resolved_at, end_at=payload.resolved_at, assigned_to=payload.resolved_by,
            work_scope=payload.corrective_action, status="COMPLETED", created_by=user.username)
        db.add(work)
        db.flush()
        row.schedule_id = work.id
    else:
        work = db.query(MaintenanceSchedule).filter_by(id=row.schedule_id).with_for_update().first()
        if not work or work.status == "CANCELLED":
            raise HTTPException(409, "Valid maintenance schedule required")
        work.status = "COMPLETED"
    row.corrective_action = payload.corrective_action
    row.resolved_by = payload.resolved_by
    row.resolved_at = payload.resolved_at
    row.status = "RESOLVED"
    db.commit()
    db.refresh(row)
    return output(row)

@router.post("/{problem_id}/close")
def close(problem_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # Authorize before looking up the problem to avoid disclosing record existence/status.
    authorize(db, user, {"SHIFT_INCHARGE", "MAINTENANCE_ENGINEER"})
    row = locked_problem(db, problem_id)
    work = db.query(MaintenanceSchedule).filter_by(id=row.schedule_id).with_for_update().first() if row.schedule_id else None
    if row.status != "RESOLVED" or not work or work.status != "COMPLETED" or not row.corrective_action or not row.resolved_by or not row.resolved_at:
        raise HTTPException(409, "Completed maintenance and resolution evidence required")
    row.verified_by = user.username
    row.closed_at = datetime.now(timezone.utc)
    row.status = "CLOSED"
    db.commit()
    db.refresh(row)
    return output(row)

from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.auth.dependencies import get_current_user
from app.api.routes.maintenance_personnel import authorize
from app.models.asset_registry import AssetRegistry
from app.models.maintenance_personnel import MaintenancePersonnel, MaintenancePersonnelRole
from app.services.shift_clock import shift_windows

router = APIRouter()

class Inspection(BaseModel):
    asset_id: int
    shift: Literal["A","B","C","G"]
    condition: Literal["NORMAL","ABNORMAL"]
    notes: str = Field(max_length=4000)
    shift_incharge: str = Field(min_length=1,max_length=100)

@router.get("")
def inspections(db: Session = Depends(get_db), user=Depends(get_current_user)):
    windows = shift_windows(datetime.now(timezone.utc))
    rows = []
    for w in windows:
        rows.extend(dict(r) for r in db.execute(text("SELECT * FROM llf_inspections WHERE shift=:shift AND shift_date=CAST(:day AS date)"),{"shift":w["shift"],"day":w["shift_date"]}).mappings())
    active_ids = {a[0] for a in db.query(AssetRegistry.id).filter(AssetRegistry.status == "ACTIVE").all()}
    compliance = []
    for w in windows:
        completed = {r["asset_id"] for r in rows if r["shift"] == w["shift"] and str(r["shift_date"]) == w["shift_date"]} & active_ids
        compliance.append({"shift": w["shift"], "shift_date": w["shift_date"], "required": len(active_ids), "completed": len(completed), "remaining": len(active_ids - completed)})
    return {"windows":windows,"inspections":rows,"compliance":compliance}

@router.get("/handover")
def handover(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return [dict(r) for r in db.execute(text("SELECT * FROM equipment_problems WHERE status <> 'CLOSED' ORDER BY reported_at")).mappings()]

@router.post("",status_code=201)
def submit(p: Inspection, db: Session = Depends(get_db), user=Depends(get_current_user)):
    authorize(db,user,{"SUPERVISOR","SHIFT_INCHARGE"})
    now=datetime.now(timezone.utc)
    window=next((w for w in shift_windows(now) if w["shift"]==p.shift),None)
    if not window: raise HTTPException(422,"Shift not active")
    asset=db.get(AssetRegistry,p.asset_id)
    if not asset: raise HTTPException(404,"Equipment not found")
    if asset.status != "ACTIVE": raise HTTPException(422,"Equipment is not active")
    person=db.query(MaintenancePersonnel).filter_by(username=p.shift_incharge,active=True).first()
    if not person or not db.query(MaintenancePersonnelRole).filter_by(personnel_id=person.id,role="SHIFT_INCHARGE").first():
        raise HTTPException(422,"Registered shift in-charge required")
    if p.condition=="ABNORMAL" and not p.notes.strip(): raise HTTPException(422,"Describe abnormality")
    params={**p.model_dump(),"day":window["shift_date"],"inspected_by":user.username,"now":now}
    try:
        # Reserve unique shift record and create abnormality in the same transaction.
        problem_id=None
        if p.condition=="ABNORMAL":
            problem_id=db.execute(text("INSERT INTO equipment_problems (asset_id,source,description,shift,shift_incharge,reported_by,reported_at,status) VALUES (:asset_id,'LLF',:notes,:shift,:shift_incharge,:inspected_by,:now,'OPEN') RETURNING id"),params).scalar_one()
        row=db.execute(text("INSERT INTO llf_inspections (asset_id,shift_date,shift,condition,notes,inspected_by,shift_incharge,inspected_at,problem_id) VALUES (:asset_id,CAST(:day AS date),:shift,:condition,:notes,:inspected_by,:shift_incharge,:now,:problem_id) RETURNING *"),{**params,"problem_id":problem_id}).mappings().one()
        result=dict(row)
        db.commit()
        return result
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,"Inspection already exists or violates integrity constraints")

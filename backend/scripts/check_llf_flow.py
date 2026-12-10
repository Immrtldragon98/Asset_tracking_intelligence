from types import SimpleNamespace
from uuid import uuid4
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session
import app.models
from app.database.session import engine
from app.models.asset_registry import AssetRegistry
from app.models.maintenance_personnel import MaintenancePersonnel, MaintenancePersonnelRole
from app.api.routes.llf import Inspection, submit, inspections, handover
from app.services.shift_clock import shift_windows

def reject(code, fn):
    try: fn()
    except HTTPException as e:
        assert e.status_code == code, e.detail
    else: raise AssertionError("Expected rejection")

with Session(engine) as db:
    tag="ci-"+uuid4().hex
    person=MaintenancePersonnel(employee_code=tag,full_name="CI inspector",username=tag,active=True)
    assets=[AssetRegistry(asset_code=tag+str(i),name="CI asset",asset_type="MOTOR",module_code="MIR") for i in range(2)]
    db.add_all([person,*assets]);db.flush()
    db.add(MaintenancePersonnelRole(personnel_id=person.id,role="SHIFT_INCHARGE"))
    db.commit()
    user=SimpleNamespace(username=tag,role_id=2)
    shift=shift_windows(datetime.now(timezone.utc))[0]["shift"]
    normal=Inspection(asset_id=assets[0].id,shift=shift,condition="NORMAL",notes="",shift_incharge=tag)
    abnormal=Inspection(asset_id=assets[1].id,shift=shift,condition="ABNORMAL",notes="Leakage",shift_incharge=tag)
    reject(403,lambda:submit(normal,db,SimpleNamespace(username="unregistered",role_id=1)))
    assert submit(normal,db,user)["problem_id"] is None
    linked=submit(abnormal,db,user)["problem_id"]
    assert linked
    reject(409,lambda:submit(abnormal,db,user))
    assert db.execute(text("SELECT count(*) FROM equipment_problems WHERE asset_id=:id"),{"id":assets[1].id}).scalar_one()==1
    assert linked in {r["id"] for r in handover(db,user)}
    assert {assets[0].id,assets[1].id} <= {r["asset_id"] for r in inspections(db,user)["inspections"]}
print("LLF transaction and role checks passed")

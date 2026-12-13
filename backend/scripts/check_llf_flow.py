from types import SimpleNamespace
from uuid import uuid4
from datetime import datetime, timezone
from unittest.mock import patch
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session
import app.models
from app.database.session import engine
from app.models.asset_registry import AssetRegistry
from app.models.maintenance_personnel import MaintenancePersonnel, MaintenancePersonnelRole
from app.api.routes.llf import Inspection, submit, inspections, handover
from app.api.routes.equipment_problems import close
from app.services.shift_clock import shift_windows, IST

def check_boundaries():
    cases = [(5,59,{"C"}),(6,0,{"A"}),(8,59,{"A"}),(9,0,{"A","G"}),(13,59,{"A","G"}),(14,0,{"B","G"}),(17,59,{"B","G"}),(18,0,{"B"}),(21,59,{"B"}),(22,0,{"C"}),(0,0,{"C"})]
    for hour, minute, expected in cases:
        at = datetime(2026,12,12,hour,minute,tzinfo=IST)
        windows = shift_windows(at.astimezone(timezone.utc))
        assert {w["shift"] for w in windows} == expected, (at, windows)
        for w in windows:
            assert w["start_at"] <= at < w["end_at"]
            assert w["shift_date"] == ("2026-12-11" if hour < 6 else "2026-12-12")

check_boundaries()

def reject(code, fn):
    try: fn()
    except HTTPException as e:
        assert e.status_code == code, e.detail
    else: raise AssertionError("Expected rejection")

# Unauthorized callers must not learn whether a problem ID exists or is closed.
class EmptyQuery:
    def filter_by(self, **kwargs): return self
    def first(self): return None
class EmptyDB:
    def query(self, model): return EmptyQuery()
reject(403, lambda: close(-1, EmptyDB(), SimpleNamespace(username="unregistered", role_id=2)))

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
    for role in ("SUPERVISOR","MAINTENANCE_ENGINEER","TECHNICIAN"):
        username = tag + "-" + role
        p = MaintenancePersonnel(employee_code=username,full_name=role,username=username,active=True)
        db.add(p); db.flush()
        db.add(MaintenancePersonnelRole(personnel_id=p.id,role=role))
        db.commit()
        actor = SimpleNamespace(username=username,role_id=2)
        if role == "SUPERVISOR":
            # A nonexistent asset is reached only after authorization succeeds.
            reject(404,lambda:submit(normal.model_copy(update={"asset_id":-1}),db,actor))
        else:
            reject(403,lambda:submit(normal,db,actor))
    assert submit(normal,db,user)["problem_id"] is None
    linked=submit(abnormal,db,user)["problem_id"]
    assert linked
    before = db.execute(text("SELECT * FROM llf_inspections WHERE asset_id=:id"),{"id":assets[1].id}).mappings().all()
    reject(409,lambda:submit(abnormal,db,user))
    after = db.execute(text("SELECT * FROM llf_inspections WHERE asset_id=:id"),{"id":assets[1].id}).mappings().all()
    assert before == after and len(after) == 1
    assert after[0]["problem_id"] == linked
    assert db.execute(text("SELECT count(*) FROM equipment_problems WHERE asset_id=:id"),{"id":assets[1].id}).scalar_one()==1
    assert linked in {r["id"] for r in handover(db,user)}
    # Advance to the next non-overlapping production shift without changing plant data.
    from datetime import timedelta
    current = next(w for w in shift_windows(datetime.now(timezone.utc)) if w["shift"] == shift)
    later = current["end_at"] + timedelta(minutes=1)
    with patch("app.api.routes.llf.datetime") as clock:
        clock.now.return_value = later
        next_view = inspections(db,user)
        assert shift not in {w["shift"] for w in next_view["windows"]}
        assert linked in {r["id"] for r in handover(db,user)}
        assert not any(r["problem_id"] == linked for r in next_view["inspections"])
    inactive = AssetRegistry(asset_code=tag+"inactive",name="CI inactive",asset_type="MOTOR",module_code="MIR",status="INACTIVE")
    db.add(inactive)
    db.commit()
    reject(422,lambda:submit(normal.model_copy(update={"asset_id":inactive.id}),db,user))
    active_ids = {a[0] for a in db.query(AssetRegistry.id).filter(AssetRegistry.status=="ACTIVE").all()}
    view = inspections(db,user)
    for w in view["windows"]:
        completed = {r["asset_id"] for r in view["inspections"] if r["shift"]==w["shift"] and str(r["shift_date"])==w["shift_date"]} & active_ids
        assert {"shift":w["shift"],"shift_date":w["shift_date"],"required":len(active_ids),"completed":len(completed),"remaining":len(active_ids-completed)} in view["compliance"]
        if w["shift"] == shift:
            assert {assets[0].id,assets[1].id} <= completed
    assert inactive.id not in active_ids
    assert {assets[0].id,assets[1].id} <= {r["asset_id"] for r in inspections(db,user)["inspections"]}
print("LLF transaction and role checks passed")

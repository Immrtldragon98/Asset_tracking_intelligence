from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.auth.dependencies import get_current_user, require_admin
from app.database.session import get_db
from app.models.user import User
from app.models.maintenance_personnel import MaintenancePersonnel, MaintenancePersonnelRole

router = APIRouter()
Role = Literal["SUPERVISOR", "SHIFT_INCHARGE", "MAINTENANCE_ENGINEER", "TECHNICIAN"]

class PersonnelInput(BaseModel):
    employee_code: str = Field(min_length=1,max_length=60)
    full_name: str = Field(min_length=1,max_length=160)
    username: str | None = Field(default=None,max_length=100)
    roles: list[Role] = Field(default_factory=list)

    @field_validator("employee_code","full_name","username")
    @classmethod
    def clean(cls,v):
        if v is None: return v
        if not v.strip(): raise ValueError("Blank value")
        return v.strip()

def roles_for(db, person):
    return [r.role for r in db.query(MaintenancePersonnelRole).filter_by(personnel_id=person.id).all()]

def authorize(db, user, allowed, admin=False):
    if admin and user.role_id == 1: return
    person = db.query(MaintenancePersonnel).filter_by(username=user.username,active=True).first()
    if not person or not set(roles_for(db,person)).intersection(allowed):
        raise HTTPException(403,"Required operational role not assigned")

def serialize(db,p):
    return {"id":p.id,"employee_code":p.employee_code,"full_name":p.full_name,"username":p.username,"active":p.active,"roles":roles_for(db,p)}

@router.get("")
def list_personnel(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    return [serialize(db,p) for p in db.query(MaintenancePersonnel).filter_by(active=True).order_by(MaintenancePersonnel.full_name).all()]

@router.post("",status_code=201)
def create(payload:PersonnelInput,db:Session=Depends(get_db),user:User=Depends(require_admin)):
    if payload.username and not db.query(User).filter_by(username=payload.username).first():
        raise HTTPException(422,"Linked login does not exist")
    if set(payload.roles)-{"TECHNICIAN"} and not payload.username:
        raise HTTPException(422,"Privileged personnel require a linked login")
    p=MaintenancePersonnel(employee_code=payload.employee_code,full_name=payload.full_name,username=payload.username)
    try:
        db.add(p);db.flush()
        db.add_all([MaintenancePersonnelRole(personnel_id=p.id,role=r) for r in set(payload.roles)])
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,"Employee code or linked login already registered")
    return serialize(db,p)

class PersonnelUpdate(PersonnelInput):
    active: bool = True

@router.get("/admin")
def admin_list(db:Session=Depends(get_db),user:User=Depends(require_admin)):
    return [serialize(db,p) for p in db.query(MaintenancePersonnel).order_by(MaintenancePersonnel.full_name).all()]

@router.put("/{personnel_id}")
def update(personnel_id:int,payload:PersonnelUpdate,db:Session=Depends(get_db),user:User=Depends(require_admin)):
    p=db.query(MaintenancePersonnel).filter_by(id=personnel_id).with_for_update().first()
    if not p:
        raise HTTPException(404,"Employee not found")
    if payload.employee_code != p.employee_code:
        raise HTTPException(422,"Employee code is immutable to preserve maintenance history")
    if payload.username and not db.query(User).filter_by(username=payload.username).first():
        raise HTTPException(422,"Linked login does not exist")
    if set(payload.roles)-{"TECHNICIAN"} and not payload.username:
        raise HTTPException(422,"Privileged personnel require a linked login")
    try:
        p.full_name=payload.full_name
        p.username=payload.username
        p.active=payload.active
        db.query(MaintenancePersonnelRole).filter_by(personnel_id=p.id).delete()
        db.add_all([MaintenancePersonnelRole(personnel_id=p.id,role=r) for r in set(payload.roles)])
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,"Linked login already registered")
    return serialize(db,p)

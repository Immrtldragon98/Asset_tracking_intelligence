from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from datetime import date
from sqlalchemy.exc import IntegrityError
from app.auth.dependencies import require_admin
from app.models.user import User
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.asset_registry import AssetRegistry
from app.repositories.asset_catalog_repository import AssetCatalogRepository
from app.services.asset_catalog_service import AssetCatalogService

router = APIRouter()


MODULES = [
    {"code": "GENERAL", "name": "General Equipment Register", "short_name": "GENERAL", "area": "Plant-wide", "description": "Equipment and components of any type."},
    {"code": "CWIR", "name": "Casting Wheels Register", "short_name": "CWIR", "area": "Cast House", "description": "Casting, tension, press and auxiliary wheels across WRM 1–4. Life targets are planning expectations; installation dates remain pending."},
    {"code": "DSIR", "name": "Finishing Mill Intelligent Register", "short_name": "FMIR", "area": "Finishing Mill", "description": "Stand lifecycle, condition, campaign life, components and reliability."},
    {"code": "RMIR", "name": "Roughing Mill Intelligent Register", "short_name": "RMIR", "area": "Roughing Mill", "description": "Roughing mill stands and connected gearboxes, shafts, couplers, motors and drives."},
    {"code": "MIR", "name": "Motor Intelligent Register", "short_name": "MIR", "area": "Plant-wide", "description": "Motor identity, operating history, maintenance and failure intelligence."},
    {"code": "DIR", "name": "Drive Intelligent Register", "short_name": "DIR", "area": "Plant-wide", "description": "Drive identity, health, trips, maintenance and failure intelligence."},
    {"code": "SSIR", "name": "Screw Shaft Intelligent Register", "short_name": "SSIR", "area": "Plant-wide", "description": "Screw shaft lifecycle, maintenance, life and failure history."},
]


@router.get("/modules")
def get_modules():
    return MODULES


@router.get("/overview")
def get_asset_overview(db: Session = Depends(get_db)):
    total = db.query(AssetRegistry).count()
    active = db.query(AssetRegistry).filter(AssetRegistry.status == "ACTIVE").count()
    critical = db.query(AssetRegistry).filter(AssetRegistry.criticality == "HIGH").count()
    by_module = {}
    for module in MODULES:
        count = db.query(AssetRegistry).filter(AssetRegistry.module_code == module["code"]).count()
        by_module[module["code"]] = count

    return {
        "platform": "Asset Tracking Intelligence",
        "total_assets": total,
        "active_assets": active,
        "high_criticality_assets": critical,
        "module_counts": by_module,
        "relationship_model": "parent-child",
    }


@router.get("/running-config/{module_code}")
def get_running_config(module_code: str, db: Session = Depends(get_db)):
    from app.models.line import Line
    from app.services.dashboard_service import DashboardService
    code = "DSIR" if module_code.upper() == "FMIR" else module_code.upper()
    lines = {line.name: [] for line in db.query(Line).order_by(Line.id).all()}
    if code == "DSIR":
        for line in DashboardService(db).get_plant_dashboard():
            lines[line["name"]] = [p["current_stand"]["code"] for p in line["positions"] if p["current_stand"]]
        verified = True
    else:
        # Registry status alone does not establish a current installation.
        verified = False
    return {"module": code, "area": next((m["area"] for m in MODULES if m["code"] == code), None),
            "lines": lines, "total_running": sum(map(len, lines.values())) if verified else None,
            "updated_at": None, "installation_data_available": verified,
            "runtime_verified": False}


@router.get("/catalog")
def get_asset_catalog(db: Session = Depends(get_db)):
    return AssetCatalogService(AssetCatalogRepository(db)).get_catalog()


@router.get("/hierarchy")
def get_equipment_hierarchy(db: Session = Depends(get_db)):
    from app.models.line import Line
    lines = db.query(Line).order_by(Line.id).all()
    assets = db.query(AssetRegistry).order_by(AssetRegistry.id).all()
    return {"lines": [{"id": line.id, "name": line.name,
                       "asset_count": sum(a.location == line.name for a in assets)} for line in lines],
            "assets": [{"id": a.id, "parent_id": a.parent_id, "asset_code": a.asset_code,
                        "name": a.name, "asset_type": a.asset_type, "module_code": a.module_code,
                        "location": a.location, "area": a.area, "status": a.status} for a in assets],
            "total_assets": len(assets),
            "unmapped_assets": sum(a.location not in {line.name for line in lines} for a in assets)}


@router.get("/{module_code}")
def get_module_assets(module_code: str, db: Session = Depends(get_db)):
    code = "DSIR" if module_code.upper() == "FMIR" else module_code.upper()
    if code not in {m["code"] for m in MODULES}:
        return {"module": code, "assets": [], "message": "Module is defined but has no registered assets yet."}

    assets = (
        db.query(AssetRegistry)
        .filter(AssetRegistry.module_code == code)
        .order_by(AssetRegistry.asset_type, AssetRegistry.position, AssetRegistry.id)
        .all()
    )
    return {
        "module": next(m for m in MODULES if m["code"] == code),
        "assets": [
            {
                "id": a.id,
                "asset_code": a.asset_code,
                "name": a.name,
                "asset_type": a.asset_type,
                "position": a.position,
                "location": a.location,
                "notes": a.notes,
                "expected_life_months": {"PRESS_WHEEL": 6, "TENSION_WHEEL": 9, "CASTING_WHEEL": 12}.get(a.asset_type) if a.module_code == "CWIR" else None,
                "status": a.status,
                "installation_date": a.installation_date,
                "criticality": a.criticality,
                "parent_id": a.parent_id,
                "operating_hours": a.operating_hours,
                "lifetime_hours": a.lifetime_hours,
                "is_running": str(a.status).upper() in {"ACTIVE","RUNNING","INSTALLED","IN_SERVICE","OPERATIONAL","COMMISSIONED"},
            }
            for a in assets
        ],
    }


class EquipmentCreate(BaseModel):
    asset_code: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=160)
    asset_type: str = Field(min_length=1, max_length=60)
    module_code: str = Field(min_length=1, max_length=20)
    location: str = Field(min_length=1, max_length=120)
    area: str | None = Field(default=None, max_length=100)
    manufacturer: str | None = Field(default=None, max_length=120)
    model: str | None = Field(default=None, max_length=120)
    installation_date: date | None = None
    parent_id: int | None = Field(default=None, gt=0)
    notes: str | None = Field(default=None, max_length=4000)

    @field_validator("asset_code", "name", "asset_type", "module_code", "location")
    @classmethod
    def nonblank(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Must not be blank")
        return value


@router.post("/equipment", status_code=201)
def create_equipment(payload: EquipmentCreate, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    values = payload.model_dump()
    values["asset_code"] = values["asset_code"].upper()
    values["asset_type"] = values["asset_type"].upper().replace(" ", "_")
    values["module_code"] = values["module_code"].upper()
    if values["module_code"] == "FMIR": values["module_code"] = "DSIR"
    if values["module_code"] not in {m["code"] for m in MODULES}:
        raise HTTPException(422, "Select an existing register")
    if payload.parent_id:
        parent = db.get(AssetRegistry, payload.parent_id)
        if not parent:
            raise HTTPException(422, "Parent equipment does not exist")
        if parent.location != values["location"]:
            raise HTTPException(422, "Child equipment must share its parent location")
    if db.query(AssetRegistry).filter(AssetRegistry.asset_code == values["asset_code"]).first():
        raise HTTPException(409, "Equipment tag already exists")
    values["notes"] = ((values["notes"] or "") + f"\nRegistered by {admin.username}. Runtime history not yet verified.").strip()
    asset = AssetRegistry(**values, status="REGISTERED")
    db.add(asset)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Equipment tag already exists or parent changed; refresh and retry")
    db.refresh(asset)
    return {"id": asset.id, "asset_code": asset.asset_code, "name": asset.name}


class LineCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)

@router.post("/lines", status_code=201)
def create_line(payload: LineCreate, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    from app.models.line import Line
    name = payload.name.strip()
    if not name:
        raise HTTPException(422, "Location name is required")
    if db.query(Line).filter(Line.name == name).first():
        raise HTTPException(409, "Line / location already exists")
    row = Line(name=name)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Line / location already exists")
    db.refresh(row)
    return {"id":row.id,"name":row.name}


class MultiLineEquipmentCreate(BaseModel):
    equipment: EquipmentCreate
    line_ids: list[int] = Field(default_factory=list)
    all_lines: bool = False

@router.post("/equipment/bulk", status_code=201)
def create_equipment_bulk(payload: MultiLineEquipmentCreate, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    from app.models.line import Line
    if payload.all_lines == bool(payload.line_ids):
        raise HTTPException(422, "Select all lines or specific line IDs")
    if payload.equipment.parent_id is not None:
        raise HTTPException(422, "Bulk parent mapping must be specified per line")
    query = db.query(Line)
    if not payload.all_lines:
        query = query.filter(Line.id.in_(payload.line_ids))
    lines = query.order_by(Line.id).all()
    if not lines or (not payload.all_lines and len(lines) != len(set(payload.line_ids))):
        raise HTTPException(422, "Invalid line selection")
    values = payload.equipment.model_dump()
    values["module_code"] = values["module_code"].upper()
    if values["module_code"] == "FMIR":
        values["module_code"] = "DSIR"
    if values["module_code"] not in {m["code"] for m in MODULES}:
        raise HTTPException(422, "Select an existing register")
    values["asset_type"] = values["asset_type"].upper().replace(" ", "_")
    rows = []
    for line in lines:
        code = f'{values["asset_code"].upper()}-L{line.id}'
        if len(code) > 80:
            raise HTTPException(422, "Generated equipment tag exceeds 80 characters")
        row_values = {**values, "asset_code": code, "location": line.name,
                      "notes": ((values["notes"] or "") + f"\nRegistered by {admin.username}").strip()}
        rows.append(AssetRegistry(**row_values, status="REGISTERED"))
    try:
        db.add_all(rows)
        db.flush()
        result = [{"id": row.id, "asset_code": row.asset_code, "location": row.location} for row in rows]
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Duplicate equipment tag; no equipment was created")
    return {"created": len(result), "assets": result}

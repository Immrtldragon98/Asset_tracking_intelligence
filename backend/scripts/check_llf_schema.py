from sqlalchemy import inspect
from app.database.session import engine
from app.services.shift_clock import shift_windows
from datetime import datetime
from zoneinfo import ZoneInfo

schema=inspect(engine)
assert "llf_inspections" in schema.get_table_names()
assert any(set(c["column_names"])=={"asset_id","shift_date","shift"} for c in schema.get_unique_constraints("llf_inspections"))
assert {"asset_registry","equipment_problems"} <= {f["referred_table"] for f in schema.get_foreign_keys("llf_inspections")}
ist=ZoneInfo("Asia/Kolkata")
def shifts(hour):
    return {w["shift"]:w["shift_date"] for w in shift_windows(datetime(2026,12,10,hour,tzinfo=ist))}
assert shifts(5)=={"C":"2026-12-09"}
assert shifts(6)=={"A":"2026-12-10"}
assert set(shifts(10))=={"A","G"}
assert set(shifts(14))=={"B","G"}
assert shifts(22)=={"C":"2026-12-10"}
print("LLF schema and shift boundary checks passed")

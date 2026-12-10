"""Read-only verification after Alembic migration."""
from sqlalchemy import inspect
from app.database.session import engine

def main():
    inspector = inspect(engine)
    expected = {
        "maintenance_personnel": {"id","employee_code","full_name","username","active"},
        "maintenance_personnel_roles": {"id","personnel_id","role"},
        "equipment_problems": {"id","asset_id","schedule_id","status","resolved_by","verified_by"},
    }
    for table, columns in expected.items():
        if not inspector.has_table(table):
            raise RuntimeError(f"Missing table: {table}")
        missing = columns - {c["name"] for c in inspector.get_columns(table)}
        if missing:
            raise RuntimeError(f"{table}: missing {missing}")
    print("Maintenance schema verification passed")

if __name__ == "__main__":
    main()

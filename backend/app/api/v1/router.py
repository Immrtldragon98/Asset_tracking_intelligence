from fastapi import APIRouter
from app.api.routes import auth, dashboard, operations, stands, entry_guides, activity, reports, inventory, import_report, knowledge, historical, planning, intelligence, investigation, stand_events, system, pm, assets, assistant, dir as dir_routes, alerts, maintenance_schedules, reliability

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(assets.router, prefix="/assets", tags=["Asset Intelligence Core"])
api_router.include_router(dir_routes.router, prefix="/dir", tags=["Drive Intelligent Register"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["Maintenance Alerts"])
api_router.include_router(maintenance_schedules.router, prefix="/maintenance-schedules", tags=["Plant-wide Maintenance Schedule"])
api_router.include_router(reliability.router, prefix="/reliability", tags=["Reliability Intelligence"])
api_router.include_router(assistant.router, prefix="/assistant", tags=["Grok Asset Intelligence Assistant"])
api_router.include_router(operations.router, prefix="/operations", tags=["Operations"])
api_router.include_router(stands.router, prefix="/stands", tags=["Stands"])
api_router.include_router(stand_events.router, prefix="/stand-events", tags=["Stand Campaign Events"])
api_router.include_router(entry_guides.router, prefix="/entry-guides", tags=["Entry Guides"])
api_router.include_router(activity.router, prefix="/activity", tags=["Activity Logs"])
api_router.include_router(reports.router, prefix="/reports", tags=["Reports"])
api_router.include_router(inventory.router, prefix="/inventory", tags=["Spare Life"])
api_router.include_router(import_report.router, prefix="/import-report", tags=["Import Report"])
api_router.include_router(knowledge.router, prefix="/knowledge", tags=["Knowledge / RAG"])
api_router.include_router(historical.router, prefix="/historical", tags=["Historical Reliability"])
api_router.include_router(planning.router, prefix="/planning", tags=["Planning"])
api_router.include_router(intelligence.router, prefix="/intelligence", tags=["Campaign Intelligence"])
api_router.include_router(investigation.router, prefix="/investigation", tags=["Stand Life Investigation"])
api_router.include_router(system.router, prefix="/system", tags=["System Status"])
api_router.include_router(pm.router, prefix="/pm", tags=["PM Schedule"])

from app.api.routes import equipment_problems
api_router.include_router(equipment_problems.router, prefix="/equipment-problems", tags=["Equipment Problems"])

from app.api.routes import maintenance_personnel
api_router.include_router(maintenance_personnel.router, prefix="/maintenance-personnel", tags=["Maintenance Personnel"])

from app.api.routes import llf
api_router.include_router(llf.router, prefix="/llf", tags=["Shift LLF"])

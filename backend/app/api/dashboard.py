from app.api import api_bp
from app.api.responses import success
from app.services.dashboard_service import DashboardService


@api_bp.get("/dashboard")
def obter_dashboard():
    return success(DashboardService().obter_indicadores())

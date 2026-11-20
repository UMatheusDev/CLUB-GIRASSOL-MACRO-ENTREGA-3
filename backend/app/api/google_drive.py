from flask import current_app

from app.api import api_bp
from app.api.responses import success


@api_bp.get("/google-drive/status")
def status_google_drive():
    return success(current_app.extensions["drive_sync"].status())


@api_bp.post("/google-drive/sync")
def sincronizar_google_drive():
    resultado = current_app.extensions["drive_sync"].iniciar()
    return success(resultado, 202)

from flask import request

from app.api import api_bp
from app.api.responses import success
from app.services.backup_service import BackupService
from app.utils.errors import ValidationError


@api_bp.get("/backups")
def listar_backups():
    return success(BackupService().listar())


@api_bp.post("/backups")
def criar_backup():
    return success(BackupService().criar_backup(), 201)


@api_bp.post("/backups/restore")
def restaurar_backup():
    arquivo = request.files.get("arquivo")
    if arquivo is None:
        raise ValidationError("Envie o arquivo .db no campo 'arquivo'.")
    return success(BackupService().restaurar(arquivo))

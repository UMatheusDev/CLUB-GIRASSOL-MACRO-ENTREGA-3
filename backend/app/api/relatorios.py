from flask import request

from app.api import api_bp
from app.api.responses import success
from app.services.relatorio_service import RelatorioService


@api_bp.get("/relatorios")
def gerar_relatorio():
    relatorio = RelatorioService().gerar(
        data_inicio=request.args.get("data_inicio"),
        data_fim=request.args.get("data_fim"),
    )
    return success(relatorio)

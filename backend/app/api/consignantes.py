from flask import request

from app.api import api_bp
from app.api.helpers import get_json_body
from app.api.responses import success
from app.services.consignante_service import ConsignanteService


@api_bp.post("/consignantes")
def criar_consignante():
    consignante = ConsignanteService().criar(get_json_body())
    return success(consignante.to_dict(), 201)


@api_bp.get("/consignantes")
def listar_consignantes():
    consignantes = ConsignanteService().listar(request.args.get("search"))
    return success([consignante.to_dict() for consignante in consignantes])


@api_bp.get("/consignantes/<int:consignante_id>")
def obter_consignante(consignante_id: int):
    consignante = ConsignanteService().obter(consignante_id)
    return success(consignante.to_dict())


@api_bp.put("/consignantes/<int:consignante_id>")
def atualizar_consignante(consignante_id: int):
    consignante = ConsignanteService().atualizar(consignante_id, get_json_body())
    return success(consignante.to_dict())


@api_bp.delete("/consignantes/<int:consignante_id>")
def excluir_consignante(consignante_id: int):
    ConsignanteService().excluir(consignante_id)
    return success(None)

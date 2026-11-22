from flask import request

from app.api import api_bp
from app.api.helpers import get_json_body
from app.api.responses import success
from app.services.peca_service import PecaService
from app.utils.errors import ValidationError


def _ler_entrada():
    if request.mimetype == "multipart/form-data":
        return request.form.to_dict(), request.files.get("foto")
    if request.is_json:
        return get_json_body(), None
    raise ValidationError(
        "Envie os dados como JSON ou multipart/form-data com o campo 'foto'."
    )


@api_bp.post("/pecas")
def criar_peca():
    payload, foto = _ler_entrada()
    peca = PecaService().criar(payload, foto)
    return success(peca.to_dict(), 201)


@api_bp.get("/pecas")
def listar_pecas():
    consignante_id = request.args.get("consignante_id", type=int)
    pecas = PecaService().listar(
        busca=request.args.get("search"),
        status=request.args.get("status"),
        consignante_id=consignante_id,
        tipo_comissao=request.args.get("tipo_comissao"),
    )
    return success([peca.to_dict() for peca in pecas])


@api_bp.get("/pecas/<int:peca_id>")
def obter_peca(peca_id: int):
    peca = PecaService().obter(peca_id)
    return success(peca.to_dict())


@api_bp.patch("/pecas/<int:peca_id>/promocao")
def aplicar_promocao_peca(peca_id: int):
    peca = PecaService().aplicar_promocao(peca_id, get_json_body())
    return success(peca.to_dict())


@api_bp.put("/pecas/<int:peca_id>")
def atualizar_peca(peca_id: int):
    payload, foto = _ler_entrada()
    peca = PecaService().atualizar(peca_id, payload, foto)
    return success(peca.to_dict())


@api_bp.delete("/pecas/<int:peca_id>")
def excluir_peca(peca_id: int):
    PecaService().excluir(peca_id)
    return success(None)

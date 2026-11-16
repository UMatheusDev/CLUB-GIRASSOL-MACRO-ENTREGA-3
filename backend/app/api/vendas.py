from app.api import api_bp
from app.api.helpers import get_json_body
from app.api.responses import success
from app.services.venda_service import VendaService


@api_bp.post("/vendas")
def realizar_venda():
    payload = get_json_body()
    venda = VendaService().realizar_venda(
        peca_ids=payload.get("peca_ids"),
        pagamentos=payload.get("pagamentos"),
    )
    return success(venda.to_dict(), 201)


@api_bp.get("/vendas")
def listar_vendas():
    vendas = VendaService().listar()
    return success([venda.to_dict() for venda in vendas])

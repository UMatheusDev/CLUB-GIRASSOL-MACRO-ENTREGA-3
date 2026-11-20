import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.consignante import Consignante
from app.models.pagamento import Pagamento
from app.models.peca import Peca
from app.models.venda import Venda, VendaItem
from app.repositories.venda_repository import VendaRepository


def _criar_consignante(client, cpf: str = "123.456.789-00") -> int:
    response = client.post(
        "/api/consignantes", json={"nome": "Maria Silva", "cpf": cpf}
    )
    return response.get_json()["data"]["id"]


def _criar_peca(client, consignante_id: int, valor: int) -> dict:
    response = client.post(
        "/api/pecas",
        json={"consignante_id": consignante_id, "valor_venda": valor},
    )
    return response.get_json()["data"]


def _vender(client, peca_ids, pagamentos):
    return client.post(
        "/api/vendas", json={"peca_ids": peca_ids, "pagamentos": pagamentos}
    )


def test_realiza_venda_com_split_e_status(client):
    consignante_id = _criar_consignante(client)
    p1 = _criar_peca(client, consignante_id, 5000)
    p2 = _criar_peca(client, consignante_id, 3000)

    response = _vender(
        client,
        [p1["id"], p2["id"]],
        [
            {"forma_pagamento": "Pix", "valor": 5000},
            {"forma_pagamento": "Cartao de Credito", "valor": 3000},
        ],
    )

    assert response.status_code == 201
    venda = response.get_json()["data"]
    assert venda["valor_total"] == 8000
    assert venda["comissao_loja_total"] == 5200
    assert venda["valor_consignantes_total"] == 2800
    assert venda["status_venda"] == "Concluida"
    assert len(venda["itens"]) == 2
    assert len(venda["pagamentos"]) == 2
    assert len(venda["identificador_grupo"]) == 32

    assert client.get(f"/api/pecas/{p1['id']}").get_json()["data"]["status"] == "Vendida"
    assert client.get(f"/api/pecas/{p2['id']}").get_json()["data"]["status"] == "Vendida"

    assert db.session.query(Venda).count() == 1
    assert db.session.query(Pagamento).count() == 2


def test_split_arredonda_sem_perder_centavos(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 3333)

    response = _vender(
        client,
        [peca["id"]],
        [{"forma_pagamento": "Dinheiro", "valor": 3333}],
    )

    venda = response.get_json()["data"]
    assert venda["valor_total"] == 3333
    assert venda["valor_consignantes_total"] == 1167
    assert venda["comissao_loja_total"] == 2166
    assert (
        venda["comissao_loja_total"] + venda["valor_consignantes_total"]
        == venda["valor_total"]
    )


def test_soma_de_pagamentos_divergente_aborta_sem_persistir(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 8000)

    response = _vender(
        client,
        [peca["id"]],
        [{"forma_pagamento": "Pix", "valor": 7999}],
    )

    assert response.status_code == 409
    assert "rn-07" in response.get_json()["message"].lower()

    assert db.session.query(Venda).count() == 0
    assert db.session.query(Pagamento).count() == 0
    assert client.get(f"/api/pecas/{peca['id']}").get_json()["data"]["status"] == "Disponivel"


def test_pagamento_individual_maior_que_total(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 8000)

    response = _vender(
        client, [peca["id"]], [{"forma_pagamento": "Pix", "valor": 9000}]
    )

    assert response.status_code == 409
    assert "rn-08" in response.get_json()["message"].lower()


def test_peca_indisponivel_aborta_venda(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    primeira = _vender(
        client, [peca["id"]], [{"forma_pagamento": "Pix", "valor": 5000}]
    )
    assert primeira.status_code == 201

    segunda = _vender(
        client, [peca["id"]], [{"forma_pagamento": "Pix", "valor": 5000}]
    )

    assert segunda.status_code == 409
    assert "rn-06" in segunda.get_json()["message"].lower()
    assert db.session.query(Venda).count() == 1


def test_peca_repetida_e_rejeitada(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    response = _vender(
        client,
        [peca["id"], peca["id"]],
        [{"forma_pagamento": "Pix", "valor": 10000}],
    )

    assert response.status_code == 400
    assert "repetidas" in response.get_json()["message"]


def test_peca_inexistente_retorna_404(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    response = _vender(
        client,
        [peca["id"], 9999],
        [{"forma_pagamento": "Pix", "valor": 5000}],
    )

    assert response.status_code == 404


def test_valida_forma_de_pagamento(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    response = _vender(
        client, [peca["id"]], [{"forma_pagamento": "Boleto", "valor": 5000}]
    )

    assert response.status_code == 400
    assert "Pix" in response.get_json()["message"]


def test_valida_pagamento_zero_ou_negativo(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    zero = _vender(client, [peca["id"]], [{"forma_pagamento": "Pix", "valor": 0}])
    assert zero.status_code == 400

    negativo = _vender(
        client, [peca["id"]], [{"forma_pagamento": "Pix", "valor": -1000}]
    )
    assert negativo.status_code == 400


def test_venda_exige_pecas_e_pagamentos(client):
    sem_pecas = _vender(
        client, [], [{"forma_pagamento": "Pix", "valor": 1000}]
    )
    assert sem_pecas.status_code == 400

    sem_pagamentos = _vender(client, [1], [])
    assert sem_pagamentos.status_code == 400


def test_repositorio_faz_rollback_em_falha_de_commit(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    consignante = db.session.get(Consignante, consignante_id)
    peca_orm = db.session.get(Peca, peca["id"])
    assert consignante is not None
    assert peca_orm is not None

    venda = Venda(
        valor_total=10000,
        comissao_loja_total=6500,
        valor_consignantes_total=3500,
        pagamentos=[],
        itens=[VendaItem(peca=peca_orm), VendaItem(peca=peca_orm)],
    )

    with pytest.raises(IntegrityError):
        VendaRepository().registrar_venda(venda)

    assert db.session.query(Venda).count() == 0
    assert db.session.query(VendaItem).count() == 0
    assert db.session.get(Peca, peca["id"]).status.value == "Disponivel"

def test_lista_vendas_com_itens_e_pagamentos(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)
    criada = _vender(
        client, [peca["id"]], [{"forma_pagamento": "Pix", "valor": 5000}]
    ).get_json()["data"]

    response = client.get("/api/vendas")

    assert response.status_code == 200
    vendas = response.get_json()["data"]
    assert len(vendas) == 1
    venda = vendas[0]
    assert venda["identificador_grupo"] == criada["identificador_grupo"]
    assert venda["valor_total"] == 5000
    assert venda["itens"][0]["peca"]["codigo"] == "CG-0001"
    assert venda["itens"][0]["peca"]["consignante"] == "Maria Silva"
    assert venda["pagamentos"][0]["forma_pagamento"] == "Pix"


def test_exclui_venda_e_devolve_pecas_ao_estoque(client):
    consignante_id = _criar_consignante(client)
    p1 = _criar_peca(client, consignante_id, 5000)
    p2 = _criar_peca(client, consignante_id, 3000)
    venda = _vender(
        client,
        [p1["id"], p2["id"]],
        [{"forma_pagamento": "Pix", "valor": 8000}],
    ).get_json()["data"]

    response = client.delete(f"/api/vendas/{venda['id']}")

    assert response.status_code == 200
    assert response.get_json()["data"]["identificador_grupo"] == venda["identificador_grupo"]
    assert client.get("/api/vendas").get_json()["data"] == []
    assert client.get(f"/api/pecas/{p1['id']}").get_json()["data"]["status"] == "Disponivel"
    assert client.get(f"/api/pecas/{p2['id']}").get_json()["data"]["status"] == "Disponivel"
    assert db.session.query(Venda).count() == 0
    assert db.session.query(VendaItem).count() == 0
    assert db.session.query(Pagamento).count() == 0


def test_excluir_venda_inexistente_retorna_404(client):
    response = client.delete("/api/vendas/9999")

    assert response.status_code == 404


def test_exclusao_de_venda_exige_autenticacao(anon_client):
    assert anon_client.delete("/api/vendas/1").status_code == 401
def test_rejeita_forma_pagamento_nao_informado(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    response = _vender(
        client,
        [peca["id"]],
        [{"forma_pagamento": "Nao Informado", "valor": 5000}],
    )

    assert response.status_code == 400
    assert "históricos" in response.get_json()["message"]
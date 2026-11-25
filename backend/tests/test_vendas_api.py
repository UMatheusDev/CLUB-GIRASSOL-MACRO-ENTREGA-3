import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.consignante import Consignante
from app.models.enums import FormaPagamento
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


def _criar_peca_com_comissao(
    client, consignante_id: int, valor: int, loja: int, consignante: int
) -> dict:
    response = client.post(
        "/api/pecas",
        json={
            "consignante_id": consignante_id,
            "valor_venda": valor,
            "comissao_loja": loja,
            "comissao_consignante": consignante,
        },
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["data"]


def _vender(client, peca_ids, pagamentos):
    return client.post(
        "/api/vendas", json={"peca_ids": peca_ids, "pagamentos": pagamentos}
    )


def _vender_itens(client, itens, pagamentos):
    return client.post(
        "/api/vendas", json={"itens": itens, "pagamentos": pagamentos}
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

    assert response.status_code == 400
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


def test_venda_com_desconto_em_valor_fixa_e_variavel(client):
    consignante_id = _criar_consignante(client)
    fixa = _criar_peca(client, consignante_id, 5000)
    variavel = _criar_peca_com_comissao(client, consignante_id, 5000, 50, 50)

    response = _vender_itens(
        client,
        [
            {
                "peca_id": fixa["id"],
                "desconto_tipo": "valor",
                "desconto_valor": 1000,
            },
            {
                "peca_id": variavel["id"],
                "desconto_tipo": "valor",
                "desconto_valor": 500,
            },
        ],
        [{"forma_pagamento": "Pix", "valor": 8500}],
    )

    assert response.status_code == 201, response.get_json()
    venda = response.get_json()["data"]
    assert venda["valor_total"] == 8500
    assert venda["desconto_total_centavos"] == 1500
    assert venda["comissao_loja_total"] == 4850
    assert venda["valor_consignantes_total"] == 3650

    item_fixa, item_variavel = venda["itens"]
    assert item_fixa["valor_original_centavos"] == 5000
    assert item_fixa["desconto_centavos"] == 1000
    assert item_fixa["valor_vendido"] == 4000
    assert item_fixa["valor_final_centavos"] == 4000
    assert item_fixa["loja_centavos"] == 2600
    assert item_fixa["repasse_centavos"] == 1400
    assert item_fixa["loja_centavos"] + item_fixa["repasse_centavos"] == 4000

    assert item_variavel["valor_original_centavos"] == 5000
    assert item_variavel["desconto_centavos"] == 500
    assert item_variavel["valor_vendido"] == 4500
    assert item_variavel["loja_centavos"] == 2250
    assert item_variavel["repasse_centavos"] == 2250
    assert (
        item_variavel["loja_centavos"] + item_variavel["repasse_centavos"]
        == 4500
    )


def test_venda_com_desconto_percentual_e_arredondamento(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 3333)

    response = _vender_itens(
        client,
        [
            {
                "peca_id": peca["id"],
                "desconto_tipo": "percentual",
                "desconto_valor": 15,
            }
        ],
        [{"forma_pagamento": "Pix", "valor": 2833}],
    )

    assert response.status_code == 201, response.get_json()
    venda = response.get_json()["data"]
    item = venda["itens"][0]
    assert item["desconto_percentual"] == 1500
    assert item["desconto_centavos"] == 500
    assert item["valor_vendido"] == 2833
    assert item["loja_centavos"] == 1841
    assert item["repasse_centavos"] == 992
    assert venda["desconto_total_centavos"] == 500
    assert venda["valor_total"] == 2833


def test_venda_mista_com_descontos_e_pagamento_liquido(client):
    consignante_id = _criar_consignante(client)
    p1 = _criar_peca(client, consignante_id, 5000)
    p2 = _criar_peca_com_comissao(client, consignante_id, 3333, 50, 50)
    p3 = _criar_peca(client, consignante_id, 2000)

    response = _vender_itens(
        client,
        [
            {
                "peca_id": p1["id"],
                "desconto_tipo": "valor",
                "desconto_valor": 1000,
            },
            {
                "peca_id": p2["id"],
                "desconto_tipo": "percentual",
                "desconto_valor": 10,
            },
            {"peca_id": p3["id"]},
        ],
        [{"forma_pagamento": "Pix", "valor": 9000}],
    )

    assert response.status_code == 201, response.get_json()
    venda = response.get_json()["data"]
    assert venda["valor_total"] == 9000
    assert venda["desconto_total_centavos"] == 1333
    assert venda["comissao_loja_total"] == 5400
    assert venda["valor_consignantes_total"] == 3600
    assert (
        venda["comissao_loja_total"] + venda["valor_consignantes_total"]
        == venda["valor_total"]
    )

    itens = venda["itens"]
    assert itens[0]["valor_vendido"] == 4000
    assert itens[1]["desconto_centavos"] == 333
    assert itens[1]["valor_vendido"] == 3000
    assert itens[2]["desconto_centavos"] == 0
    assert itens[2]["valor_vendido"] == 2000


def test_venda_valida_descontos_invalidos(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    def vender(desconto_tipo, desconto_valor, total=5000):
        return _vender_itens(
            client,
            [
                {
                    "peca_id": peca["id"],
                    "desconto_tipo": desconto_tipo,
                    "desconto_valor": desconto_valor,
                }
            ],
            [{"forma_pagamento": "Pix", "valor": total}],
        )

    assert vender("valor", -100).status_code == 400
    assert vender("valor", 6000).status_code == 400
    assert vender("percentual", 101).status_code == 400
    assert vender("percentual", 0).status_code == 400
    assert vender("outro", 100).status_code == 400
    assert vender(None, 100).status_code == 400
    assert vender("valor", 1000, total=3999).status_code == 400


def test_venda_sem_desconto_retrocompativel(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    response = _vender(
        client, [peca["id"]], [{"forma_pagamento": "Pix", "valor": 5000}]
    )

    assert response.status_code == 201
    venda = response.get_json()["data"]
    assert venda["desconto_total_centavos"] == 0
    item = venda["itens"][0]
    assert item["valor_original_centavos"] == 5000
    assert item["desconto_tipo"] is None
    assert item["desconto_percentual"] is None
    assert item["desconto_centavos"] == 0
    assert item["valor_vendido"] == 5000


def test_bloqueia_venda_com_credito_do_club(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    response = _vender(
        client,
        [peca["id"]],
        [{"forma_pagamento": "Credito Club", "valor": 5000}],
    )

    assert response.status_code == 400
    mensagem = response.get_json()["message"]
    assert "Crédito do Club" in mensagem
    assert "em breve" in mensagem
    assert db.session.query(Venda).count() == 0
    assert db.session.query(Pagamento).count() == 0
    assert (
        client.get(f"/api/pecas/{peca['id']}").get_json()["data"]["status"]
        == "Disponivel"
    )


def test_bloqueia_venda_dividida_com_credito_do_club(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    response = _vender(
        client,
        [peca["id"]],
        [
            {"forma_pagamento": "Pix", "valor": 2500},
            {"forma_pagamento": "Credito Club", "valor": 2500},
        ],
    )

    assert response.status_code == 400
    assert "Crédito do Club" in response.get_json()["message"]
    assert db.session.query(Venda).count() == 0
    assert db.session.query(Pagamento).count() == 0
    assert (
        client.get(f"/api/pecas/{peca['id']}").get_json()["data"]["status"]
        == "Disponivel"
    )


def test_venda_com_formas_ativas_continua_funcionando(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    response = _vender(
        client,
        [peca["id"]],
        [
            {"forma_pagamento": "Dinheiro", "valor": 2000},
            {"forma_pagamento": "Pix", "valor": 1500},
            {"forma_pagamento": "Cartao de Credito", "valor": 1500},
        ],
    )

    assert response.status_code == 201
    venda = response.get_json()["data"]
    assert venda["valor_total"] == 5000
    assert len(venda["pagamentos"]) == 3


def test_leitura_historica_de_credito_do_club(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)
    peca_orm = db.session.get(Peca, peca["id"])
    assert peca_orm is not None

    venda = Venda(
        valor_total=5000,
        comissao_loja_total=3250,
        valor_consignantes_total=1750,
        itens=[
            VendaItem(
                peca=peca_orm,
                valor_vendido=5000,
                valor_original_centavos=5000,
                desconto_centavos=0,
                comissao_loja=65,
                comissao_consignante=35,
            )
        ],
        pagamentos=[
            Pagamento(
                forma_pagamento=FormaPagamento.CREDITO_CLUB,
                valor=5000,
            )
        ],
    )
    db.session.add(venda)
    db.session.commit()

    vendas = client.get("/api/vendas").get_json()["data"]
    assert len(vendas) == 1
    assert vendas[0]["pagamentos"][0]["forma_pagamento"] == "Credito Club"

    relatorio = client.get("/api/relatorios").get_json()["data"]
    assert relatorio["por_forma_pagamento"]["Credito Club"] == 5000


def test_venda_aceita_data_retroativa(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    response = client.post(
        "/api/vendas",
        json={
            "peca_ids": [peca["id"]],
            "pagamentos": [{"forma_pagamento": "Pix", "valor": 5000}],
            "data_venda": "2020-01-15",
        },
    )

    assert response.status_code == 201, response.get_json()
    venda = response.get_json()["data"]
    assert venda["created_at"].startswith("2020-01-15T")

    venda_orm = db.session.query(Venda).one()
    assert venda_orm.created_at.date().isoformat() == "2020-01-15"


def test_venda_aceita_data_venda_iso(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    response = client.post(
        "/api/vendas",
        json={
            "peca_ids": [peca["id"]],
            "pagamentos": [{"forma_pagamento": "Pix", "valor": 5000}],
            "data_venda": "2020-01-15T10:30:00",
        },
    )

    assert response.status_code == 201, response.get_json()
    assert response.get_json()["data"]["created_at"].startswith("2020-01-15T")


def test_rejeita_data_venda_invalida(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    response = client.post(
        "/api/vendas",
        json={
            "peca_ids": [peca["id"]],
            "pagamentos": [{"forma_pagamento": "Pix", "valor": 5000}],
            "data_venda": "15/01/2020",
        },
    )

    assert response.status_code == 400
    assert "Data da venda inválida" in response.get_json()["message"]
    assert db.session.query(Venda).count() == 0


def test_rejeita_data_venda_futura(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    response = client.post(
        "/api/vendas",
        json={
            "peca_ids": [peca["id"]],
            "pagamentos": [{"forma_pagamento": "Pix", "valor": 5000}],
            "data_venda": "2999-01-01",
        },
    )

    assert response.status_code == 400
    assert "futura" in response.get_json()["message"]
    assert db.session.query(Venda).count() == 0
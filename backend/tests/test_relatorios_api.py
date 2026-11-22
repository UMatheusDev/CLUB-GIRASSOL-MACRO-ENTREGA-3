from datetime import datetime, timedelta, timezone


def _hoje_local() -> str:
    return (
        datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=-180)
    ).date().isoformat()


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
    response = client.post(
        "/api/vendas", json={"peca_ids": peca_ids, "pagamentos": pagamentos}
    )
    assert response.status_code == 201
    return response.get_json()["data"]


def test_relatorio_resumo_consignantes_e_formas(client):
    consignante_id = _criar_consignante(client)
    p1 = _criar_peca(client, consignante_id, 5000)
    p2 = _criar_peca(client, consignante_id, 3000)

    _vender(
        client,
        [p1["id"], p2["id"]],
        [
            {"forma_pagamento": "Pix", "valor": 5000},
            {"forma_pagamento": "Dinheiro", "valor": 3000},
        ],
    )

    response = client.get("/api/relatorios")

    assert response.status_code == 200
    dados = response.get_json()["data"]
    assert dados["periodo"]["data_inicio"].endswith("-01")
    assert dados["periodo"]["data_fim"] == _hoje_local()

    resumo = dados["resumo"]
    assert resumo["total_vendas"] == 1
    assert resumo["total_bruto"] == 8000
    assert resumo["comissao_loja"] == 5200
    assert resumo["valor_consignantes"] == 2800
    assert resumo["ticket_medio"] == 8000

    assert dados["por_consignante"] == [
        {
            "consignante_id": consignante_id,
            "nome": "Maria Silva",
            "quantidade_pecas": 2,
            "valor_a_receber": 2800,
            "desconto_concedido": 0,
        }
    ]

    formas = dados["por_forma_pagamento"]
    assert formas == {
        "Pix": 5000,
        "Dinheiro": 3000,
        "Cartao de Credito": 0,
        "Credito Club": 0,
        "Nao Informado": 0,
    }


def test_relatorio_arredonda_centavos_como_a_venda(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 3333)
    _vender(client, [peca["id"]], [{"forma_pagamento": "Pix", "valor": 3333}])

    dados = client.get("/api/relatorios").get_json()["data"]

    assert dados["resumo"]["valor_consignantes"] == 1167
    assert dados["por_consignante"][0]["valor_a_receber"] == 1167


def test_relatorio_periodo_sem_vendas(client):
    ontem = (
        datetime.now(timezone.utc).replace(tzinfo=None)
        + timedelta(minutes=-180)
        - timedelta(days=1)
    ).date().isoformat()

    response = client.get(
        "/api/relatorios",
        query_string={"data_inicio": ontem, "data_fim": ontem},
    )

    dados = response.get_json()["data"]
    assert dados["resumo"]["total_vendas"] == 0
    assert dados["resumo"]["total_bruto"] == 0
    assert dados["resumo"]["ticket_medio"] == 0
    assert dados["por_consignante"] == []
    assert all(valor == 0 for valor in dados["por_forma_pagamento"].values())


def test_relatorio_valida_datas(client):
    invalida = client.get(
        "/api/relatorios", query_string={"data_inicio": "16/11/2026"}
    )
    assert invalida.status_code == 400

    invertida = client.get(
        "/api/relatorios",
        query_string={"data_inicio": "2026-11-20", "data_fim": "2026-11-10"},
    )
    assert invertida.status_code == 400
    assert "posterior" in invertida.get_json()["message"]


def test_relatorio_exige_autenticacao(anon_client):
    assert anon_client.get("/api/relatorios").status_code == 401


def test_relatorio_inclui_descontos_e_totais_liquidos(client):
    consignante_id = _criar_consignante(client)
    p1 = _criar_peca(client, consignante_id, 5000)
    p2 = _criar_peca(client, consignante_id, 3000)

    response = client.post(
        "/api/vendas",
        json={
            "itens": [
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
            ],
            "pagamentos": [{"forma_pagamento": "Pix", "valor": 6700}],
        },
    )
    assert response.status_code == 201, response.get_json()

    dados = client.get("/api/relatorios").get_json()["data"]

    assert dados["resumo"]["total_vendas"] == 1
    assert dados["resumo"]["total_bruto"] == 6700
    assert dados["resumo"]["total_descontos"] == 1300
    assert dados["resumo"]["comissao_loja"] == 4355
    assert dados["resumo"]["valor_consignantes"] == 2345
    assert dados["por_consignante"] == [
        {
            "consignante_id": consignante_id,
            "nome": "Maria Silva",
            "quantidade_pecas": 2,
            "valor_a_receber": 2345,
            "desconto_concedido": 1300,
        }
    ]
    assert dados["por_forma_pagamento"]["Pix"] == 6700

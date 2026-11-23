def _criar_consignante(client, cpf: str = "123.456.789-00") -> int:
    response = client.post(
        "/api/consignantes", json={"nome": "Maria Silva", "cpf": cpf}
    )
    return response.get_json()["data"]["id"]


def _criar_peca(client, consignante_id: int, valor: int, **extras) -> dict:
    response = client.post(
        "/api/pecas",
        json={"consignante_id": consignante_id, "valor_venda": valor, **extras},
    )
    return response.get_json()["data"]


def test_dashboard_retorna_kpis_do_mes(client):
    consignante_id = _criar_consignante(client)
    vendida = _criar_peca(
        client,
        consignante_id,
        5000,
        categoria="Vestidos",
        marca="Levis",
        descricao="Vestido jeans",
    )
    _criar_peca(client, consignante_id, 3000, categoria="Bolsas", marca="Arezzo")

    venda = client.post(
        "/api/vendas",
        json={
            "peca_ids": [vendida["id"]],
            "pagamentos": [{"forma_pagamento": "Pix", "valor": 5000}],
        },
    )
    assert venda.status_code == 201

    response = client.get("/api/dashboard")

    assert response.status_code == 200
    dados = response.get_json()["data"]
    assert dados["consignantes_ativas"] == 1
    assert dados["total_consignantes"] == 1
    assert dados["total_pecas"] == 2
    assert dados["pecas_em_estoque"] == 1
    assert dados["pecas_vendidas_mes"] == 1
    assert dados["total_vendas_mes"] == 1
    assert dados["faturamento_mes"] == 5000
    assert dados["ticket_medio_mes"] == 5000
    assert dados["categoria_mais_vendida"] == {
        "nome": "Vestidos",
        "quantidade": 1,
    }
    assert dados["marca_mais_vendida"] == {"nome": "Levis", "quantidade": 1}
    assert dados["top_consignantes"] == [
        {
            "id": consignante_id,
            "nome": "Maria Silva",
            "quantidade": 1,
            "valor_total": 5000,
        }
    ]

    serie = dados["faturamento_dias"]
    assert serie[0]["dia"] == f"{dados['periodo']['mes']}-01"
    assert serie[-1]["faturamento"] == 5000
    assert sum(item["faturamento"] for item in serie) == dados["faturamento_mes"]


def test_dashboard_sem_movimento(client):
    response = client.get("/api/dashboard")

    dados = response.get_json()["data"]
    assert dados["consignantes_ativas"] == 0
    assert dados["total_consignantes"] == 0
    assert dados["total_pecas"] == 0
    assert dados["pecas_em_estoque"] == 0
    assert dados["pecas_vendidas_mes"] == 0
    assert dados["faturamento_mes"] == 0
    assert dados["ticket_medio_mes"] == 0
    assert dados["categoria_mais_vendida"] is None
    assert dados["marca_mais_vendida"] is None
    assert dados["top_consignantes"] == []
    assert len(dados["faturamento_dias"]) >= 1
    assert all(dia["faturamento"] == 0 for dia in dados["faturamento_dias"])


def test_dashboard_exige_autenticacao(anon_client):
    assert anon_client.get("/api/dashboard").status_code == 401

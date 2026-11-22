import re


def _criar_consignante(client, cpf="123.456.789-00", nome="Maria Silva"):
    response = client.post(
        "/api/consignantes", json={"nome": nome, "cpf": cpf}
    )
    assert response.status_code == 201
    return response.get_json()["data"]["id"]


def _criar_peca(
    client,
    consignante_id,
    valor,
    loja=None,
    consignante=None,
    descricao=None,
):
    payload = {
        "consignante_id": consignante_id,
        "valor_venda": valor,
        "descricao": descricao or f"Peça {valor}",
        "categoria": "Vestido",
        "tamanho": "M",
    }
    if loja is not None:
        payload["comissao_loja"] = loja
        payload["comissao_consignante"] = consignante
    response = client.post("/api/pecas", json=payload)
    assert response.status_code == 201, response.get_json()
    return response.get_json()["data"]


def _vender(client, peca_ids, pagamentos):
    response = client.post(
        "/api/vendas",
        json={"peca_ids": peca_ids, "pagamentos": pagamentos},
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["data"]


def _cenario(client):
    consignante_id = _criar_consignante(client)
    p1 = _criar_peca(client, consignante_id, 5000, descricao="Disponível 65/35")
    p2 = _criar_peca(client, consignante_id, 3000, descricao="Vendida 65/35")
    p3 = _criar_peca(
        client,
        consignante_id,
        2000,
        loja=50,
        consignante=50,
        descricao="Vendida 50/50",
    )
    p4 = _criar_peca(
        client,
        consignante_id,
        1000,
        loja=40,
        consignante=60,
        descricao="Disponível 40/60",
    )
    venda = _vender(
        client,
        [p2["id"], p3["id"]],
        [{"forma_pagamento": "Pix", "valor": 5000}],
    )
    return consignante_id, p1, p2, p3, p4, venda


def test_relatorio_consignacao_calculos_e_acumulado(client):
    consignante_id, _p1, p2, p3, _p4, _venda = _cenario(client)

    response = client.get(
        f"/api/consignantes/{consignante_id}/relatorio-consignacao"
    )

    assert response.status_code == 200
    dados = response.get_json()["data"]
    assert dados["consignante"]["id"] == consignante_id
    assert dados["consignante"]["resumo_comissao"] == "Comissão variável"

    resumo = dados["resumo"]
    assert resumo["pecas_cadastradas"] == 4
    assert resumo["pecas_disponiveis"] == 2
    assert resumo["pecas_vendidas"] == 2
    assert resumo["total_vendido_centavos"] == 5000
    assert resumo["total_loja_centavos"] == 2950
    assert resumo["total_repasse_centavos"] == 2050

    assert [item["peca_id"] for item in dados["itens"]] == [p2["id"], p3["id"]]
    primeiro, segundo = dados["itens"]
    assert primeiro["valor_centavos"] == 3000
    assert primeiro["loja_centavos"] == 1950
    assert primeiro["repasse_centavos"] == 1050
    assert primeiro["acumulado_repasse_centavos"] == 1050
    assert segundo["valor_centavos"] == 2000
    assert segundo["loja_centavos"] == 1000
    assert segundo["repasse_centavos"] == 1000
    assert segundo["acumulado_repasse_centavos"] == 2050
    assert re.match(r"^\d{2}/\d{2}/\d{4}$", primeiro["data_venda_formatada"])


def test_relatorio_consignacao_periodo_e_sem_vendas(client):
    consignante_id, *_ = _cenario(client)

    padrao = client.get(
        f"/api/consignantes/{consignante_id}/relatorio-consignacao"
    ).get_json()["data"]
    filtrado = client.get(
        f"/api/consignantes/{consignante_id}/relatorio-consignacao",
        query_string={
            "data_inicio": padrao["periodo"]["data_inicio"],
            "data_fim": padrao["periodo"]["data_fim"],
        },
    ).get_json()["data"]
    assert len(filtrado["itens"]) == 2

    vazio = client.get(
        f"/api/consignantes/{consignante_id}/relatorio-consignacao",
        query_string={"data_inicio": "2020-01-01", "data_fim": "2020-01-31"},
    ).get_json()["data"]
    assert vazio["itens"] == []
    assert vazio["resumo"]["pecas_vendidas"] == 0
    assert vazio["resumo"]["total_repasse_centavos"] == 0
    assert vazio["resumo"]["pecas_cadastradas"] == 4
    assert vazio["consignante"]["resumo_comissao"] == "—"


def test_relatorio_consignacao_mesma_taxa(client):
    consignante_id = _criar_consignante(client, cpf="987.654.321-00", nome="Joana")
    p1 = _criar_peca(client, consignante_id, 1000)
    p2 = _criar_peca(client, consignante_id, 2000)
    _vender(
        client,
        [p1["id"], p2["id"]],
        [{"forma_pagamento": "Pix", "valor": 3000}],
    )

    dados = client.get(
        f"/api/consignantes/{consignante_id}/relatorio-consignacao"
    ).get_json()["data"]

    assert dados["consignante"]["resumo_comissao"] == "35%"
    assert dados["resumo"]["total_repasse_centavos"] == 1050


def test_relatorio_consignacao_erros(client, anon_client):
    consignante_id = _criar_consignante(client)

    assert (
        client.get(
            f"/api/consignantes/{consignante_id}/relatorio-consignacao",
            query_string={"data_inicio": "01/01/2026"},
        ).status_code
        == 400
    )
    assert (
        client.get(
            f"/api/consignantes/{consignante_id}/relatorio-consignacao",
            query_string={"data_inicio": "2026-12-01", "data_fim": "2026-11-01"},
        ).status_code
        == 400
    )
    assert (
        client.get("/api/consignantes/999/relatorio-consignacao").status_code
        == 404
    )
    assert (
        anon_client.get(
            f"/api/consignantes/{consignante_id}/relatorio-consignacao"
        ).status_code
        == 401
    )


def test_relatorio_pecas_grupos_e_calculos(client):
    consignante_id, p1, p2, p3, p4, _venda = _cenario(client)

    response = client.get(f"/api/consignantes/{consignante_id}/relatorio-pecas")

    assert response.status_code == 200
    dados = response.get_json()["data"]
    resumo = dados["resumo"]
    assert resumo["total_pecas"] == 4
    assert resumo["valor_total_centavos"] == 11000
    assert resumo["loja_total_centavos"] == 6600
    assert resumo["repasse_total_centavos"] == 4400

    fixa = dados["grupos"]["fixa"]
    variavel = dados["grupos"]["variavel"]
    assert fixa["total_pecas"] == 2
    assert fixa["valor_total_centavos"] == 8000
    assert fixa["loja_total_centavos"] == 5200
    assert fixa["repasse_total_centavos"] == 2800

    assert variavel["total_pecas"] == 2
    assert variavel["valor_total_centavos"] == 3000
    assert variavel["loja_total_centavos"] == 1400
    assert variavel["repasse_total_centavos"] == 1600

    itens = {item["id"]: item for grupo in dados["grupos"].values() for item in grupo["itens"]}
    assert itens[p1["id"]]["tipo_comissao"] == "Fixa"
    assert itens[p2["id"]]["tipo_comissao"] == "Fixa"
    assert itens[p2["id"]]["valor_centavos"] == 3000
    assert itens[p2["id"]]["percentual_consignante"] == 35
    assert itens[p3["id"]]["tipo_comissao"] == "Variável"
    assert itens[p3["id"]]["percentual_consignante"] == 50
    assert itens[p4["id"]]["tipo_comissao"] == "Variável"
    assert itens[p4["id"]]["percentual_consignante"] == 60
    assert itens[p1["id"]]["status"] == "Disponivel"


def test_relatorio_pecas_filtros(client):
    consignante_id, *_ = _cenario(client)

    disponiveis = client.get(
        f"/api/consignantes/{consignante_id}/relatorio-pecas",
        query_string={"status": "disponivel"},
    ).get_json()["data"]
    assert disponiveis["resumo"]["total_pecas"] == 2

    apenas_fixa = client.get(
        f"/api/consignantes/{consignante_id}/relatorio-pecas",
        query_string={"tipo_comissao": "fixa"},
    ).get_json()["data"]
    assert apenas_fixa["resumo"]["total_pecas"] == 2
    assert list(apenas_fixa["grupos"].keys()) == ["fixa"]

    apenas_variavel = client.get(
        f"/api/consignantes/{consignante_id}/relatorio-pecas",
        query_string={"tipo_comissao": "variavel"},
    ).get_json()["data"]
    assert apenas_variavel["resumo"]["total_pecas"] == 2

    periodo = client.get(
        f"/api/consignantes/{consignante_id}/relatorio-consignacao"
    ).get_json()["data"]["periodo"]
    por_data = client.get(
        f"/api/consignantes/{consignante_id}/relatorio-pecas",
        query_string={
            "data_inicio": periodo["data_inicio"],
            "data_fim": periodo["data_fim"],
        },
    ).get_json()["data"]
    assert por_data["resumo"]["total_pecas"] == 4

    vazio = client.get(
        f"/api/consignantes/{consignante_id}/relatorio-pecas",
        query_string={"data_inicio": "2020-01-01", "data_fim": "2020-01-31"},
    ).get_json()["data"]
    assert vazio["resumo"]["total_pecas"] == 0
    assert vazio["resumo"]["valor_total_centavos"] == 0


def test_relatorio_pecas_erros(client, anon_client):
    consignante_id = _criar_consignante(client)

    assert (
        client.get(
            f"/api/consignantes/{consignante_id}/relatorio-pecas",
            query_string={"status": "qualquer"},
        ).status_code
        == 400
    )
    assert (
        client.get(
            f"/api/consignantes/{consignante_id}/relatorio-pecas",
            query_string={"tipo_comissao": "qualquer"},
        ).status_code
        == 400
    )
    assert (
        client.get(
            f"/api/consignantes/{consignante_id}/relatorio-pecas",
            query_string={"data_inicio": "data-ruim"},
        ).status_code
        == 400
    )
    assert (
        client.get("/api/consignantes/999/relatorio-pecas").status_code == 404
    )
    assert (
        anon_client.get(
            f"/api/consignantes/{consignante_id}/relatorio-pecas"
        ).status_code
        == 401
    )


def test_relatorio_consignacao_com_descontos(client):
    consignante_id = _criar_consignante(client)
    p1 = _criar_peca(
        client, consignante_id, 5000, descricao="Fixa com desconto"
    )
    p2 = _criar_peca(
        client,
        consignante_id,
        3000,
        loja=50,
        consignante=50,
        descricao="Variável com desconto",
    )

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

    dados = client.get(
        f"/api/consignantes/{consignante_id}/relatorio-consignacao"
    ).get_json()["data"]

    assert dados["resumo"]["total_vendido_centavos"] == 6700
    assert dados["resumo"]["total_descontos_centavos"] == 1300
    assert dados["resumo"]["total_loja_centavos"] == 3950
    assert dados["resumo"]["total_repasse_centavos"] == 2750

    primeiro, segundo = dados["itens"]
    assert primeiro["valor_original_centavos"] == 5000
    assert primeiro["valor_centavos"] == 4000
    assert primeiro["desconto_tipo"] == "valor"
    assert primeiro["desconto_centavos"] == 1000
    assert primeiro["loja_centavos"] == 2600
    assert primeiro["repasse_centavos"] == 1400
    assert primeiro["acumulado_repasse_centavos"] == 1400

    assert segundo["valor_original_centavos"] == 3000
    assert segundo["valor_centavos"] == 2700
    assert segundo["desconto_tipo"] == "percentual"
    assert segundo["desconto_percentual"] == 1000
    assert segundo["desconto_centavos"] == 300
    assert segundo["loja_centavos"] == 1350
    assert segundo["repasse_centavos"] == 1350
    assert segundo["acumulado_repasse_centavos"] == 2750

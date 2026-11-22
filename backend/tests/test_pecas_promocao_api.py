def _criar_consignante(
    client, cpf: str = "123.456.789-00", nome: str = "Maria Silva"
) -> int:
    response = client.post(
        "/api/consignantes", json={"nome": nome, "cpf": cpf}
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["data"]["id"]


def _criar_peca(
    client,
    consignante_id: int,
    valor: int = 5000,
    loja: int | None = None,
    consignante: int | None = None,
    descricao: str | None = None,
) -> dict:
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


def _aplicar_promocao(client, peca_id: int, tipo, valor):
    return client.patch(
        f"/api/pecas/{peca_id}/promocao",
        json={"desconto_tipo": tipo, "desconto_valor": valor},
    )


def _vender(client, payload):
    return client.post("/api/vendas", json=payload)


def test_aplica_promocao_em_valor_e_percentual(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    response = _aplicar_promocao(client, peca["id"], "valor", 1000)
    assert response.status_code == 200, response.get_json()
    dados = response.get_json()["data"]
    assert dados["desconto_tipo"] == "valor"
    assert dados["desconto_percentual"] is None
    assert dados["desconto_centavos"] == 1000
    assert dados["valor_com_desconto_centavos"] == 4000
    assert dados["em_promocao"] is True

    response = _aplicar_promocao(client, peca["id"], "percentual", 15)
    assert response.status_code == 200, response.get_json()
    dados = response.get_json()["data"]
    assert dados["desconto_tipo"] == "percentual"
    assert dados["desconto_percentual"] == 1500
    assert dados["desconto_centavos"] == 750
    assert dados["valor_com_desconto_centavos"] == 4250
    assert dados["em_promocao"] is True


def test_remove_promocao(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)
    _aplicar_promocao(client, peca["id"], "percentual", 10)

    response = _aplicar_promocao(client, peca["id"], None, None)
    assert response.status_code == 200, response.get_json()
    dados = response.get_json()["data"]
    assert dados["desconto_tipo"] is None
    assert dados["desconto_percentual"] is None
    assert dados["desconto_centavos"] == 0
    assert dados["valor_com_desconto_centavos"] == 5000
    assert dados["em_promocao"] is False

    _aplicar_promocao(client, peca["id"], "valor", 500)
    removida_por_zero = _aplicar_promocao(client, peca["id"], "valor", 0)
    assert removida_por_zero.status_code == 200, removida_por_zero.get_json()
    assert removida_por_zero.get_json()["data"]["em_promocao"] is False


def test_valida_promocao_invalida(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    assert _aplicar_promocao(client, peca["id"], "valor", -100).status_code == 400
    assert _aplicar_promocao(client, peca["id"], "valor", 5001).status_code == 400
    assert (
        _aplicar_promocao(client, peca["id"], "percentual", 0).status_code
        == 400
    )
    assert (
        _aplicar_promocao(client, peca["id"], "percentual", 101).status_code
        == 400
    )
    assert _aplicar_promocao(client, peca["id"], "outro", 100).status_code == 400
    assert _aplicar_promocao(client, 9999, "valor", 100).status_code == 404


def test_nao_permite_promocao_em_peca_vendida(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)

    venda = _vender(
        client,
        {
            "peca_ids": [peca["id"]],
            "pagamentos": [{"forma_pagamento": "Pix", "valor": 5000}],
        },
    )
    assert venda.status_code == 201, venda.get_json()

    response = _aplicar_promocao(client, peca["id"], "valor", 1000)

    assert response.status_code == 400
    assert "disponíveis" in response.get_json()["message"].lower()


def test_edicao_de_preco_com_promocao(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)
    _aplicar_promocao(client, peca["id"], "percentual", 10)

    response = client.put(
        f"/api/pecas/{peca['id']}", json={"valor_venda": 6000}
    )
    assert response.status_code == 200, response.get_json()
    dados = response.get_json()["data"]
    assert dados["valor_venda"] == 6000
    assert dados["desconto_percentual"] == 1000
    assert dados["desconto_centavos"] == 600
    assert dados["valor_com_desconto_centavos"] == 5400

    _aplicar_promocao(client, peca["id"], "valor", 1000)
    bloqueada = client.put(
        f"/api/pecas/{peca['id']}", json={"valor_venda": 900}
    )
    assert bloqueada.status_code == 400

    atual = client.get(f"/api/pecas/{peca['id']}").get_json()["data"]
    assert atual["valor_venda"] == 6000
    assert atual["desconto_centavos"] == 1000


def test_venda_herda_promocao_da_peca(client):
    consignante_id = _criar_consignante(client)
    fixa = _criar_peca(client, consignante_id, 5000)
    _aplicar_promocao(client, fixa["id"], "percentual", 10)

    response = _vender(
        client,
        {
            "peca_ids": [fixa["id"]],
            "pagamentos": [{"forma_pagamento": "Pix", "valor": 4500}],
        },
    )
    assert response.status_code == 201, response.get_json()
    item = response.get_json()["data"]["itens"][0]
    assert item["desconto_tipo"] == "percentual"
    assert item["desconto_percentual"] == 1000
    assert item["desconto_centavos"] == 500
    assert item["valor_vendido"] == 4500
    assert item["loja_centavos"] == 2925
    assert item["repasse_centavos"] == 1575
    assert item["loja_centavos"] + item["repasse_centavos"] == 4500

    variavel = _criar_peca(
        client, consignante_id, 3000, loja=50, consignante=50
    )
    _aplicar_promocao(client, variavel["id"], "valor", 500)

    response = _vender(
        client,
        {
            "itens": [{"peca_id": variavel["id"]}],
            "pagamentos": [{"forma_pagamento": "Pix", "valor": 2500}],
        },
    )
    assert response.status_code == 201, response.get_json()
    item = response.get_json()["data"]["itens"][0]
    assert item["desconto_tipo"] == "valor"
    assert item["desconto_centavos"] == 500
    assert item["valor_vendido"] == 2500
    assert item["loja_centavos"] == 1250
    assert item["repasse_centavos"] == 1250
    assert item["loja_centavos"] + item["repasse_centavos"] == 2500


def test_venda_sobrescreve_ou_remove_promocao_da_peca(client):
    consignante_id = _criar_consignante(client)
    p1 = _criar_peca(client, consignante_id, 5000)
    _aplicar_promocao(client, p1["id"], "percentual", 10)

    response = _vender(
        client,
        {
            "itens": [
                {
                    "peca_id": p1["id"],
                    "desconto_tipo": "valor",
                    "desconto_valor": 1000,
                }
            ],
            "pagamentos": [{"forma_pagamento": "Pix", "valor": 4000}],
        },
    )
    assert response.status_code == 201, response.get_json()
    item = response.get_json()["data"]["itens"][0]
    assert item["desconto_tipo"] == "valor"
    assert item["desconto_centavos"] == 1000
    assert item["valor_vendido"] == 4000

    p2 = _criar_peca(client, consignante_id, 3000)
    _aplicar_promocao(client, p2["id"], "valor", 500)

    response = _vender(
        client,
        {
            "itens": [{"peca_id": p2["id"], "desconto_tipo": None}],
            "pagamentos": [{"forma_pagamento": "Pix", "valor": 3000}],
        },
    )
    assert response.status_code == 201, response.get_json()
    item = response.get_json()["data"]["itens"][0]
    assert item["desconto_tipo"] is None
    assert item["desconto_centavos"] == 0
    assert item["valor_vendido"] == 3000


def test_relatorios_refletem_promocao_da_peca(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, 5000)
    _aplicar_promocao(client, peca["id"], "percentual", 10)

    pecas = client.get(
        f"/api/consignantes/{consignante_id}/relatorio-pecas"
    ).get_json()["data"]
    item = pecas["grupos"]["fixa"]["itens"][0]
    assert item["valor_original_centavos"] == 5000
    assert item["valor_centavos"] == 4500
    assert item["valor_com_desconto_centavos"] == 4500
    assert item["desconto_tipo"] == "percentual"
    assert item["desconto_percentual"] == 1000
    assert item["desconto_centavos"] == 500
    assert item["em_promocao"] is True
    assert pecas["grupos"]["fixa"]["valor_total_centavos"] == 4500
    assert pecas["grupos"]["fixa"]["loja_total_centavos"] == 2925
    assert pecas["grupos"]["fixa"]["repasse_total_centavos"] == 1575

    venda = _vender(
        client,
        {
            "peca_ids": [peca["id"]],
            "pagamentos": [{"forma_pagamento": "Pix", "valor": 4500}],
        },
    )
    assert venda.status_code == 201, venda.get_json()

    consignacao = client.get(
        f"/api/consignantes/{consignante_id}/relatorio-consignacao"
    ).get_json()["data"]
    item = consignacao["itens"][0]
    assert item["valor_original_centavos"] == 5000
    assert item["valor_centavos"] == 4500
    assert item["desconto_centavos"] == 500
    assert item["desconto_tipo"] == "percentual"
    assert item["desconto_percentual"] == 1000
    assert item["repasse_centavos"] == 1575
    assert item["acumulado_repasse_centavos"] == 1575
    assert consignacao["resumo"]["total_descontos_centavos"] == 500
    assert consignacao["resumo"]["total_vendido_centavos"] == 4500
    assert consignacao["resumo"]["total_repasse_centavos"] == 1575

    relatorio = client.get("/api/relatorios").get_json()["data"]
    assert relatorio["resumo"]["total_descontos"] == 500
    assert relatorio["resumo"]["total_bruto"] == 4500
    assert relatorio["resumo"]["valor_consignantes"] == 1575
    assert relatorio["por_consignante"][0]["desconto_concedido"] == 500


def test_promocao_exige_autenticacao(anon_client):
    response = anon_client.patch(
        "/api/pecas/1/promocao",
        json={"desconto_tipo": "valor", "desconto_valor": 100},
    )
    assert response.status_code == 401

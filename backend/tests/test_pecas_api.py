from io import BytesIO
from pathlib import Path

from PIL import Image
from sqlalchemy import text

from app.extensions import db

CONSIGNANTE = {"nome": "Maria Silva", "cpf": "123.456.789-00"}


def _imagem_bytes(
    largura: int = 2000, altura: int = 1000, formato: str = "JPEG"
) -> BytesIO:
    buffer = BytesIO()
    Image.new("RGB", (largura, altura), (200, 150, 80)).save(buffer, format=formato)
    buffer.seek(0)
    return buffer


def _criar_consignante(client) -> int:
    response = client.post("/api/consignantes", json=CONSIGNANTE)
    return response.get_json()["data"]["id"]


def _criar_consignante_extra(client, nome: str, cpf: str) -> int:
    response = client.post(
        "/api/consignantes", json={"nome": nome, "cpf": cpf}
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["data"]["id"]


def _criar_peca(client, consignante_id: int, valor: int = 5000, **extras):
    payload = {"consignante_id": consignante_id, "valor_venda": valor, **extras}
    return client.post("/api/pecas", json=payload)


def test_cria_peca_com_codigo_automatico_e_padroes(client):
    consignante_id = _criar_consignante(client)

    response = _criar_peca(client, consignante_id, descricao="Vestido floral")

    assert response.status_code == 201
    peca = response.get_json()["data"]
    assert peca["codigo"] == "CG-0001"
    assert peca["status"] == "Disponivel"
    assert peca["comissao_loja"] == 65
    assert peca["comissao_consignante"] == 35
    assert peca["foto_path"] is None
    assert peca["valor_venda"] == 5000


def test_codigo_incrementa_sequencialmente(client):
    consignante_id = _criar_consignante(client)

    primeiro = _criar_peca(client, consignante_id).get_json()["data"]["codigo"]
    segundo = _criar_peca(client, consignante_id).get_json()["data"]["codigo"]

    assert primeiro == "CG-0001"
    assert segundo == "CG-0002"


def test_codigo_ignora_registros_inconsistentes(client, app):
    consignante_id = _criar_consignante(client)
    db.session.execute(
        text(
            "INSERT INTO pecas (codigo, consignante_id, valor_venda, status, "
            "comissao_loja, comissao_consignante) "
            "VALUES ('CG-ABC', :cid, 1000, 'Disponivel', 65, 35)"
        ),
        {"cid": consignante_id},
    )
    db.session.commit()

    response = _criar_peca(client, consignante_id)

    assert response.get_json()["data"]["codigo"] == "CG-0001"


def test_valida_soma_das_comissoes(client):
    consignante_id = _criar_consignante(client)

    response = _criar_peca(
        client, consignante_id, comissao_loja=70, comissao_consignante=40
    )

    assert response.status_code == 400
    assert "100" in response.get_json()["message"]


def test_exige_as_duas_comissoes_quando_uma_e_informada(client):
    consignante_id = _criar_consignante(client)

    response = _criar_peca(client, consignante_id, comissao_loja=70)

    assert response.status_code == 400
    assert "duas comissões" in response.get_json()["message"]


def test_aceita_valor_numerico_como_texto(client):
    consignante_id = _criar_consignante(client)

    response = client.post(
        "/api/pecas",
        json={"consignante_id": consignante_id, "valor_venda": "4590"},
    )

    assert response.status_code == 201
    assert response.get_json()["data"]["valor_venda"] == 4590


def test_consignante_inexistente_retorna_404(client):
    response = client.post("/api/pecas", json={"consignante_id": 999, "valor_venda": 100})

    assert response.status_code == 404


def test_upload_de_foto_e_convertida_para_webp(client, app):
    consignante_id = _criar_consignante(client)

    response = client.post(
        "/api/pecas",
        data={
            "consignante_id": str(consignante_id),
            "valor_venda": "5000",
            "descricao": "Bolsa de couro",
            "foto": (_imagem_bytes(2000, 1000, "JPEG"), "bolsa.jpg"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 201
    foto_path = response.get_json()["data"]["foto_path"]
    assert foto_path is not None
    assert foto_path.startswith("products/")
    assert foto_path.endswith(".webp")

    caminho = Path(app.config["STORAGE_PATH"]) / foto_path
    assert caminho.is_file()

    with Image.open(caminho) as imagem:
        assert imagem.format == "WEBP"
        assert imagem.mode == "RGB"
        assert imagem.width == 1080
        assert imagem.height == 540


def test_foto_menor_que_1080_nao_e_ampliada(client, app):
    consignante_id = _criar_consignante(client)

    response = client.post(
        "/api/pecas",
        data={
            "consignante_id": str(consignante_id),
            "valor_venda": "5000",
            "foto": (_imagem_bytes(300, 200, "PNG"), "pequena.png"),
        },
        content_type="multipart/form-data",
    )

    foto_path = response.get_json()["data"]["foto_path"]
    with Image.open(Path(app.config["STORAGE_PATH"]) / foto_path) as imagem:
        assert imagem.size == (300, 200)


def test_rejeita_formato_de_foto_invalido(client):
    consignante_id = _criar_consignante(client)

    response = client.post(
        "/api/pecas",
        data={
            "consignante_id": str(consignante_id),
            "valor_venda": "5000",
            "foto": (BytesIO(b"gif"), "animacao.gif"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 400
    assert "JPG" in response.get_json()["message"]


def test_rejeita_imagem_falsa_com_extensao_permitida(client):
    consignante_id = _criar_consignante(client)

    response = client.post(
        "/api/pecas",
        data={
            "consignante_id": str(consignante_id),
            "valor_venda": "5000",
            "foto": (BytesIO(b"nao-e-uma-imagem"), "falsa.jpg"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 400
    assert "inválido" in response.get_json()["message"]


def test_lista_pesquisa_e_filtros(client):
    consignante_id = _criar_consignante(client)
    _criar_peca(client, consignante_id, descricao="Vestido azul")
    _criar_peca(
        client, consignante_id, descricao="Jaqueta jeans", marca="Levis"
    )

    todos = client.get("/api/pecas").get_json()["data"]
    assert len(todos) == 2

    busca = client.get("/api/pecas", query_string={"search": "levis"}).get_json()["data"]
    assert [peca["descricao"] for peca in busca] == ["Jaqueta jeans"]

    por_status = client.get(
        "/api/pecas", query_string={"status": "Disponivel"}
    ).get_json()["data"]
    assert len(por_status) == 2

    sem_resultado = client.get(
        "/api/pecas", query_string={"status": "Vendida"}
    ).get_json()["data"]
    assert sem_resultado == []


def test_lista_filtra_por_tipo_de_comissao(client):
    consignante_id = _criar_consignante(client)
    fixa_a = _criar_peca(
        client, consignante_id, descricao="Fixa A"
    ).get_json()["data"]
    _criar_peca(client, consignante_id, descricao="Fixa B")
    _criar_peca(
        client,
        consignante_id,
        descricao="Variavel 50",
        comissao_loja=50,
        comissao_consignante=50,
    )
    _criar_peca(
        client,
        consignante_id,
        descricao="Variavel 40",
        comissao_loja=40,
        comissao_consignante=60,
    )

    todas = client.get(
        "/api/pecas", query_string={"tipo_comissao": "todas"}
    ).get_json()["data"]
    assert len(todas) == 4

    fixas = client.get(
        "/api/pecas", query_string={"tipo_comissao": "fixa"}
    ).get_json()["data"]
    assert {peca["descricao"] for peca in fixas} == {"Fixa A", "Fixa B"}
    assert all(
        peca["comissao_loja"] == 65 and peca["comissao_consignante"] == 35
        for peca in fixas
    )

    variaveis = client.get(
        "/api/pecas", query_string={"tipo_comissao": "variavel"}
    ).get_json()["data"]
    assert {peca["descricao"] for peca in variaveis} == {
        "Variavel 50",
        "Variavel 40",
    }

    client.put(f"/api/pecas/{fixa_a['id']}", json={"status": "Vendida"})
    fixas_disponiveis = client.get(
        "/api/pecas",
        query_string={"tipo_comissao": "fixa", "status": "Disponivel"},
    ).get_json()["data"]
    assert [peca["descricao"] for peca in fixas_disponiveis] == ["Fixa B"]

    busca = client.get(
        "/api/pecas",
        query_string={"tipo_comissao": "variavel", "search": "40"},
    ).get_json()["data"]
    assert [peca["descricao"] for peca in busca] == ["Variavel 40"]

    sem_parametro = client.get("/api/pecas").get_json()["data"]
    assert len(sem_parametro) == 4


def test_tipo_comissao_invalido_retorna_400(client):
    response = client.get(
        "/api/pecas", query_string={"tipo_comissao": "qualquer"}
    )

    assert response.status_code == 400
    assert "comissão" in response.get_json()["message"].lower()


def test_busca_por_nome_da_consignante(client):
    maria_id = _criar_consignante(client)
    carlos_id = _criar_consignante_extra(
        client, "Carlos Eduardo", "987.654.321-00"
    )

    peca_maria = _criar_peca(
        client, maria_id, descricao="Vestido floral"
    ).get_json()["data"]
    peca_carlos_1 = _criar_peca(
        client, carlos_id, descricao="Camisa polo"
    ).get_json()["data"]
    peca_carlos_2 = _criar_peca(
        client, carlos_id, descricao="Jaqueta jeans"
    ).get_json()["data"]

    completo = client.get(
        "/api/pecas", query_string={"search": "CARLOS EDUARDO"}
    ).get_json()["data"]
    assert {peca["id"] for peca in completo} == {
        peca_carlos_1["id"],
        peca_carlos_2["id"],
    }

    parcial = client.get(
        "/api/pecas", query_string={"search": "carlos"}
    ).get_json()["data"]
    assert len(parcial) == 2
    assert len({peca["id"] for peca in parcial}) == 2

    maria = client.get(
        "/api/pecas", query_string={"search": "maria"}
    ).get_json()["data"]
    assert [peca["id"] for peca in maria] == [peca_maria["id"]]

    disponiveis = client.get(
        "/api/pecas",
        query_string={"search": "carlos", "status": "Disponivel"},
    ).get_json()["data"]
    assert {peca["id"] for peca in disponiveis} == {
        peca_carlos_1["id"],
        peca_carlos_2["id"],
    }


def test_busca_consignante_com_status_disponivel(client):
    carlos_id = _criar_consignante_extra(
        client, "Carlos Eduardo", "987.654.321-00"
    )
    disponivel = _criar_peca(
        client, carlos_id, descricao="Camisa disponivel"
    ).get_json()["data"]
    vendida = _criar_peca(
        client, carlos_id, descricao="Camisa vendida"
    ).get_json()["data"]

    venda = client.post(
        "/api/vendas",
        json={
            "peca_ids": [vendida["id"]],
            "pagamentos": [
                {"forma_pagamento": "Pix", "valor": vendida["valor_venda"]}
            ],
        },
    )
    assert venda.status_code == 201

    resultados = client.get(
        "/api/pecas",
        query_string={"search": "carlos", "status": "Disponivel"},
    ).get_json()["data"]
    assert [peca["id"] for peca in resultados] == [disponivel["id"]]


def test_busca_preserva_codigo_descricao_e_marca(client):
    consignante_id = _criar_consignante(client)
    alvo = _criar_peca(
        client,
        consignante_id,
        descricao="Vestido azul",
        marca="Levis",
    ).get_json()["data"]
    _criar_peca(client, consignante_id, descricao="Jaqueta jeans")

    por_codigo = client.get(
        "/api/pecas", query_string={"search": alvo["codigo"]}
    ).get_json()["data"]
    assert [peca["id"] for peca in por_codigo] == [alvo["id"]]

    por_descricao = client.get(
        "/api/pecas", query_string={"search": "vestido"}
    ).get_json()["data"]
    assert [peca["id"] for peca in por_descricao] == [alvo["id"]]

    por_marca = client.get(
        "/api/pecas", query_string={"search": "levis"}
    ).get_json()["data"]
    assert [peca["id"] for peca in por_marca] == [alvo["id"]]


def test_obtem_e_atualiza_peca(client):
    consignante_id = _criar_consignante(client)
    peca_id = _criar_peca(client, consignante_id).get_json()["data"]["id"]

    obtida = client.get(f"/api/pecas/{peca_id}")
    assert obtida.status_code == 200
    assert obtida.get_json()["data"]["id"] == peca_id

    atualizada = client.put(
        f"/api/pecas/{peca_id}",
        json={"valor_venda": 3200, "comissao_loja": 70, "comissao_consignante": 30},
    )

    assert atualizada.status_code == 200
    dados = atualizada.get_json()["data"]
    assert dados["valor_venda"] == 3200
    assert dados["comissao_loja"] == 70
    assert dados["comissao_consignante"] == 30

    assert client.get("/api/pecas/9999").status_code == 404


def test_atualizacao_sem_campos_validos_retorna_400(client):
    consignante_id = _criar_consignante(client)
    peca_id = _criar_peca(client, consignante_id).get_json()["data"]["id"]

    response = client.put(f"/api/pecas/{peca_id}", json={"campo_qualquer": 1})

    assert response.status_code == 400


def test_exclui_peca_e_remove_foto(client, app):
    consignante_id = _criar_consignante(client)
    criada = client.post(
        "/api/pecas",
        data={
            "consignante_id": str(consignante_id),
            "valor_venda": "5000",
            "foto": (_imagem_bytes(400, 300, "PNG"), "peca.png"),
        },
        content_type="multipart/form-data",
    ).get_json()["data"]

    caminho = Path(app.config["STORAGE_PATH"]) / criada["foto_path"]
    assert caminho.is_file()

    response = client.delete(f"/api/pecas/{criada['id']}")

    assert response.status_code == 200
    assert not caminho.exists()
    assert client.get(f"/api/pecas/{criada['id']}").status_code == 404


def test_rn04_impede_exclusao_de_peca_vendida(client):
    consignante_id = _criar_consignante(client)
    peca = _criar_peca(client, consignante_id, valor=5000).get_json()["data"]

    venda = client.post(
        "/api/vendas",
        json={
            "peca_ids": [peca["id"]],
            "pagamentos": [{"forma_pagamento": "Pix", "valor": 5000}],
        },
    )
    assert venda.status_code == 201

    response = client.delete(f"/api/pecas/{peca['id']}")

    assert response.status_code == 409
    assert "rn-04" in response.get_json()["message"].lower()

from app.extensions import db
from app.models.consignante import Consignante
from app.models.peca import Peca

CONSIGNANTE = {
    "nome": "Maria Silva",
    "cpf": "123.456.789-00",
    "telefone": "(11) 99999-0000",
    "email": "maria@example.com",
    "endereco": "Rua das Flores, 10",
}


def _criar(client, **alteracoes):
    payload = {**CONSIGNANTE, **alteracoes}
    return client.post("/api/consignantes", json=payload)


def test_cria_consignante(client):
    response = _criar(client)

    assert response.status_code == 201
    body = response.get_json()
    assert body["status"] == "success"
    assert body["data"]["id"] > 0
    assert body["data"]["nome"] == "Maria Silva"
    assert body["data"]["created_at"] is not None


def test_rejeita_cpf_duplicado(client):
    _criar(client)
    response = _criar(client, nome="Outra Maria")

    assert response.status_code == 409
    assert response.get_json()["status"] == "error"
    assert "cpf" in response.get_json()["message"].lower()


def test_exige_campos_obrigatorios(client):
    response = client.post("/api/consignantes", json={"nome": "Sem CPF"})

    assert response.status_code == 400
    assert "cpf" in response.get_json()["message"].lower()


def test_lista_e_pesquisa(client):
    _criar(client)
    _criar(client, nome="Joana Souza", cpf="987.654.321-00", email="joana@example.com")

    todos = client.get("/api/consignantes")
    assert todos.status_code == 200
    assert len(todos.get_json()["data"]) == 2

    por_nome = client.get("/api/consignantes", query_string={"search": "joana"})
    assert [item["nome"] for item in por_nome.get_json()["data"]] == ["Joana Souza"]

    por_cpf = client.get("/api/consignantes", query_string={"search": "987.654"})
    assert len(por_cpf.get_json()["data"]) == 1


def test_obtem_consignante_e_retorna_404(client):
    consignante_id = _criar(client).get_json()["data"]["id"]

    encontrada = client.get(f"/api/consignantes/{consignante_id}")
    assert encontrada.status_code == 200
    assert encontrada.get_json()["data"]["id"] == consignante_id

    inexistente = client.get("/api/consignantes/9999")
    assert inexistente.status_code == 404
    assert inexistente.get_json()["status"] == "error"


def test_atualiza_consignante(client):
    consignante_id = _criar(client).get_json()["data"]["id"]

    response = client.put(
        f"/api/consignantes/{consignante_id}",
        json={"telefone": "(11) 98888-1111", "endereco": "Novo endereço"},
    )

    assert response.status_code == 200
    body = response.get_json()["data"]
    assert body["telefone"] == "(11) 98888-1111"
    assert body["endereco"] == "Novo endereço"
    assert body["nome"] == "Maria Silva"


def test_atualizacao_nao_permite_cpf_de_outra_consignante(client):
    _criar(client)
    outra_id = _criar(
        client, nome="Joana", cpf="987.654.321-00", email="joana@example.com"
    ).get_json()["data"]["id"]

    response = client.put(
        f"/api/consignantes/{outra_id}", json={"cpf": "123.456.789-00"}
    )

    assert response.status_code == 409


def test_exclui_consignante_sem_pecas(client):
    consignante_id = _criar(client).get_json()["data"]["id"]

    response = client.delete(f"/api/consignantes/{consignante_id}")

    assert response.status_code == 200
    assert db.session.get(Consignante, consignante_id) is None


def test_rn05_impede_exclusao_com_pecas(client):
    consignante_id = _criar(client).get_json()["data"]["id"]
    consignante = db.session.get(Consignante, consignante_id)
    db.session.add(
        Peca(
            codigo="CG-0001",
            consignante=consignante,
            descricao="Vestido",
            valor_venda=5000,
        )
    )
    db.session.commit()

    bloqueada = client.delete(f"/api/consignantes/{consignante_id}")
    assert bloqueada.status_code == 409
    assert "rn-05" in bloqueada.get_json()["message"].lower()
    assert db.session.get(Consignante, consignante_id) is not None


def test_rota_inexistente_retorna_json_padronizado(client):
    response = client.get("/api/nao-existe")

    assert response.status_code == 404
    assert response.get_json() == {
        "status": "error",
        "message": "Recurso não encontrado.",
    }

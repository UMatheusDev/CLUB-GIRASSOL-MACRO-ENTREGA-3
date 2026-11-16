from flask_jwt_extended import decode_token


def _criar_admin(client):
    return client.post(
        "/api/users/setup", json={"username": "admin", "password": "senha-segura"}
    )


def test_login_retorna_token_jwt(anon_client, app):
    assert _criar_admin(anon_client).status_code == 201

    response = anon_client.post(
        "/api/auth/login", json={"username": "admin", "password": "senha-segura"}
    )

    assert response.status_code == 200
    dados = response.get_json()["data"]
    assert dados["token_type"] == "Bearer"
    assert dados["expires_in"] == 8 * 3600
    assert dados["user"]["username"] == "admin"
    assert "password_hash" not in dados["user"]

    payload = decode_token(dados["access_token"])
    assert payload["sub"] == "1"
    assert payload["username"] == "admin"


def test_login_rejeita_senha_incorreta(anon_client):
    _criar_admin(anon_client)

    response = anon_client.post(
        "/api/auth/login", json={"username": "admin", "password": "senha-errada"}
    )

    assert response.status_code == 401
    assert response.get_json()["status"] == "error"
    assert "inválidos" in response.get_json()["message"]


def test_login_exige_usuario_e_senha(anon_client):
    response = anon_client.post("/api/auth/login", json={"username": "admin"})

    assert response.status_code == 400


def test_rotas_protegidas_sem_token(anon_client):
    for metodo, rota in (
        ("get", "/api/consignantes"),
        ("get", "/api/pecas"),
        ("post", "/api/vendas"),
    ):
        response = getattr(anon_client, metodo)(rota, json={})
        assert response.status_code == 401, rota
        assert response.get_json()["status"] == "error"


def test_token_invalido_retorna_401(anon_client):
    response = anon_client.get(
        "/api/consignantes", headers={"Authorization": "Bearer token-invalido"}
    )

    assert response.status_code == 401
    assert "inválido" in response.get_json()["message"].lower()


def test_rota_protegida_com_token_valido(anon_client, app):
    _criar_admin(anon_client)
    login = anon_client.post(
        "/api/auth/login", json={"username": "admin", "password": "senha-segura"}
    )
    token = login.get_json()["data"]["access_token"]

    response = anon_client.get(
        "/api/consignantes", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.get_json()["data"] == []


def test_health_permanece_publico(anon_client):
    assert anon_client.get("/api/health").status_code == 200


def test_setup_bloqueado_apos_primeiro_administrador(anon_client):
    primeiro = _criar_admin(anon_client)
    assert primeiro.status_code == 201

    segundo = anon_client.post(
        "/api/users/setup", json={"username": "invasor", "password": "senha-nova"}
    )

    assert segundo.status_code == 409
    assert "configuração inicial" in segundo.get_json()["message"].lower()


def test_setup_bloqueado_mesmo_com_token_valido(client, anon_client):
    _criar_admin(anon_client)

    response = client.post(
        "/api/users/setup", json={"username": "outro", "password": "senha-nova"}
    )

    assert response.status_code == 409

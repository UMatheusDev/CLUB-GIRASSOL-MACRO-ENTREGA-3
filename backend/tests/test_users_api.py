from werkzeug.security import check_password_hash

from app.extensions import db
from app.models.user import User


def test_cria_primeiro_administrador(client):
    response = client.post(
        "/api/users/setup", json={"username": "admin", "password": "senha-segura"}
    )

    assert response.status_code == 201
    body = response.get_json()
    assert body["status"] == "success"
    assert body["data"]["username"] == "admin"
    assert "password" not in body["data"]
    assert "password_hash" not in body["data"]

    user = db.session.query(User).one()
    assert user.password_hash != "senha-segura"
    assert check_password_hash(user.password_hash, "senha-segura")


def test_rejeita_segundo_administrador(client):
    client.post("/api/users/setup", json={"username": "admin", "password": "senha-segura"})

    response = client.post(
        "/api/users/setup", json={"username": "outro", "password": "outra-senha"}
    )

    assert response.status_code == 409
    body = response.get_json()
    assert body["status"] == "error"
    assert "administrador" in body["message"].lower()
    assert db.session.query(User).count() == 1


def test_valida_campos_obrigatorios_e_tamanho_da_senha(client):
    sem_username = client.post("/api/users/setup", json={"password": "senha-segura"})
    assert sem_username.status_code == 400

    senha_curta = client.post(
        "/api/users/setup", json={"username": "admin", "password": "123"}
    )
    assert senha_curta.status_code == 400

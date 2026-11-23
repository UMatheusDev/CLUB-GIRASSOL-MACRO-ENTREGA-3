import sqlite3
from io import BytesIO
from pathlib import Path

import pytest
from flask.testing import FlaskClient
from flask_jwt_extended import create_access_token
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app import create_app
from app.extensions import db
from app.models import Consignante
from app.services.backup_service import BackupService
from app.utils.errors import BackupError


class BackupClient(FlaskClient):
    def __init__(self, *args, token: str | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.token = token

    def open(self, *args, **kwargs):
        headers = dict(kwargs.pop("headers", None) or {})
        if self.token and "Authorization" not in headers:
            headers["Authorization"] = f"Bearer {self.token}"
        return super().open(*args, **kwargs, headers=headers)


@pytest.fixture()
def backup_app(tmp_path):
    caminho_banco = tmp_path / "club_girassol.db"
    application = create_app(
        "testing",
        {
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{caminho_banco.as_posix()}",
            "BACKUP_PATH": str(tmp_path / "backups"),
        },
    )
    application.test_client_class = BackupClient

    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()


@pytest.fixture()
def client(backup_app):
    token = create_access_token(identity="qa")
    return backup_app.test_client(token=token)


@pytest.fixture()
def anon_client(backup_app):
    return backup_app.test_client()


def _criar_consignante_atual(client, nome: str = "Atual") -> int:
    response = client.post(
        "/api/consignantes", json={"nome": nome, "cpf": "123.456.789-00"}
    )
    assert response.status_code == 201
    return response.get_json()["data"]["id"]


def _criar_banco_para_upload(tmp_path: Path, nome: str) -> Path:
    from app.core.database import Base
    from app import models  # noqa: F401  (registra as tabelas)

    caminho = tmp_path / f"upload_{nome}.db"
    engine = create_engine(f"sqlite:///{caminho.as_posix()}")
    Base.metadata.create_all(engine)
    with Session(engine) as sessao:
        sessao.add(Consignante(nome=nome, cpf="987.654.321-00"))
        sessao.commit()
    engine.dispose()
    return caminho


def _enviar_restauracao(client, caminho: Path, nome_arquivo: str = "backup.db"):
    return client.post(
        "/api/backups/restore",
        data={"arquivo": (BytesIO(caminho.read_bytes()), nome_arquivo)},
        content_type="multipart/form-data",
    )


def _nomes_backups(client) -> list[str]:
    return [item["nome"] for item in client.get("/api/backups").get_json()["data"]]


def test_cria_backup_manual_e_lista(client, backup_app):
    response = client.post("/api/backups")

    assert response.status_code == 201
    backup = response.get_json()["data"]
    assert backup["tipo"] == "manual"
    assert backup["nome"].startswith("club_girassol_manual_")
    assert backup["nome"].endswith(".db")
    assert backup["tamanho_bytes"] > 0

    listagem = client.get("/api/backups").get_json()["data"]
    assert [item["nome"] for item in listagem] == [backup["nome"]]

    arquivo = Path(backup_app.config["BACKUP_PATH"]) / backup["nome"]
    assert arquivo.is_file()

    with sqlite3.connect(arquivo) as conexao:
        assert conexao.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


def test_retencao_mantem_apenas_tres_backups(client, backup_app):
    nomes = [client.post("/api/backups").get_json()["data"]["nome"] for _ in range(4)]

    restantes = _nomes_backups(client)

    assert len(restantes) == 3
    assert nomes[0] not in restantes
    assert not (
        Path(backup_app.config["BACKUP_PATH"]) / nomes[0]
    ).exists()
    assert set(nomes[1:]) == set(restantes)


def test_backup_diario_cria_apenas_um_por_dia(backup_app):
    servico = BackupService()

    primeiro = servico.criar_backup_diario()
    segundo = servico.criar_backup_diario()

    assert primeiro is not None
    assert primeiro["tipo"] == "automatico"
    assert segundo is None
    automaticos = [
        item for item in servico.listar() if item["tipo"] == "automatico"
    ]
    assert len(automaticos) == 1


def test_cli_backup(backup_app):
    runner = backup_app.test_cli_runner()

    resultado = runner.invoke(args=["backup-db"])

    assert resultado.exit_code == 0
    assert "Backup criado" in resultado.output


def test_restaura_banco_valido_criando_backup_de_seguranca(
    client, backup_app, tmp_path
):
    _criar_consignante_atual(client)
    upload = _criar_banco_para_upload(tmp_path, "Restaurada")

    response = _enviar_restauracao(client, upload)

    assert response.status_code == 200
    dados = response.get_json()["data"]
    seguranca = dados["backup_seguranca"]
    assert seguranca["tipo"] == "seguranca"
    assert seguranca["nome"].startswith("club_girassol_pre_restore_")
    assert (
        Path(backup_app.config["BACKUP_PATH"]) / seguranca["nome"]
    ).is_file()

    consignantes = client.get("/api/consignantes").get_json()["data"]
    assert [item["nome"] for item in consignantes] == ["Restaurada"]

    banco_atual = Path(
        backup_app.config["SQLALCHEMY_DATABASE_URI"].replace("sqlite:///", "")
    )
    with sqlite3.connect(banco_atual) as conexao:
        assert conexao.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


def test_rejeita_arquivo_de_texto_renomeado(client):
    _criar_consignante_atual(client)

    response = client.post(
        "/api/backups/restore",
        data={"arquivo": (BytesIO(b"isto nao e um banco"), "falso.db")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 400
    assert "inválido" in response.get_json()["message"]
    assert _nomes_backups(client) == []
    assert client.get("/api/consignantes").get_json()["data"][0]["nome"] == "Atual"


def test_rejeita_extensao_diferente_de_db(client):
    response = client.post(
        "/api/backups/restore",
        data={"arquivo": (BytesIO(b"qualquer coisa"), "arquivo.txt")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 400
    assert ".db" in response.get_json()["message"]


def test_rejeita_sqlite_sem_tabelas_do_sistema(client, tmp_path):
    caminho = tmp_path / "outro.db"
    with sqlite3.connect(caminho) as conexao:
        conexao.execute("CREATE TABLE foo (id INTEGER)")
        conexao.commit()

    response = _enviar_restauracao(client, caminho)

    assert response.status_code == 400
    assert "Club Girassol" in response.get_json()["message"]
    assert _nomes_backups(client) == []


def test_aborta_restauracao_se_backup_de_seguranca_falhar(
    client, monkeypatch, tmp_path
):
    _criar_consignante_atual(client)
    upload = _criar_banco_para_upload(tmp_path, "Nao Deve Entrar")

    def falhar(self):
        raise BackupError("Disco cheio ao criar backup de segurança.")

    monkeypatch.setattr(BackupService, "criar_backup_seguranca", falhar)

    response = _enviar_restauracao(client, upload)

    assert response.status_code == 500
    assert "segurança" in response.get_json()["message"]
    consignantes = client.get("/api/consignantes").get_json()["data"]
    assert [item["nome"] for item in consignantes] == ["Atual"]


def test_restauracao_com_conexao_ativa_do_sqlalchemy(client, tmp_path):
    _criar_consignante_atual(client)
    db.session.execute(select(Consignante.id)).all()
    assert db.session.connection() is not None

    upload = _criar_banco_para_upload(tmp_path, "Apos Lock")

    response = _enviar_restauracao(client, upload)

    assert response.status_code == 200
    consignantes = client.get("/api/consignantes").get_json()["data"]
    assert [item["nome"] for item in consignantes] == ["Apos Lock"]


def test_backup_de_seguranca_nao_entra_na_retencao(client, tmp_path):
    for _ in range(3):
        client.post("/api/backups")

    _criar_consignante_atual(client)
    assert _enviar_restauracao(
        client, _criar_banco_para_upload(tmp_path, "Restaurada")
    ).status_code == 200

    tipos = [item["tipo"] for item in client.get("/api/backups").get_json()["data"]]
    assert tipos.count("seguranca") == 1
    assert tipos.count("manual") == 3

    client.post("/api/backups")

    tipos = [item["tipo"] for item in client.get("/api/backups").get_json()["data"]]
    assert tipos.count("seguranca") == 1
    assert tipos.count("manual") == 3


def test_backups_exigem_autenticacao(anon_client):
    assert anon_client.get("/api/backups").status_code == 401
    assert anon_client.post("/api/backups").status_code == 401


def test_listagem_ignora_arquivos_nao_gerenciados(client, backup_app):
    pasta = Path(backup_app.config["BACKUP_PATH"])
    pasta.mkdir(parents=True, exist_ok=True)
    pre_promocao = pasta / "club_girassol_pre_promocoes_20260101_000000.db"
    avulso = pasta / "avulso.db"
    pre_promocao.write_bytes(b"arquivo nao gerenciado")
    avulso.write_bytes(b"arquivo avulso")

    manual = client.post("/api/backups").get_json()["data"]

    nomes = _nomes_backups(client)
    assert nomes == [manual["nome"]]
    assert pre_promocao.exists()
    assert avulso.exists()


def test_reconhece_backup_seguranca_legado(client, backup_app):
    pasta = Path(backup_app.config["BACKUP_PATH"])
    pasta.mkdir(parents=True, exist_ok=True)
    legado = pasta / "seguranca_pre_restore_20260101_000000.db"
    legado.write_bytes(b"backup de seguranca legado")

    itens = client.get("/api/backups").get_json()["data"]
    item = next(item for item in itens if item["nome"] == legado.name)
    assert item["tipo"] == "seguranca"

    for _ in range(4):
        client.post("/api/backups")

    assert legado.exists()
    assert any(
        item["nome"] == legado.name
        for item in client.get("/api/backups").get_json()["data"]
    )


def test_retencao_manual_e_automatica_separadas(backup_app):
    servico = BackupService()

    for _ in range(3):
        servico.criar_backup()
    for _ in range(3):
        servico.criar_backup(automatico=True)
    servico.criar_backup()

    itens = servico.listar()
    assert sum(1 for item in itens if item["tipo"] == "manual") == 3
    assert sum(1 for item in itens if item["tipo"] == "automatico") == 3

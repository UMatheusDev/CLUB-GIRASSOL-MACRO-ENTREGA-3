import re
import sqlite3
import time
from pathlib import Path

import pytest
from flask.testing import FlaskClient
from flask_jwt_extended import create_access_token

from app import create_app
from app.extensions import db
from app.services.backup_service import BackupService
from app.services.google_drive_service import (
    GoogleDriveService,
    GoogleDriveSyncError,
)


class AuthClient(FlaskClient):
    def __init__(self, *args, token: str | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.token = token

    def open(self, *args, **kwargs):
        headers = dict(kwargs.pop("headers", None) or {})
        if self.token and "Authorization" not in headers:
            headers["Authorization"] = f"Bearer {self.token}"
        return super().open(*args, **kwargs, headers=headers)


class FakeRequest:
    def __init__(self, resultado=None, erro: Exception | None = None):
        self._resultado = resultado
        self._erro = erro

    def execute(self):
        if self._erro:
            raise self._erro
        return self._resultado


class FakeFiles:
    def __init__(self, falhar_ao_criar: bool = False):
        self.armazenados: dict[str, str] = {}
        self.enviados: list[str] = []
        self.falhar_ao_criar = falhar_ao_criar
        self._contador = 0

    def list(self, q: str, fields: str, pageSize: int):
        encontrado = re.search(r"name = '((?:[^'\\]|\\.)*)'", q)
        nome = encontrado.group(1).replace("\\'", "'") if encontrado else None
        arquivos = [
            {"id": file_id, "name": arquivo, "size": "0"}
            for arquivo, file_id in self.armazenados.items()
            if nome is None or arquivo == nome
        ]
        return FakeRequest({"files": arquivos})

    def create(self, body: dict, media_body, fields: str):
        if self.falhar_ao_criar:
            raise TimeoutError("timeout simulado no Google Drive")
        self._contador += 1
        file_id = f"drive-{self._contador}"
        self.armazenados[body["name"]] = file_id
        self.enviados.append(body["name"])
        return FakeRequest({"id": file_id})

    def update(self, fileId: str, media_body, fields: str):
        self.enviados.append(fileId)
        return FakeRequest({"id": fileId})


class FakeDrive:
    def __init__(self, falhar_ao_criar: bool = False):
        self._files = FakeFiles(falhar_ao_criar=falhar_ao_criar)

    def files(self):
        return self._files


class BackupVazio:
    def __init__(self, diretorio: Path, nome: str = "vazio.db"):
        self.diretorio = diretorio
        self.nome = nome
        self.diretorio.mkdir(parents=True, exist_ok=True)

    def criar_backup(self):
        (self.diretorio / self.nome).write_bytes(b"")
        return {
            "nome": self.nome,
            "tamanho_bytes": 0,
            "criado_em": "2026-11-16T00:00:00+00:00",
            "tipo": "manual",
        }


@pytest.fixture()
def drive_app(tmp_path):
    storage = tmp_path / "storage"
    (storage / "products").mkdir(parents=True)
    token = tmp_path / "token.json"
    token.write_text("{}", encoding="utf-8")

    application = create_app(
        "testing",
        {
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'db.sqlite').as_posix()}",
            "BACKUP_PATH": str(tmp_path / "backups"),
            "STORAGE_PATH": str(storage),
            "GOOGLE_DRIVE_FOLDER_ID": "folder-test",
            "GOOGLE_DRIVE_TOKEN_FILE": str(token),
            "GOOGLE_DRIVE_CREDENTIALS_FILE": str(tmp_path / "sem_service_account.json"),
            "GOOGLE_DRIVE_MANIFEST_PATH": str(tmp_path / "manifest.json"),
            "GOOGLE_DRIVE_AUTO_SYNC": False,
            "GOOGLE_DRIVE_SYNC_ON_STARTUP": False,
        },
    )
    application.test_client_class = AuthClient

    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()


@pytest.fixture()
def client(drive_app):
    token = create_access_token(identity="qa-drive")
    return drive_app.test_client(token=token)


@pytest.fixture()
def anon_client(drive_app):
    return drive_app.test_client()


def _aguardar_status(client, timeout: float = 4.0) -> dict:
    limite = time.time() + timeout
    status = client.get("/api/google-drive/status").get_json()["data"]
    while time.time() < limite and status["estado"] == "sincronizando":
        time.sleep(0.05)
        status = client.get("/api/google-drive/status").get_json()["data"]
    return status


def _servico(drive_app, drive, photos_dir=None):
    return GoogleDriveService(
        drive=drive,
        backup_service=BackupService(),
        photos_dir=photos_dir or (Path(drive_app.config["STORAGE_PATH"]) / "products"),
        manifest_path=Path(drive_app.config["GOOGLE_DRIVE_MANIFEST_PATH"]),
    )


def test_envia_banco_e_fotos_com_diferencial(drive_app):
    produtos = Path(drive_app.config["STORAGE_PATH"]) / "products"
    (produtos / "a.webp").write_bytes(b"foto-a")
    (produtos / "b.webp").write_bytes(b"foto-b")
    drive = FakeDrive()
    servico = _servico(drive_app, drive)

    primeiro = servico.sincronizar()

    assert primeiro["banco"]["tamanho_bytes"] > 0
    assert primeiro["fotos"]["total"] == 2
    assert primeiro["fotos"]["enviadas"] == 2
    assert "a.webp" in drive.files().enviados
    assert "b.webp" in drive.files().enviados

    segundo = servico.sincronizar()

    assert segundo["fotos"]["enviadas"] == 0
    assert segundo["fotos"]["ignoradas"] == 2

    (produtos / "b.webp").write_bytes(b"foto-b-alterada")
    terceiro = servico.sincronizar()

    assert terceiro["fotos"]["enviadas"] == 1
    assert terceiro["fotos"]["ignoradas"] == 1


def test_fotos_vazias_nao_sobrescrevem_nuvem(drive_app):
    drive = FakeDrive()
    servico = _servico(drive_app, drive)

    resultado = servico.sincronizar()

    assert resultado["fotos"]["ignorado"] is True
    assert resultado["fotos"]["enviadas"] == 0
    assert resultado["fotos"]["total"] == 0
    assert not any(nome.endswith(".webp") for nome in drive.files().enviados)


def test_rn15_backup_vazio_nao_e_enviado(drive_app, tmp_path):
    drive = FakeDrive()
    servico = GoogleDriveService(
        drive=drive,
        backup_service=BackupVazio(tmp_path / "backups"),
        photos_dir=tmp_path / "storage" / "products",
        manifest_path=tmp_path / "manifest.json",
    )

    with pytest.raises(GoogleDriveSyncError, match="RN-15"):
        servico.sincronizar()

    assert drive.files().enviados == []


def test_rn15_backup_corrompido_nao_e_enviado(drive_app, tmp_path):
    class BackupCorrompido(BackupVazio):
        def criar_backup(self):
            (self.diretorio / self.nome).write_bytes(b"nao e sqlite")
            return {
                "nome": self.nome,
                "tamanho_bytes": 11,
                "criado_em": "2026-11-16T00:00:00+00:00",
                "tipo": "manual",
            }

    drive = FakeDrive()
    servico = GoogleDriveService(
        drive=drive,
        backup_service=BackupCorrompido(tmp_path / "backups"),
        photos_dir=tmp_path / "storage" / "products",
        manifest_path=tmp_path / "manifest.json",
    )

    with pytest.raises(GoogleDriveSyncError, match="RN-15"):
        servico.sincronizar()

    assert drive.files().enviados == []


def test_falha_de_rede_controlada(drive_app):
    drive = FakeDrive(falhar_ao_criar=True)
    servico = _servico(drive_app, drive)

    with pytest.raises(GoogleDriveSyncError, match="comunicação"):
        servico.sincronizar()


def test_status_inicial_e_requer_autenticacao(client, anon_client):
    assert anon_client.get("/api/google-drive/status").status_code == 401
    assert anon_client.post("/api/google-drive/sync").status_code == 401

    status = client.get("/api/google-drive/status").get_json()["data"]

    assert status["configurado"] is True
    assert status["estado"] == "pronto"
    assert status["banco"] is None


def test_credenciais_ausentes_nao_quebram_backend(client, drive_app):
    drive_app.config["GOOGLE_DRIVE_TOKEN_FILE"] = str(
        Path(drive_app.config["BACKUP_PATH"]).parent / "inexistente.json"
    )

    status = client.get("/api/google-drive/status").get_json()["data"]
    assert status["configurado"] is False
    assert status["estado"] == "nao_configurado"

    resposta = client.post("/api/google-drive/sync")
    assert resposta.status_code == 400
    assert "não configurado" in resposta.get_json()["message"]


def test_credenciais_invalidas_geram_status_de_erro(client, drive_app):
    Path(drive_app.config["GOOGLE_DRIVE_TOKEN_FILE"]).write_text(
        "isto nao e json", encoding="utf-8"
    )

    resposta = client.post("/api/google-drive/sync")
    assert resposta.status_code == 202

    status = _aguardar_status(client)
    assert status["estado"] == "erro"
    assert "credenciais" in status["erro"].lower()
    assert client.get("/api/health").status_code == 200


def test_falha_em_background_reflete_no_status(client, monkeypatch):
    def falhar(self):
        raise GoogleDriveSyncError("timeout simulado na rede")

    monkeypatch.setattr(GoogleDriveService, "sincronizar", falhar)

    resposta = client.post("/api/google-drive/sync")
    assert resposta.status_code == 202

    status = _aguardar_status(client)
    assert status["estado"] == "erro"
    assert "timeout" in status["erro"].lower()
    assert client.get("/api/health").status_code == 200


def test_sincronizacao_concorrente_retorna_409(client, monkeypatch):
    def sincronizar_lento(self):
        time.sleep(0.4)
        return {
            "banco": {
                "nome": "backup.db",
                "tamanho_bytes": 10,
                "enviado_em": "2026-11-16T00:00:00+00:00",
            },
            "fotos": {
                "total": 0,
                "enviadas": 0,
                "ignoradas": 0,
                "tamanho_bytes": 0,
                "ignorado": True,
                "motivo": None,
            },
        }

    monkeypatch.setattr(GoogleDriveService, "sincronizar", sincronizar_lento)

    primeira = client.post("/api/google-drive/sync")
    segunda = client.post("/api/google-drive/sync")

    assert primeira.status_code == 202
    assert segunda.status_code == 409
    assert "andamento" in segunda.get_json()["message"]

    status = _aguardar_status(client)
    assert status["estado"] == "sucesso"
    assert status["banco"]["nome"] == "backup.db"
    assert status["ultimo_sucesso_em"] is not None


def test_banco_local_permanece_integro_apos_sync(drive_app):
    drive = FakeDrive()
    servico = _servico(drive_app, drive)
    servico.sincronizar()

    caminho = Path(
        drive_app.config["SQLALCHEMY_DATABASE_URI"].replace("sqlite:///", "")
    )
    with sqlite3.connect(caminho) as conexao:
        assert conexao.execute("PRAGMA integrity_check").fetchone()[0] == "ok"

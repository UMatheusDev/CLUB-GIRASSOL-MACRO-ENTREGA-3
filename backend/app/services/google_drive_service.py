import hashlib
import json
import sqlite3
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from flask import current_app
from google.oauth2 import service_account
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from app.services.backup_service import BackupService
from app.utils.errors import BackupError, BusinessRuleError, ValidationError

SCOPES = ["https://www.googleapis.com/auth/drive.file"]
EXTENSOES_FOTO = {".webp", ".jpg", ".jpeg", ".png"}


class GoogleDriveError(Exception):
    """Erro base da integração com o Google Drive."""


class GoogleDriveConfigError(GoogleDriveError):
    """Credenciais ou configuração ausentes/inválidas."""


class GoogleDriveSyncError(GoogleDriveError):
    """Falha durante o envio ou processamento do pacote."""


def _agora_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class GoogleDriveService:
    """Envia banco e fotos ao Google Drive sem depender da interface local."""

    def __init__(
        self,
        drive=None,
        backup_service: BackupService | None = None,
        photos_dir: str | Path | None = None,
        manifest_path: str | Path | None = None,
    ) -> None:
        self._drive = drive
        self.backup_service = backup_service or BackupService()
        self._photos_dir = Path(photos_dir) if photos_dir else None
        self._manifest_path = Path(manifest_path) if manifest_path else None

    # ------------------------------------------------------------------ config
    @property
    def folder_id(self) -> str:
        return str(current_app.config.get("GOOGLE_DRIVE_FOLDER_ID", "")).strip()

    @staticmethod
    def _caminho_config(valor: str) -> Path:
        caminho = Path(valor)
        if caminho.is_absolute():
            return caminho
        return Path(current_app.root_path).parent / caminho

    def configurado(self) -> bool:
        if not self.folder_id:
            return False

        token = self._caminho_config(
            str(current_app.config.get("GOOGLE_DRIVE_TOKEN_FILE", ""))
        )
        credenciais = self._caminho_config(
            str(current_app.config.get("GOOGLE_DRIVE_CREDENTIALS_FILE", ""))
        )
        return token.is_file() or credenciais.is_file()

    def _criar_cliente(self):
        token = self._caminho_config(
            str(current_app.config.get("GOOGLE_DRIVE_TOKEN_FILE", ""))
        )
        credenciais = self._caminho_config(
            str(current_app.config.get("GOOGLE_DRIVE_CREDENTIALS_FILE", ""))
        )

        try:
            if token.is_file():
                creds = Credentials.from_authorized_user_file(str(token), SCOPES)
            elif credenciais.is_file():
                creds = service_account.Credentials.from_service_account_file(
                    str(credenciais), scopes=SCOPES
                )
            else:
                raise GoogleDriveConfigError(
                    "Credenciais do Google Drive não encontradas. "
                    "Configure o token OAuth ou a service account."
                )

            return build("drive", "v3", credentials=creds, cache_discovery=False)
        except GoogleDriveConfigError:
            raise
        except Exception as exc:
            raise GoogleDriveConfigError(
                "Credenciais do Google Drive inválidas ou corrompidas."
            ) from exc

    def _cliente(self):
        if self._drive is None:
            if not self.folder_id:
                raise GoogleDriveConfigError(
                    "GOOGLE_DRIVE_FOLDER_ID não configurado."
                )
            self._drive = self._criar_cliente()
        return self._drive

    # ----------------------------------------------------------------- uploads
    def _buscar_arquivo(self, nome: str) -> dict | None:
        nome_seguro = nome.replace("'", "\\'")
        consulta = (
            f"name = '{nome_seguro}' and '{self.folder_id}' in parents "
            "and trashed = false"
        )

        try:
            resposta = (
                self._cliente()
                .files()
                .list(
                    q=consulta,
                    fields="files(id,name,size,modifiedTime)",
                    pageSize=1,
                )
                .execute()
            )
        except Exception as exc:
            raise GoogleDriveSyncError(
                "Falha de comunicação com o Google Drive ao procurar arquivos."
            ) from exc

        arquivos = resposta.get("files", [])
        return arquivos[0] if arquivos else None

    def _enviar_arquivo(
        self, nome: str, caminho: Path, mimetype: str, file_id: str | None = None
    ) -> str:
        if file_id is None:
            existente = self._buscar_arquivo(nome)
            file_id = existente["id"] if existente else None

        media = MediaFileUpload(str(caminho), mimetype=mimetype, resumable=True)

        try:
            if file_id:
                resultado = (
                    self._cliente()
                    .files()
                    .update(fileId=file_id, media_body=media, fields="id")
                    .execute()
                )
            else:
                resultado = (
                    self._cliente()
                    .files()
                    .create(
                        body={"name": nome, "parents": [self.folder_id]},
                        media_body=media,
                        fields="id",
                    )
                    .execute()
                )
        except Exception as exc:
            raise GoogleDriveSyncError(
                "Falha de comunicação com o Google Drive durante o envio."
            ) from exc

        identificador = resultado.get("id") if isinstance(resultado, dict) else None
        if not identificador:
            raise GoogleDriveSyncError(
                "O Google Drive não confirmou o envio do arquivo."
            )
        return identificador

    # ------------------------------------------------------------------- banco
    @staticmethod
    def _validar_backup(caminho: Path) -> None:
        if not caminho.is_file() or caminho.stat().st_size == 0:
            raise GoogleDriveSyncError(
                "RN-15: backup do banco está vazio; envio cancelado."
            )

        try:
            conexao = sqlite3.connect(
                f"file:{caminho.as_posix()}?mode=ro", uri=True, timeout=5
            )
        except sqlite3.Error as exc:
            raise GoogleDriveSyncError(
                "RN-15: backup do banco não pôde ser verificado."
            ) from exc

        try:
            resultado = conexao.execute("PRAGMA integrity_check").fetchone()
        except sqlite3.DatabaseError as exc:
            raise GoogleDriveSyncError(
                "RN-15: backup do banco está corrompido; envio cancelado."
            ) from exc
        finally:
            conexao.close()

        if not resultado or resultado[0] != "ok":
            raise GoogleDriveSyncError(
                "RN-15: backup do banco está corrompido; envio cancelado."
            )

    def _preparar_banco(self) -> tuple[dict, Path]:
        try:
            info = self.backup_service.criar_backup()
        except BackupError as exc:
            raise GoogleDriveSyncError(
                "Não foi possível preparar o backup do banco para envio."
            ) from exc

        caminho = self.backup_service.diretorio / info["nome"]
        self._validar_backup(caminho)
        return info, caminho

    def _enviar_banco(self) -> dict:
        info, caminho = self._preparar_banco()
        self._enviar_arquivo(info["nome"], caminho, "application/x-sqlite3")
        return {
            "nome": info["nome"],
            "tamanho_bytes": info["tamanho_bytes"],
            "enviado_em": _agora_iso(),
        }

    # ------------------------------------------------------------------- fotos
    @property
    def diretorio_fotos(self) -> Path:
        if self._photos_dir is not None:
            return self._photos_dir
        return Path(current_app.config["STORAGE_PATH"]) / "products"

    @property
    def caminho_manifesto(self) -> Path:
        if self._manifest_path is not None:
            return self._manifest_path
        return self._caminho_config(
            str(current_app.config["GOOGLE_DRIVE_MANIFEST_PATH"])
        )

    def _ler_manifesto(self) -> dict:
        try:
            if self.caminho_manifesto.is_file():
                dados = json.loads(
                    self.caminho_manifesto.read_text(encoding="utf-8")
                )
                if isinstance(dados, dict):
                    return dados
        except (OSError, json.JSONDecodeError):
            current_app.logger.warning(
                "Manifesto de fotos inválido; será recriado."
            )
        return {}

    def _salvar_manifesto(self, manifesto: dict) -> None:
        self.caminho_manifesto.parent.mkdir(parents=True, exist_ok=True)
        self.caminho_manifesto.write_text(
            json.dumps(manifesto, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    @staticmethod
    def _hash_arquivo(caminho: Path) -> str:
        digest = hashlib.sha256()
        with caminho.open("rb") as arquivo:
            for bloco in iter(lambda: arquivo.read(1024 * 1024), b""):
                digest.update(bloco)
        return digest.hexdigest()

    def _listar_fotos(self) -> list[Path]:
        if not self.diretorio_fotos.is_dir():
            return []

        return sorted(
            arquivo
            for arquivo in self.diretorio_fotos.iterdir()
            if arquivo.is_file()
            and not arquivo.name.startswith(".")
            and arquivo.suffix.lower() in EXTENSOES_FOTO
        )

    def _sincronizar_fotos(self) -> dict:
        fotos = self._listar_fotos()

        if not fotos:
            # RN-16: pacote vazio nunca é enviado/sobrescreve a nuvem.
            return {
                "total": 0,
                "enviadas": 0,
                "ignoradas": 0,
                "tamanho_bytes": 0,
                "ignorado": True,
                "motivo": "Nenhuma foto local para sincronizar.",
            }

        manifesto = self._ler_manifesto()
        enviadas = 0
        ignoradas = 0
        tamanho_total = 0

        for foto in fotos:
            tamanho_total += foto.stat().st_size
            hash_local = self._hash_arquivo(foto)
            entrada = manifesto.get(foto.name) or {}

            if entrada.get("hash") == hash_local and entrada.get("id"):
                ignoradas += 1
                continue

            file_id = entrada.get("id")
            if not file_id:
                existente = self._buscar_arquivo(foto.name)
                file_id = existente["id"] if existente else None

            identificador = self._enviar_arquivo(
                foto.name,
                foto,
                "image/webp" if foto.suffix.lower() == ".webp" else "image/*",
                file_id=file_id,
            )
            manifesto[foto.name] = {
                "hash": hash_local,
                "id": identificador,
                "tamanho_bytes": foto.stat().st_size,
            }
            enviadas += 1

        self._salvar_manifesto(manifesto)

        return {
            "total": len(fotos),
            "enviadas": enviadas,
            "ignoradas": ignoradas,
            "tamanho_bytes": tamanho_total,
            "ignorado": False,
            "motivo": None,
        }

    # -------------------------------------------------------------------- sync
    def sincronizar(self) -> dict:
        self._cliente()
        banco = self._enviar_banco()
        fotos = self._sincronizar_fotos()
        return {"banco": banco, "fotos": fotos}


class DriveSyncManager:
    """Coordena sincronizações em background com trava de concorrência."""

    def __init__(self, app) -> None:
        self.app = app
        self._lock = threading.Lock()
        self._state_lock = threading.Lock()
        self._estado = "pronto"
        self._mensagem = "Pronto para sincronizar."
        self._erro: str | None = None
        self._ultima_tentativa: str | None = None
        self._ultimo_sucesso: str | None = None
        self._banco: dict | None = None
        self._fotos: dict | None = None

    def status(self) -> dict:
        configurado = GoogleDriveService().configurado()

        with self._state_lock:
            estado = self._estado
            mensagem = self._mensagem
            erro = self._erro
            ultima = self._ultima_tentativa
            sucesso = self._ultimo_sucesso
            banco = self._banco
            fotos = self._fotos

        if not configurado:
            estado = "nao_configurado"
            mensagem = (
                "Google Drive não configurado. Informe as credenciais e a pasta."
            )

        return {
            "configurado": configurado,
            "estado": estado,
            "mensagem": mensagem,
            "erro": erro,
            "ultima_tentativa_em": ultima,
            "ultimo_sucesso_em": sucesso,
            "banco": banco,
            "fotos": fotos,
        }

    def iniciar(self) -> dict:
        if not GoogleDriveService().configurado():
            raise ValidationError(
                "Google Drive não configurado. Informe as credenciais e a pasta."
            )

        if not self._lock.acquire(blocking=False):
            raise BusinessRuleError(
                "Já existe uma sincronização com o Google Drive em andamento."
            )

        with self._state_lock:
            self._estado = "sincronizando"
            self._mensagem = "Enviando banco e fotos ao Google Drive..."
            self._erro = None
            self._ultima_tentativa = _agora_iso()

        threading.Thread(
            target=self._executar,
            name="google-drive-sync",
            daemon=True,
        ).start()

        return {
            "mensagem": "Sincronização iniciada em segundo plano.",
            "status": self.status(),
        }

    def _executar(self) -> None:
        try:
            with self.app.app_context():
                try:
                    resultado = GoogleDriveService().sincronizar()
                except Exception as exc:
                    self.app.logger.exception(
                        "Falha na sincronização com o Google Drive"
                    )
                    with self._state_lock:
                        self._estado = "erro"
                        self._mensagem = "Falha na sincronização com o Google Drive."
                        self._erro = str(exc) or "Erro inesperado."
                else:
                    with self._state_lock:
                        self._estado = "sucesso"
                        self._mensagem = "Sincronização concluída com sucesso."
                        self._erro = None
                        self._ultimo_sucesso = _agora_iso()
                        self._banco = resultado["banco"]
                        self._fotos = resultado["fotos"]
        finally:
            self._lock.release()


def iniciar_agendador(app) -> None:
    """Sincronização opcional no início e a cada N minutos (sem bloquear)."""
    auto = bool(app.config.get("GOOGLE_DRIVE_AUTO_SYNC"))
    ao_iniciar = bool(app.config.get("GOOGLE_DRIVE_SYNC_ON_STARTUP"))
    if not auto and not ao_iniciar:
        return

    intervalo = max(60, int(app.config.get("GOOGLE_DRIVE_INTERVAL_SECONDS", 600)))
    manager = app.extensions.get("drive_sync")
    if manager is None:
        return

    def loop() -> None:
        if ao_iniciar:
            time.sleep(3)
            try:
                manager.iniciar()
            except Exception:
                app.logger.info("Google Drive indisponível ao iniciar.")

        while auto:
            time.sleep(intervalo)
            try:
                manager.iniciar()
            except Exception:
                app.logger.info(
                    "Sincronização periódica ignorada (em andamento ou desconfigurada)."
                )

    threading.Thread(
        target=loop,
        name="google-drive-scheduler",
        daemon=True,
    ).start()

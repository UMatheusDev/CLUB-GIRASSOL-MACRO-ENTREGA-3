import os
import shutil
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from flask import current_app
from sqlalchemy.engine import make_url
from werkzeug.datastructures import FileStorage

from app.extensions import db
from app.utils.errors import BackupError, ValidationError

PREFIXO_MANUAL = "club_girassol_manual_"
PREFIXO_AUTO = "club_girassol_auto_"
PREFIXO_SEGURANCA = "club_girassol_pre_restore_"
PREFIXO_SEGURANCA_LEGADO = "seguranca_pre_restore_"

TABELAS_ESPERADAS = {
    "users",
    "consignantes",
    "pecas",
    "vendas",
    "venda_itens",
    "pagamentos",
}


class BackupService:
    """Backups e restauração segura do SQLite local."""

    @property
    def diretorio(self) -> Path:
        return Path(current_app.config["BACKUP_PATH"])

    def _caminho_banco(self) -> Path:
        url = make_url(current_app.config["SQLALCHEMY_DATABASE_URI"])
        if url.get_backend_name() != "sqlite" or not url.database:
            raise BackupError(
                "Backups só são suportados para um banco SQLite em arquivo."
            )

        caminho = Path(url.database).resolve()
        if not caminho.is_file():
            raise BackupError("Banco de dados atual não encontrado.")
        return caminho

    @staticmethod
    def _carimbo() -> str:
        return datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    @staticmethod
    def _tipo(nome: str) -> str | None:
        if nome.startswith(PREFIXO_SEGURANCA) or nome.startswith(
            PREFIXO_SEGURANCA_LEGADO
        ):
            return "seguranca"
        if nome.startswith(PREFIXO_AUTO):
            return "automatico"
        if nome.startswith(PREFIXO_MANUAL):
            return "manual"
        return None

    def _info(self, arquivo: Path) -> dict:
        dados = arquivo.stat()
        return {
            "nome": arquivo.name,
            "tamanho_bytes": dados.st_size,
            "criado_em": datetime.fromtimestamp(
                dados.st_mtime, tz=timezone.utc
            ).isoformat(),
            "tipo": self._tipo(arquivo.name),
        }

    def _copiar_seguro(self, destino: Path) -> None:
        """Copia o banco usando a API de backup online do SQLite."""
        origem_path = self._caminho_banco()
        temporario = destino.with_name(destino.name + ".tmp")

        origem = None
        alvo = None
        try:
            origem = sqlite3.connect(
                f"file:{origem_path.as_posix()}?mode=ro",
                uri=True,
                timeout=15,
            )
            alvo = sqlite3.connect(temporario, timeout=15)
            with alvo:
                origem.backup(alvo)

            verificacao = alvo.execute("PRAGMA integrity_check").fetchone()
            if not verificacao or verificacao[0] != "ok":
                raise BackupError(
                    "Falha ao gerar backup: o banco de origem está inconsistente."
                )
        except sqlite3.Error as exc:
            temporario.unlink(missing_ok=True)
            raise BackupError(
                "Não foi possível copiar o banco com segurança. "
                "Verifique bloqueios e espaço em disco."
            ) from exc
        except OSError as exc:
            temporario.unlink(missing_ok=True)
            raise BackupError(
                "Falha de escrita ao gerar o backup (disco cheio ou sem permissão)."
            ) from exc
        finally:
            if alvo is not None:
                alvo.close()
            if origem is not None:
                origem.close()

        try:
            os.replace(temporario, destino)
        except OSError as exc:
            temporario.unlink(missing_ok=True)
            raise BackupError(
                "Falha ao finalizar o arquivo de backup em disco."
            ) from exc

    def _aplicar_retencao(self) -> None:
        limite = int(current_app.config.get("BACKUP_RETENCAO", 3))

        def recentes(tipo: str) -> list[Path]:
            return sorted(
                (
                    arquivo
                    for arquivo in self.diretorio.glob("*.db")
                    if self._tipo(arquivo.name) == tipo
                ),
                key=lambda arquivo: arquivo.stat().st_mtime,
                reverse=True,
            )

        for tipo in ("manual", "automatico"):
            for antigo in recentes(tipo)[limite:]:
                try:
                    antigo.unlink()
                except OSError:
                    current_app.logger.warning(
                        "Não foi possível remover backup antigo: %s", antigo
                    )

    def listar(self) -> list[dict]:
        if not self.diretorio.is_dir():
            return []

        itens = [
            self._info(arquivo)
            for arquivo in self.diretorio.glob("*.db")
            if arquivo.is_file() and self._tipo(arquivo.name) is not None
        ]
        return sorted(itens, key=lambda item: item["criado_em"], reverse=True)

    def criar_backup(self, automatico: bool = False) -> dict:
        try:
            self.diretorio.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise BackupError(
                "Não foi possível criar a pasta de backups."
            ) from exc

        prefixo = PREFIXO_AUTO if automatico else PREFIXO_MANUAL
        destino = self.diretorio / f"{prefixo}{self._carimbo()}.db"
        self._copiar_seguro(destino)
        self._aplicar_retencao()
        return self._info(destino)

    def criar_backup_diario(self) -> dict | None:
        """Cria no máximo um backup automático por dia (para agendador externo)."""
        hoje = datetime.now().strftime("%Y%m%d")
        for item in self.listar():
            if item["tipo"] == "automatico" and item["nome"].startswith(
                f"{PREFIXO_AUTO}{hoje}"
            ):
                return None
        return self.criar_backup(automatico=True)

    def criar_backup_seguranca(self) -> dict:
        try:
            self.diretorio.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise BackupError(
                "Restauração abortada: não foi possível criar o backup de segurança."
            ) from exc

        destino = self.diretorio / f"{PREFIXO_SEGURANCA}{self._carimbo()}.db"
        self._copiar_seguro(destino)
        return self._info(destino)

    def _validar_arquivo_enviado(self, caminho: Path) -> None:
        try:
            conexao = sqlite3.connect(
                f"file:{caminho.as_posix()}?mode=ro", uri=True, timeout=5
            )
        except sqlite3.Error as exc:
            raise ValidationError(
                "Arquivo de banco inválido ou corrompido."
            ) from exc

        try:
            verificacao = conexao.execute("PRAGMA integrity_check").fetchone()
            if not verificacao or verificacao[0] != "ok":
                raise ValidationError(
                    "Arquivo de banco corrompido. Restauração abortada."
                )
            tabelas = {
                linha[0]
                for linha in conexao.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                )
            }
        except sqlite3.DatabaseError as exc:
            raise ValidationError(
                "Arquivo de banco inválido ou corrompido."
            ) from exc
        finally:
            conexao.close()

        if not TABELAS_ESPERADAS.issubset(tabelas):
            raise ValidationError(
                "O arquivo enviado não parece ser um backup do Club Girassol."
            )

    def restaurar(self, arquivo: FileStorage) -> dict:
        if arquivo is None or not arquivo.filename:
            raise ValidationError("Envie um arquivo .db no campo 'arquivo'.")
        if not arquivo.filename.lower().endswith(".db"):
            raise ValidationError("O arquivo deve ter a extensão .db.")

        banco_atual = self._caminho_banco()

        with tempfile.TemporaryDirectory() as pasta_temporaria:
            enviado = Path(pasta_temporaria) / "enviado.db"
            arquivo.save(enviado)

            if enviado.stat().st_size == 0:
                raise ValidationError("O arquivo enviado está vazio.")

            self._validar_arquivo_enviado(enviado)

            # RN-14: nunca substituir sem uma cópia de segurança do estado atual.
            seguranca = self.criar_backup_seguranca()

            staging = banco_atual.with_name(banco_atual.name + ".restore")
            try:
                shutil.copyfile(enviado, staging)

                db.session.remove()
                db.engine.dispose()

                for sufixo in ("-wal", "-shm"):
                    Path(f"{banco_atual}{sufixo}").unlink(missing_ok=True)

                os.replace(staging, banco_atual)
            except OSError as exc:
                staging.unlink(missing_ok=True)
                raise BackupError(
                    "Restauração abortada: não foi possível substituir o banco "
                    "atual. O arquivo original foi preservado."
                ) from exc

        return {
            "backup_seguranca": seguranca,
            "backups": self.listar(),
        }

from pathlib import Path

import click
from flask import current_app
from flask.cli import with_appcontext

from app.services.backup_service import BackupService


@click.command("backup-db")
@click.option(
    "--diario",
    is_flag=True,
    help="Cria apenas um backup automático por dia (para agendador).",
)
@with_appcontext
def backup_db(diario: bool) -> None:
    """Gera um backup local do banco SQLite."""
    servico = BackupService()
    resultado = servico.criar_backup_diario() if diario else servico.criar_backup()

    if resultado is None:
        click.echo("O backup automático de hoje já foi criado.")
        return

    click.echo(f"Backup criado: {resultado['nome']} ({resultado['tamanho_bytes']} bytes)")


@click.command("google-drive-auth")
@click.option(
    "--client-secrets",
    required=True,
    type=click.Path(exists=True, dir_okay=False),
    help="Arquivo client_secret.json baixado do Google Cloud.",
)
@with_appcontext
def google_drive_auth(client_secrets: str) -> None:
    """Autoriza o Google Drive via OAuth e grava o token localmente."""
    from google_auth_oauthlib.flow import InstalledAppFlow

    from app.services.google_drive_service import SCOPES, GoogleDriveService

    fluxo = InstalledAppFlow.from_client_secrets_file(client_secrets, SCOPES)
    credenciais = fluxo.run_local_server(port=0, prompt="consent")

    destino = GoogleDriveService._caminho_config(
        current_app.config["GOOGLE_DRIVE_TOKEN_FILE"]
    )
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(credenciais.to_json(), encoding="utf-8")

    click.echo(f"Token salvo em: {destino}")
    click.echo("Reinicie o backend para carregar a nova credencial.")


@click.command("google-drive-sync")
@with_appcontext
def google_drive_sync() -> None:
    """Executa uma sincronização manual (banco + fotos) com o Google Drive."""
    from app.services.google_drive_service import GoogleDriveService

    resultado = GoogleDriveService().sincronizar()
    click.echo(
        "Banco enviado: "
        f"{resultado['banco']['nome']} ({resultado['banco']['tamanho_bytes']} bytes)"
    )
    click.echo(
        "Fotos: "
        f"{resultado['fotos']['enviadas']} enviadas, "
        f"{resultado['fotos']['ignoradas']} inalteradas"
    )

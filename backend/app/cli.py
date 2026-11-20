from pathlib import Path

import click
from flask import current_app
from flask.cli import with_appcontext
from sqlalchemy import select
from werkzeug.security import generate_password_hash

from app.extensions import db
from app.models.user import User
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


@click.command("change-admin-password")
@click.option("--username", default="admin", show_default=True)
@with_appcontext
def change_admin_password(username: str) -> None:
    """Troca a senha do administrador sem expor a senha no histórico."""
    usuario = db.session.scalar(select(User).where(User.username == username))
    if usuario is None:
        raise click.ClickException(f"Usuário '{username}' não encontrado.")

    senha = click.prompt(
        "Nova senha",
        hide_input=True,
        confirmation_prompt="Confirme a nova senha",
    )

    if (
        len(senha) < 10
        or not any(caractere.isalpha() for caractere in senha)
        or not any(caractere.isdigit() for caractere in senha)
    ):
        raise click.ClickException(
            "A senha deve ter pelo menos 10 caracteres, com letras e números."
        )

    usuario.password_hash = generate_password_hash(senha)
    db.session.commit()
    click.echo(f"Senha de '{username}' atualizada com sucesso.")


@click.command("generate-secrets")
def generate_secrets() -> None:
    """Gera chaves fortes para SECRET_KEY e JWT_SECRET_KEY."""
    import secrets

    click.echo("Copie para backend/.env (nunca versione este arquivo):")
    click.echo(f"SECRET_KEY={secrets.token_urlsafe(48)}")
    click.echo(f"JWT_SECRET_KEY={secrets.token_urlsafe(48)}")

import click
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

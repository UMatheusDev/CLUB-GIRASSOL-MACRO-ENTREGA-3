"""Launcher local da demonstração do Club Girassol.

Funciona no Windows e no macOS. Executa o backend Waitress em 127.0.0.1 usando
um banco SQLite fictício armazenado ao lado do executável. Não depende de
servidor externo.
"""

import json
import os
import secrets
import shutil
import socket
import sys
import threading
import webbrowser
from pathlib import Path


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def _resource_dir() -> Path:
    return Path(getattr(sys, "_MEIPASS", _base_dir()))


def _porta_livre(inicial: int = 5050) -> int:
    for porta in range(inicial, inicial + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", porta))
            except OSError:
                continue
            return porta
    raise RuntimeError("Nenhuma porta livre encontrada entre 5050 e 5099.")


def _segredos(demo_dir: Path) -> tuple[str, str]:
    arquivo = demo_dir / ".demo_secrets.json"
    if arquivo.is_file():
        try:
            dados = json.loads(arquivo.read_text(encoding="utf-8"))
            if len(dados.get("secret_key", "")) >= 32 and len(
                dados.get("jwt_secret_key", "")
            ) >= 32:
                return dados["secret_key"], dados["jwt_secret_key"]
        except (OSError, ValueError):
            pass

    dados = {
        "secret_key": secrets.token_urlsafe(48),
        "jwt_secret_key": secrets.token_urlsafe(48),
    }
    arquivo.write_text(json.dumps(dados), encoding="utf-8")
    return dados["secret_key"], dados["jwt_secret_key"]


def main() -> None:
    if os.name == "nt":
        os.system("title Club Girassol - Demonstracao Local")

    base = _base_dir()
    recursos = _resource_dir()
    demo_dir = base / "demo_data"
    demo_dir.mkdir(parents=True, exist_ok=True)
    (demo_dir / "storage").mkdir(exist_ok=True)
    (demo_dir / "backups").mkdir(exist_ok=True)

    template = demo_dir / "club_girassol_demo_template.db"
    if not template.is_file():
        origem = recursos / "demo_data" / "club_girassol_demo_template.db"
        if not origem.is_file():
            raise SystemExit("Banco de demonstração não encontrado no pacote.")
        shutil.copy2(origem, template)

    banco = demo_dir / "club_girassol_demo.db"
    if not banco.is_file():
        shutil.copy2(template, banco)

    secret_key, jwt_secret_key = _segredos(demo_dir)
    porta = _porta_livre(5050)
    url = f"http://127.0.0.1:{porta}"

    os.environ.update(
        {
            "APP_ENV": "production",
            "DATABASE_URL": f"sqlite:///{banco.as_posix()}",
            "STORAGE_PATH": str(demo_dir / "storage"),
            "BACKUP_PATH": str(demo_dir / "backups"),
            "FRONTEND_DIST": str(recursos / "frontend_dist"),
            "FLASK_HOST": "127.0.0.1",
            "FLASK_PORT": str(porta),
            "WAITRESS_THREADS": "4",
            "SECRET_KEY": secret_key,
            "JWT_SECRET_KEY": jwt_secret_key,
            "TIMEZONE_OFFSET_MINUTES": "-180",
            "CORS_ORIGINS": f"{url},http://localhost:{porta}",
            "BACKUP_RETENCAO": "3",
            "GOOGLE_DRIVE_FOLDER_ID": "",
            "GOOGLE_DRIVE_CREDENTIALS_FILE": str(demo_dir / "service_account.json"),
            "GOOGLE_DRIVE_TOKEN_FILE": str(demo_dir / "google_drive_token.json"),
            "GOOGLE_DRIVE_MANIFEST_PATH": str(demo_dir / "google_drive_manifest.json"),
            "GOOGLE_DRIVE_AUTO_SYNC": "false",
            "GOOGLE_DRIVE_SYNC_ON_STARTUP": "false",
        }
    )

    from app import create_app
    from waitress import serve

    app = create_app()
    threading.Timer(1.8, lambda: webbrowser.open(url)).start()

    print("=" * 62)
    print(" CLUB GIRASSOL - DEMONSTRACAO LOCAL")
    print("=" * 62)
    print(f" URL:   {url}")
    print(" Login: professor")
    print(" Senha: professor123")
    print()
    print(" Dados 100% ficticios. Nenhum dado real e usado.")
    print(" Feche esta janela ou pressione Ctrl+C para encerrar.")
    print("=" * 62)

    try:
        serve(
            app,
            host="127.0.0.1",
            port=porta,
            threads=4,
            url_scheme="http",
            ident="Club Girassol Demo",
        )
    except KeyboardInterrupt:
        print("\nDemonstração encerrada.")


if __name__ == "__main__":
    main()

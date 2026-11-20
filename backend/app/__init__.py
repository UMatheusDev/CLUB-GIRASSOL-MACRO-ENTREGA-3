from pathlib import Path

from flask import Flask, abort, send_file, send_from_directory
from flask_cors import CORS

from app.config import INSTANCE_DIR, get_config, validar_configuracao_producao
from app.extensions import db


def create_app(
    config_name: str | None = None, config_overrides: dict | None = None
) -> Flask:
    app = Flask(__name__, instance_path=str(INSTANCE_DIR))
    app.config.from_object(get_config(config_name))
    if config_overrides:
        app.config.update(config_overrides)

    validar_configuracao_producao(app)

    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)

    db.init_app(app)

    from app.core.security import init_jwt

    init_jwt(app)

    from app import models  # noqa: F401  (registra as tabelas no metadata)

    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})

    from app.api import api_bp

    app.register_blueprint(api_bp, url_prefix="/api")

    from app.api.errors import register_error_handlers

    register_error_handlers(app)

    from app.cli import (
        backup_db,
        change_admin_password,
        generate_secrets,
        google_drive_auth,
        google_drive_sync,
    )

    app.cli.add_command(backup_db)
    app.cli.add_command(change_admin_password)
    app.cli.add_command(generate_secrets)
    app.cli.add_command(google_drive_auth)
    app.cli.add_command(google_drive_sync)

    from app.services.google_drive_service import (
        DriveSyncManager,
        iniciar_agendador,
    )

    app.extensions["drive_sync"] = DriveSyncManager(app)
    if not app.config.get("TESTING"):
        iniciar_agendador(app)

    @app.get("/storage/<path:filename>")
    def storage_file(filename: str):
        """Serve as fotos locais (products/...) para as miniaturas do frontend."""
        return send_from_directory(app.config["STORAGE_PATH"], filename, max_age=86400)

    frontend_dist = Path(app.config["FRONTEND_DIST"])
    if frontend_dist.is_dir():

        @app.get("/")
        @app.get("/<path:recurso>")
        def frontend_spa(recurso: str = ""):
            """Serve o build React e faz fallback das rotas do React Router."""
            if recurso in {"api", "storage"} or recurso.startswith(
                ("api/", "storage/")
            ):
                abort(404)

            if recurso:
                arquivo = frontend_dist / recurso
                tem_extensao = "." in Path(recurso).name
                if arquivo.is_file():
                    return send_from_directory(frontend_dist, recurso)
                if recurso.startswith("assets/") or tem_extensao:
                    abort(404)

            indice = frontend_dist / "index.html"
            if not indice.is_file():
                abort(404)
            return send_file(indice)

    return app

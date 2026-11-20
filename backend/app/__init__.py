from flask import Flask, send_from_directory
from flask_cors import CORS

from app.config import INSTANCE_DIR, get_config
from app.extensions import db


def create_app(
    config_name: str | None = None, config_overrides: dict | None = None
) -> Flask:
    app = Flask(__name__, instance_path=str(INSTANCE_DIR))
    app.config.from_object(get_config(config_name))
    if config_overrides:
        app.config.update(config_overrides)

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

    from app.cli import backup_db, google_drive_auth, google_drive_sync

    app.cli.add_command(backup_db)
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

    return app

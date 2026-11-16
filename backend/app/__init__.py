from flask import Flask
from flask_cors import CORS

from app.config import INSTANCE_DIR, get_config
from app.extensions import db


def create_app(config_name: str | None = None) -> Flask:
    app = Flask(__name__, instance_path=str(INSTANCE_DIR))
    app.config.from_object(get_config(config_name))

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

    return app

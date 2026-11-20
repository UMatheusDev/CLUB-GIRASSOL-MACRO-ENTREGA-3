import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"
STORAGE_DIR = BASE_DIR.parent / "storage"
BACKUP_DIR = BASE_DIR.parent / "backups"
FRONTEND_DIST = BASE_DIR.parent / "frontend" / "dist"

load_dotenv(BASE_DIR / ".env")


class BaseConfig:
    """Configuração comum a todos os ambientes."""

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")
    JSON_SORT_KEYS = False
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    DATABASE_URL = os.getenv(
        "DATABASE_URL", f"sqlite:///{(INSTANCE_DIR / 'club_girassol.db').as_posix()}"
    )
    SQLALCHEMY_DATABASE_URI = DATABASE_URL

    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    STORAGE_PATH = os.getenv("STORAGE_PATH", str(STORAGE_DIR))
    BACKUP_PATH = os.getenv("BACKUP_PATH", str(BACKUP_DIR))
    BACKUP_RETENCAO = int(os.getenv("BACKUP_RETENCAO", "3"))
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", 16 * 1024 * 1024))
    FRONTEND_DIST = os.getenv("FRONTEND_DIST", str(FRONTEND_DIST))

    # Google Drive (backup adicional em nuvem)
    GOOGLE_DRIVE_FOLDER_ID = os.getenv("GOOGLE_DRIVE_FOLDER_ID", "")
    GOOGLE_DRIVE_CREDENTIALS_FILE = os.getenv(
        "GOOGLE_DRIVE_CREDENTIALS_FILE",
        str(BASE_DIR / "credentials" / "service_account.json"),
    )
    GOOGLE_DRIVE_TOKEN_FILE = os.getenv(
        "GOOGLE_DRIVE_TOKEN_FILE",
        str(INSTANCE_DIR / "google_drive_token.json"),
    )
    GOOGLE_DRIVE_MANIFEST_PATH = os.getenv(
        "GOOGLE_DRIVE_MANIFEST_PATH",
        str(INSTANCE_DIR / "google_drive_manifest.json"),
    )
    GOOGLE_DRIVE_AUTO_SYNC = (
        os.getenv("GOOGLE_DRIVE_AUTO_SYNC", "false").lower() == "true"
    )
    GOOGLE_DRIVE_SYNC_ON_STARTUP = (
        os.getenv("GOOGLE_DRIVE_SYNC_ON_STARTUP", "false").lower() == "true"
    )
    GOOGLE_DRIVE_INTERVAL_SECONDS = int(
        os.getenv("GOOGLE_DRIVE_INTERVAL_SECONDS", "600")
    )

    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", SECRET_KEY)
    JWT_ACCESS_TOKEN_EXPIRES = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES", 8 * 3600))
    JWT_TOKEN_LOCATION = ["headers"]

    # Fuso da loja em minutos em relacao ao UTC (Brasil: -180, sem horario de verao).
    TIMEZONE_OFFSET_MINUTES = int(os.getenv("TIMEZONE_OFFSET_MINUTES", -180))


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    ENVIRONMENT = "development"


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False
    ENVIRONMENT = "testing"
    SECRET_KEY = "testing-only-secret-key-32-bytes-minimum"
    JWT_SECRET_KEY = SECRET_KEY
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


class ProductionConfig(BaseConfig):
    DEBUG = False
    ENVIRONMENT = "production"


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(name: str | None = None):
    env = (
        name
        or os.getenv("APP_ENV")
        or os.getenv("FLASK_ENV")
        or "development"
    )
    return CONFIG_MAP.get(env, DevelopmentConfig)


CHAVES_INSEGURAS = {
    "",
    "dev-only-change-me",
    "troque-esta-chave",
    "troque-esta-chave-jwt",
    "testing-only-secret-key-32-bytes-minimum",
}


def validar_configuracao_producao(app) -> None:
    """Impede subir produção com chaves padrão/fracas."""
    if app.config.get("ENVIRONMENT") != "production":
        return

    problemas = []
    for chave in ("SECRET_KEY", "JWT_SECRET_KEY"):
        valor = str(app.config.get(chave) or "")
        if valor in CHAVES_INSEGURAS or valor.startswith("troque-"):
            problemas.append(f"{chave} ainda usa o valor padrão")
        elif len(valor) < 32:
            problemas.append(f"{chave} tem menos de 32 caracteres")

    if app.config.get("DEBUG"):
        problemas.append("DEBUG deve ser False em produção")

    if problemas:
        raise RuntimeError(
            "Configuração de produção insegura: "
            + "; ".join(problemas)
            + ". Gere chaves com 'flask --app run.py generate-secrets'."
        )

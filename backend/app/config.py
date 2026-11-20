import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"
STORAGE_DIR = BASE_DIR.parent / "storage"
BACKUP_DIR = BASE_DIR.parent / "backups"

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
    env = name or os.getenv("FLASK_ENV", "development")
    return CONFIG_MAP.get(env, DevelopmentConfig)

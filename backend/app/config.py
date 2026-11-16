import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"
STORAGE_DIR = BASE_DIR.parent / "storage"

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
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", 16 * 1024 * 1024))


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    ENVIRONMENT = "development"


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False
    ENVIRONMENT = "testing"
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

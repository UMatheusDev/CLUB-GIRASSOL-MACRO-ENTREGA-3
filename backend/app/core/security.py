from app.api.responses import error
from app.extensions import jwt


@jwt.unauthorized_loader
def _token_ausente(_motivo: str):
    return error("Autenticação necessária. Envie o token JWT.", 401)


@jwt.invalid_token_loader
def _token_invalido(_motivo: str):
    return error("Token JWT inválido.", 401)


@jwt.expired_token_loader
def _token_expirado(_cabecalho: dict, _payload: dict):
    return error("Token JWT expirado. Faça login novamente.", 401)


@jwt.revoked_token_loader
def _token_revogado(_cabecalho: dict, _payload: dict):
    return error("Token JWT revogado.", 401)


def init_jwt(app) -> None:
    """Inicializa o JWTManager (callbacks já registrados no import do módulo)."""
    jwt.init_app(app)

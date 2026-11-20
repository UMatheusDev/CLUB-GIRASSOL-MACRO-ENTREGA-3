from flask import Blueprint, request
from flask_jwt_extended import verify_jwt_in_request

api_bp = Blueprint("api", __name__)

# Somente estas rotas dispensam token. Qualquer rota nova já nasce protegida.
ROTAS_PUBLICAS = frozenset({"api.health", "api.login", "api.setup_admin"})


@api_bp.before_request
def exigir_autenticacao():
    if request.endpoint in ROTAS_PUBLICAS:
        return None
    verify_jwt_in_request()
    return None


from app.api import (  # noqa: E402,F401
    auth,
    backups,
    consignantes,
    dashboard,
    google_drive,
    health,
    pecas,
    relatorios,
    users,
    vendas,
)

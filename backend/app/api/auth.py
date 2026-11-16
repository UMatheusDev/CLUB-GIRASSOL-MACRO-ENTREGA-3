from flask import current_app
from flask_jwt_extended import create_access_token

from app.api import api_bp
from app.api.helpers import get_json_body
from app.api.responses import success
from app.services.auth_service import AuthService


@api_bp.post("/auth/login")
def login():
    payload = get_json_body()
    user = AuthService().authenticate(
        username=payload.get("username"),
        password=payload.get("password"),
    )

    token = create_access_token(
        identity=str(user.id),
        additional_claims={"username": user.username},
    )

    expiracao = current_app.config.get("JWT_ACCESS_TOKEN_EXPIRES", 0)
    segundos = int(expiracao.total_seconds()) if hasattr(expiracao, "total_seconds") else int(expiracao)

    return success(
        {
            "access_token": token,
            "token_type": "Bearer",
            "expires_in": segundos,
            "user": user.to_dict(),
        }
    )

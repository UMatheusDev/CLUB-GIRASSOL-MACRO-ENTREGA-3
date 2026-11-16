from app.api import api_bp
from app.api.helpers import get_json_body
from app.api.responses import success
from app.services.user_service import UserService


@api_bp.post("/users/setup")
def setup_admin():
    payload = get_json_body()
    user = UserService().create_admin(
        username=payload.get("username"),
        password=payload.get("password"),
    )
    return success(user.to_dict(), 201)

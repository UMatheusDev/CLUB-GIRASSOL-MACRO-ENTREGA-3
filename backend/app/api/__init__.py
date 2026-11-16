from flask import Blueprint

api_bp = Blueprint("api", __name__)

from app.api import consignantes, health, pecas, users, vendas  # noqa: E402,F401

from flask import current_app, jsonify

from app.api import api_bp


@api_bp.get("/health")
def health():
    return jsonify(
        {
            "status": "ok",
            "service": "club-girassol-api",
            "environment": current_app.config.get("ENVIRONMENT", "unknown"),
        }
    )

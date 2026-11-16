from typing import Any

from flask import jsonify


def success(data: Any, status_code: int = 200):
    return jsonify({"status": "success", "data": data}), status_code


def error(message: str, status_code: int = 400):
    return jsonify({"status": "error", "message": message}), status_code

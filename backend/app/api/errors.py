from flask import Flask
from werkzeug.exceptions import HTTPException

from app.api.responses import error
from app.utils.errors import AppError

HTTP_MESSAGES = {
    400: "Requisição inválida.",
    404: "Recurso não encontrado.",
    405: "Método não permitido para esta rota.",
    415: "Formato de conteúdo não suportado.",
}


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(AppError)
    def handle_app_error(exc: AppError):
        return error(exc.message, exc.status_code)

    @app.errorhandler(HTTPException)
    def handle_http_error(exc: HTTPException):
        message = HTTP_MESSAGES.get(exc.code, exc.description or "Erro na requisição.")
        return error(message, exc.code or 500)

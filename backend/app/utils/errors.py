class AppError(Exception):
    """Erro base da aplicação, com mensagem e status HTTP associados."""

    status_code = 400

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class ValidationError(AppError):
    """Dados de entrada inválidos ou incompletos."""

    status_code = 400


class BusinessRuleError(AppError):
    """Violação de regra de negócio (conflito com o estado atual)."""

    status_code = 409


class NotFoundError(AppError):
    """Recurso inexistente."""

    status_code = 404


class AuthenticationError(AppError):
    """Credenciais inválidas."""

    status_code = 401


class BackupError(AppError):
    """Falha operacional ao criar ou restaurar backups."""

    status_code = 500


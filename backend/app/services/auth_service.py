from werkzeug.security import check_password_hash

from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.utils.errors import AuthenticationError, ValidationError


class AuthService:
    """Autenticação de administradores."""

    def __init__(self, repository: UserRepository | None = None) -> None:
        self.repository = repository or UserRepository()

    def authenticate(self, username: str | None, password: str | None) -> User:
        username_normalizado = (username or "").strip()
        senha = password or ""

        if not username_normalizado or not senha:
            raise ValidationError("Informe usuário e senha.")

        user = self.repository.get_by_username(username_normalizado)
        if user is None or not check_password_hash(user.password_hash, senha):
            raise AuthenticationError("Usuário ou senha inválidos.")

        return user

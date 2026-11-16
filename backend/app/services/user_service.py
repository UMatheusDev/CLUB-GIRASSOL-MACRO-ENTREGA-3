from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.utils.errors import BusinessRuleError, ValidationError


class UserService:
    """Regras de negócio de usuários administradores."""

    def __init__(self, repository: UserRepository | None = None) -> None:
        self.repository = repository or UserRepository()

    def create_admin(self, username: str | None, password: str | None) -> User:
        """Cria o primeiro e único administrador (RN-18)."""
        username_normalizado = (username or "").strip()
        senha = password or ""

        if len(username_normalizado) < 3:
            raise ValidationError("O usuário deve ter pelo menos 3 caracteres.")
        if len(senha) < 8:
            raise ValidationError("A senha deve ter pelo menos 8 caracteres.")

        if self.repository.exists():
            raise BusinessRuleError(
                "Já existe um administrador cadastrado. "
                "A criação inicial é permitida apenas uma vez."
            )

        try:
            return self.repository.create(
                username=username_normalizado,
                password_hash=generate_password_hash(senha),
            )
        except IntegrityError as exc:
            raise BusinessRuleError("Este nome de usuário já está em uso.") from exc

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.user import User


class UserRepository:
    """Acesso a dados de User. Sem regras de negócio."""

    def exists(self) -> bool:
        return self.count() > 0

    def count(self) -> int:
        total = db.session.scalar(select(func.count()).select_from(User))
        return int(total or 0)

    def get_by_username(self, username: str) -> User | None:
        return db.session.scalar(select(User).where(User.username == username))

    def create(self, username: str, password_hash: str) -> User:
        user = User(username=username, password_hash=password_hash)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise
        db.session.refresh(user)
        return user

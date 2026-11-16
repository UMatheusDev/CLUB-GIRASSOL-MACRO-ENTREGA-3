from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TimestampMixin
from app.utils.datetime import iso_utc


class User(TimestampMixin, Base):
    """Administrador do sistema."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "created_at": iso_utc(self.created_at),
        }

    def __repr__(self) -> str:
        return f"<User id={self.id} username={self.username!r}>"

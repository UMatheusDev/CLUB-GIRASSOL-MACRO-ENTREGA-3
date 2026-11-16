from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin
from app.utils.datetime import iso_utc

if TYPE_CHECKING:
    from app.models.peca import Peca


class Consignante(TimestampMixin, Base):
    """Pessoa que deixa peças em consignação na loja."""

    __tablename__ = "consignantes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    cpf: Mapped[str] = mapped_column(String(14), unique=True, nullable=False)
    telefone: Mapped[str | None] = mapped_column(String(20))
    email: Mapped[str | None] = mapped_column(String(120))
    endereco: Mapped[str | None] = mapped_column(String(255))

    pecas: Mapped[list["Peca"]] = relationship(
        back_populates="consignante",
        lazy="selectin",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "nome": self.nome,
            "cpf": self.cpf,
            "telefone": self.telefone,
            "email": self.email,
            "endereco": self.endereco,
            "created_at": iso_utc(self.created_at),
        }

    def __repr__(self) -> str:
        return f"<Consignante id={self.id} nome={self.nome!r}>"

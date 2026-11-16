from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import FormaPagamento, enum_column

if TYPE_CHECKING:
    from app.models.venda import Venda


class Pagamento(Base):
    """Forma e valor de pagamento vinculados a uma venda (permite pagamento misto)."""

    __tablename__ = "pagamentos"
    __table_args__ = (
        CheckConstraint("valor >= 0", name="ck_pagamentos_valor_positivo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    venda_id: Mapped[int] = mapped_column(
        ForeignKey("vendas.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    forma_pagamento: Mapped[FormaPagamento] = mapped_column(
        enum_column(FormaPagamento, "ck_pagamentos_forma_pagamento"),
        nullable=False,
    )
    valor: Mapped[int] = mapped_column(Integer, nullable=False)

    venda: Mapped["Venda"] = relationship(back_populates="pagamentos")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "forma_pagamento": self.forma_pagamento.value,
            "valor": self.valor,
        }

    def __repr__(self) -> str:
        return (
            f"<Pagamento id={self.id} venda_id={self.venda_id} "
            f"forma={self.forma_pagamento!r}>"
        )

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin
from app.utils.datetime import iso_utc
from app.models.enums import StatusVenda, enum_column

if TYPE_CHECKING:
    from app.models.pagamento import Pagamento
    from app.models.peca import Peca


class Venda(TimestampMixin, Base):
    """Transação de venda, podendo agrupar várias peças e formas de pagamento."""

    __tablename__ = "vendas"
    __table_args__ = (
        CheckConstraint("valor_total >= 0", name="ck_vendas_valor_total_positivo"),
        CheckConstraint(
            "comissao_loja_total >= 0", name="ck_vendas_comissao_loja_total_positiva"
        ),
        CheckConstraint(
            "valor_consignantes_total >= 0", name="ck_vendas_valor_consignantes_total_positivo"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    identificador_grupo: Mapped[str] = mapped_column(
        String(32),
        unique=True,
        nullable=False,
        default=lambda: uuid.uuid4().hex,
    )
    valor_total: Mapped[int] = mapped_column(Integer, nullable=False)
    comissao_loja_total: Mapped[int] = mapped_column(Integer, nullable=False)
    valor_consignantes_total: Mapped[int] = mapped_column(Integer, nullable=False)
    status_venda: Mapped[StatusVenda] = mapped_column(
        enum_column(StatusVenda, "ck_vendas_status"),
        nullable=False,
        default=StatusVenda.CONCLUIDA,
        server_default=StatusVenda.CONCLUIDA.value,
    )

    itens: Mapped[list["VendaItem"]] = relationship(
        back_populates="venda",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    pagamentos: Mapped[list["Pagamento"]] = relationship(
        back_populates="venda",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "identificador_grupo": self.identificador_grupo,
            "valor_total": self.valor_total,
            "comissao_loja_total": self.comissao_loja_total,
            "valor_consignantes_total": self.valor_consignantes_total,
            "status_venda": self.status_venda.value,
            "created_at": iso_utc(self.created_at),
            "itens": [item.to_dict() for item in self.itens],
            "pagamentos": [pagamento.to_dict() for pagamento in self.pagamentos],
        }

    def __repr__(self) -> str:
        return f"<Venda id={self.id} grupo={self.identificador_grupo!r}>"


class VendaItem(Base):
    """Peça vendida dentro de uma venda, com valores congelados no momento da venda."""

    __tablename__ = "venda_itens"
    __table_args__ = (
        UniqueConstraint("venda_id", "peca_id", name="uq_venda_itens_venda_id_peca_id"),
        CheckConstraint("valor_vendido >= 0", name="ck_venda_itens_valor_vendido_positivo"),
        CheckConstraint(
            "comissao_loja BETWEEN 0 AND 100", name="ck_venda_itens_comissao_loja_intervalo"
        ),
        CheckConstraint(
            "comissao_consignante BETWEEN 0 AND 100",
            name="ck_venda_itens_comissao_consignante_intervalo",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    venda_id: Mapped[int] = mapped_column(
        ForeignKey("vendas.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    peca_id: Mapped[int] = mapped_column(
        ForeignKey("pecas.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    valor_vendido: Mapped[int] = mapped_column(Integer, nullable=False)
    comissao_loja: Mapped[int] = mapped_column(Integer, nullable=False)
    comissao_consignante: Mapped[int] = mapped_column(Integer, nullable=False)

    venda: Mapped["Venda"] = relationship(back_populates="itens")
    peca: Mapped["Peca"] = relationship(back_populates="venda_itens")

    def to_dict(self) -> dict:
        peca = self.peca
        return {
            "id": self.id,
            "peca_id": self.peca_id,
            "valor_vendido": self.valor_vendido,
            "comissao_loja": self.comissao_loja,
            "comissao_consignante": self.comissao_consignante,
            "peca": (
                {
                    "codigo": peca.codigo,
                    "descricao": peca.descricao,
                    "consignante": (
                        peca.consignante.nome if peca.consignante else None
                    ),
                }
                if peca is not None
                else None
            ),
        }

    def __repr__(self) -> str:
        return f"<VendaItem id={self.id} venda_id={self.venda_id} peca_id={self.peca_id}>"

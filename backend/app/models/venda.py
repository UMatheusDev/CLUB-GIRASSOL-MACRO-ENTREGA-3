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
from app.utils.money import dividir_valor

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
    desconto_total_centavos: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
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
            "desconto_total_centavos": self.desconto_total_centavos,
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
    valor_original_centavos: Mapped[int | None] = mapped_column(Integer)
    desconto_tipo: Mapped[str | None] = mapped_column(String(20))
    # Basis points: 1500 = 15%.
    desconto_percentual: Mapped[int | None] = mapped_column(Integer)
    desconto_centavos: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    comissao_loja: Mapped[int] = mapped_column(Integer, nullable=False)
    comissao_consignante: Mapped[int] = mapped_column(Integer, nullable=False)

    venda: Mapped["Venda"] = relationship(back_populates="itens")
    peca: Mapped["Peca"] = relationship(back_populates="venda_itens")

    def to_dict(self) -> dict:
        peca = self.peca
        valor_original = self.valor_original_centavos or self.valor_vendido
        loja_centavos, repasse_centavos = dividir_valor(
            self.valor_vendido, self.comissao_consignante
        )
        return {
            "id": self.id,
            "peca_id": self.peca_id,
            "valor_vendido": self.valor_vendido,
            "valor_original_centavos": valor_original,
            "valor_final_centavos": self.valor_vendido,
            "desconto_tipo": self.desconto_tipo,
            "desconto_percentual": self.desconto_percentual,
            "desconto_centavos": self.desconto_centavos or 0,
            "loja_centavos": loja_centavos,
            "repasse_centavos": repasse_centavos,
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

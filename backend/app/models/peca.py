import re
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.core.database import Base, TimestampMixin
from app.utils.datetime import iso_utc
from app.models.enums import StatusPeca, enum_column

if TYPE_CHECKING:
    from app.models.consignante import Consignante
    from app.models.venda import VendaItem

CODIGO_PATTERN = re.compile(r"^CG-\d{4}$")


class Peca(TimestampMixin, Base):
    """Peça de roupa ou acessório em consignação."""

    __tablename__ = "pecas"
    __table_args__ = (
        CheckConstraint("valor_venda >= 0", name="ck_pecas_valor_venda_positivo"),
        CheckConstraint(
            "comissao_loja BETWEEN 0 AND 100", name="ck_pecas_comissao_loja_intervalo"
        ),
        CheckConstraint(
            "comissao_consignante BETWEEN 0 AND 100",
            name="ck_pecas_comissao_consignante_intervalo",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    codigo: Mapped[str] = mapped_column(String(7), unique=True, nullable=False)
    consignante_id: Mapped[int] = mapped_column(
        ForeignKey("consignantes.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    foto_path: Mapped[str | None] = mapped_column(String(255))
    descricao: Mapped[str | None] = mapped_column(Text)
    categoria: Mapped[str | None] = mapped_column(String(60))
    marca: Mapped[str | None] = mapped_column(String(60))
    tamanho: Mapped[str | None] = mapped_column(String(20))
    cor: Mapped[str | None] = mapped_column(String(40))
    valor_venda: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[StatusPeca] = mapped_column(
        enum_column(StatusPeca, "ck_pecas_status"),
        nullable=False,
        default=StatusPeca.DISPONIVEL,
        server_default=StatusPeca.DISPONIVEL.value,
    )
    comissao_loja: Mapped[int] = mapped_column(
        Integer, nullable=False, default=65, server_default="65"
    )
    comissao_consignante: Mapped[int] = mapped_column(
        Integer, nullable=False, default=35, server_default="35"
    )
    desconto_tipo: Mapped[str | None] = mapped_column(String(20))
    # Basis points: 1500 = 15%.
    desconto_percentual: Mapped[int | None] = mapped_column(Integer)
    desconto_centavos: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )

    consignante: Mapped["Consignante"] = relationship(back_populates="pecas")
    venda_itens: Mapped[list["VendaItem"]] = relationship(
        back_populates="peca",
        lazy="selectin",
    )

    @validates("codigo")
    def validar_codigo(self, _key: str, codigo: str) -> str:
        codigo_normalizado = codigo.strip().upper()
        if not CODIGO_PATTERN.match(codigo_normalizado):
            raise ValueError("codigo da peca deve seguir o formato CG-####")
        return codigo_normalizado

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "codigo": self.codigo,
            "consignante_id": self.consignante_id,
            "foto_path": self.foto_path,
            "descricao": self.descricao,
            "categoria": self.categoria,
            "marca": self.marca,
            "tamanho": self.tamanho,
            "cor": self.cor,
            "valor_venda": self.valor_venda,
            "status": self.status.value,
            "comissao_loja": self.comissao_loja,
            "comissao_consignante": self.comissao_consignante,
            "desconto_tipo": self.desconto_tipo,
            "desconto_percentual": self.desconto_percentual,
            "desconto_centavos": self.desconto_centavos or 0,
            "valor_com_desconto_centavos": self.valor_venda
            - (self.desconto_centavos or 0),
            "em_promocao": (self.desconto_centavos or 0) > 0,
            "created_at": iso_utc(self.created_at),
        }

    def __repr__(self) -> str:
        return f"<Peca id={self.id} codigo={self.codigo!r}>"

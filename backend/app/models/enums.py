import enum

from sqlalchemy import Enum


class StatusPeca(str, enum.Enum):
    DISPONIVEL = "Disponivel"
    VENDIDA = "Vendida"
    CANCELADA = "Cancelada"


class StatusVenda(str, enum.Enum):
    CONCLUIDA = "Concluida"
    CANCELADA = "Cancelada"


class FormaPagamento(str, enum.Enum):
    PIX = "Pix"
    DINHEIRO = "Dinheiro"
    CARTAO_CREDITO = "Cartao de Credito"
    CREDITO_CLUB = "Credito Club"
    NAO_INFORMADO = "Nao Informado"


def enum_column(enum_class: type[enum.Enum], name: str) -> Enum:
    """Enum persistido como VARCHAR + CHECK (portável entre SQLite e PostgreSQL)."""
    return Enum(
        enum_class,
        name=name,
        native_enum=False,
        length=30,
        create_constraint=True,
        validate_strings=True,
        values_callable=lambda members: [member.value for member in members],
    )

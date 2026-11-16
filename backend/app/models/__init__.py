"""Modelos de dados do Club Girassol.

Importar este pacote registra todas as tabelas no metadata da Base,
o que permite ao Alembic (autogenerate) enxergar o schema completo.
"""

from app.core.database import Base, TimestampMixin
from app.models.consignante import Consignante
from app.models.pagamento import Pagamento
from app.models.peca import Peca
from app.models.user import User
from app.models.venda import Venda, VendaItem

__all__ = [
    "Base",
    "TimestampMixin",
    "User",
    "Consignante",
    "Peca",
    "Venda",
    "VendaItem",
    "Pagamento",
]

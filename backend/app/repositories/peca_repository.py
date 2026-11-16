from sqlalchemy import func, select

from app.extensions import db
from app.models.peca import Peca


class PecaRepository:
    """Consultas de Peca usadas por outras regras de negócio."""

    def count_by_consignante(self, consignante_id: int) -> int:
        total = db.session.scalar(
            select(func.count())
            .select_from(Peca)
            .where(Peca.consignante_id == consignante_id)
        )
        return int(total or 0)

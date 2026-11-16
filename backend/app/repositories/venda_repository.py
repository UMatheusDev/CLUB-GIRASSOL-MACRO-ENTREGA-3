from sqlalchemy import select

from app.extensions import db
from app.models.peca import Peca
from app.models.venda import Venda


class VendaRepository:
    """Acesso a dados de Venda e das peças envolvidas. Sem regras de negócio."""

    def get_pecas_por_ids(self, peca_ids: list[int]) -> list[Peca]:
        # FOR UPDATE é ignorado pelo SQLite e passa a proteger no PostgreSQL.
        stmt = select(Peca).where(Peca.id.in_(peca_ids)).with_for_update()
        return list(db.session.scalars(stmt).all())

    def registrar_venda(self, venda: Venda) -> Venda:
        """Persiste venda + itens + pagamentos + status das peças em um único commit."""
        db.session.add(venda)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
        db.session.refresh(venda)
        return venda

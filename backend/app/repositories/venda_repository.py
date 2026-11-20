from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models.peca import Peca
from app.models.venda import Venda, VendaItem


class VendaRepository:
    """Acesso a dados de Venda e das peças envolvidas. Sem regras de negócio."""

    def get_pecas_por_ids(self, peca_ids: list[int]) -> list[Peca]:
        # FOR UPDATE é ignorado pelo SQLite e passa a proteger no PostgreSQL.
        stmt = select(Peca).where(Peca.id.in_(peca_ids)).with_for_update()
        return list(db.session.scalars(stmt).all())

    def list_all(self) -> list[Venda]:
        stmt = (
            select(Venda)
            .options(
                selectinload(Venda.itens)
                .selectinload(VendaItem.peca)
                .selectinload(Peca.consignante),
                selectinload(Venda.pagamentos),
            )
            .order_by(Venda.created_at.desc(), Venda.id.desc())
        )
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

    def get_by_id(self, venda_id: int) -> Venda | None:
        stmt = (
            select(Venda)
            .options(
                selectinload(Venda.itens).selectinload(VendaItem.peca),
                selectinload(Venda.pagamentos),
            )
            .where(Venda.id == venda_id)
        )
        return db.session.scalar(stmt)

    def peca_tem_outra_venda(self, peca_id: int, venda_id: int) -> bool:
        total = db.session.scalar(
            select(func.count())
            .select_from(VendaItem)
            .where(
                VendaItem.peca_id == peca_id,
                VendaItem.venda_id != venda_id,
            )
        )
        return bool(total)

    def excluir(self, venda: Venda) -> None:
        """Remove a venda, itens e pagamentos em um único commit."""
        db.session.delete(venda)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise

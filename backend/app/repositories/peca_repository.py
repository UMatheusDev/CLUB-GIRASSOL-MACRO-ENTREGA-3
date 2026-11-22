from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.consignante import Consignante
from app.models.peca import Peca
from app.models.venda import VendaItem


class PecaRepository:
    """Acesso a dados de Peca. Sem regras de negócio."""

    def create(self, peca: Peca) -> Peca:
        db.session.add(peca)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise
        db.session.refresh(peca)
        return peca

    def save(self, peca: Peca) -> Peca:
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise
        db.session.refresh(peca)
        return peca

    def delete(self, peca: Peca) -> None:
        db.session.delete(peca)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise

    def get_by_id(self, peca_id: int) -> Peca | None:
        return db.session.get(Peca, peca_id)

    def list_codigos(self) -> list[str]:
        return list(db.session.scalars(select(Peca.codigo)).all())

    def count_venda_itens(self, peca_id: int) -> int:
        total = db.session.scalar(
            select(func.count())
            .select_from(VendaItem)
            .where(VendaItem.peca_id == peca_id)
        )
        return int(total or 0)

    def count_by_consignante(self, consignante_id: int) -> int:
        total = db.session.scalar(
            select(func.count())
            .select_from(Peca)
            .where(Peca.consignante_id == consignante_id)
        )
        return int(total or 0)

    def list_all(
        self,
        busca: str | None = None,
        status: str | None = None,
        consignante_id: int | None = None,
        tipo_comissao: str = "todas",
    ) -> list[Peca]:
        query = select(Peca)
        if busca:
            termo = f"%{busca.strip()}%"
            query = query.join(
                Consignante, Peca.consignante_id == Consignante.id
            ).where(
                or_(
                    Peca.codigo.ilike(termo),
                    Peca.descricao.ilike(termo),
                    Peca.marca.ilike(termo),
                    Peca.categoria.ilike(termo),
                    Consignante.nome.ilike(termo),
                )
            )
        if status:
            query = query.where(Peca.status == status)
        if consignante_id is not None:
            query = query.where(Peca.consignante_id == consignante_id)
        if tipo_comissao == "fixa":
            query = query.where(
                Peca.comissao_loja == 65,
                Peca.comissao_consignante == 35,
            )
        elif tipo_comissao == "variavel":
            query = query.where(
                or_(
                    Peca.comissao_loja != 65,
                    Peca.comissao_consignante != 35,
                )
            )
        query = query.order_by(Peca.codigo)
        return list(db.session.scalars(query).all())

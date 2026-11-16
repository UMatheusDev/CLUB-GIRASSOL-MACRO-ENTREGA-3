from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.consignante import Consignante


class ConsignanteRepository:
    """Acesso a dados de Consignante. Sem regras de negócio."""

    def create(self, consignante: Consignante) -> Consignante:
        db.session.add(consignante)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise
        db.session.refresh(consignante)
        return consignante

    def save(self, consignante: Consignante) -> Consignante:
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise
        db.session.refresh(consignante)
        return consignante

    def delete(self, consignante: Consignante) -> None:
        db.session.delete(consignante)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise

    def get_by_id(self, consignante_id: int) -> Consignante | None:
        return db.session.get(Consignante, consignante_id)

    def get_by_cpf(self, cpf: str) -> Consignante | None:
        return db.session.scalar(select(Consignante).where(Consignante.cpf == cpf))

    def cpf_em_uso(self, cpf: str, ignorar_id: int | None = None) -> bool:
        query = select(Consignante.id).where(Consignante.cpf == cpf)
        if ignorar_id is not None:
            query = query.where(Consignante.id != ignorar_id)
        return db.session.scalar(query.limit(1)) is not None

    def list_all(self, busca: str | None = None) -> list[Consignante]:
        query = select(Consignante)
        if busca:
            termo = f"%{busca.strip()}%"
            query = query.where(
                or_(
                    Consignante.nome.ilike(termo),
                    Consignante.cpf.ilike(termo),
                    Consignante.email.ilike(termo),
                )
            )
        query = query.order_by(Consignante.nome)
        return list(db.session.scalars(query).all())

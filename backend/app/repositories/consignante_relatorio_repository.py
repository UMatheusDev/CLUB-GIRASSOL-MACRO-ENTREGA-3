from datetime import datetime

from sqlalchemy import func, select

from app.extensions import db
from app.models.consignante import Consignante
from app.models.enums import StatusPeca, StatusVenda
from app.models.peca import Peca
from app.models.venda import Venda, VendaItem


class ConsignanteRelatorioRepository:
    """Consultas dos relatórios por consignante. Sem regras de negócio."""

    def obter(self, consignante_id: int) -> Consignante | None:
        return db.session.get(Consignante, consignante_id)

    def contar_pecas(self, consignante_id: int) -> int:
        total = db.session.scalar(
            select(func.count())
            .select_from(Peca)
            .where(Peca.consignante_id == consignante_id)
        )
        return int(total or 0)

    def contar_pecas_disponiveis(self, consignante_id: int) -> int:
        total = db.session.scalar(
            select(func.count())
            .select_from(Peca)
            .where(
                Peca.consignante_id == consignante_id,
                Peca.status == StatusPeca.DISPONIVEL,
            )
        )
        return int(total or 0)

    def vendas_periodo(
        self,
        consignante_id: int,
        inicio: datetime | None,
        fim: datetime | None,
    ) -> list:
        filtros = [
            Peca.consignante_id == consignante_id,
            Venda.status_venda == StatusVenda.CONCLUIDA,
        ]
        if inicio is not None:
            filtros.append(Venda.created_at >= inicio)
        if fim is not None:
            filtros.append(Venda.created_at < fim)

        stmt = (
            select(VendaItem, Venda, Peca)
            .join(Venda, VendaItem.venda_id == Venda.id)
            .join(Peca, VendaItem.peca_id == Peca.id)
            .where(*filtros)
            .order_by(Venda.created_at.asc(), VendaItem.id.asc())
        )
        return list(db.session.execute(stmt).all())

    def pecas(
        self,
        consignante_id: int,
        inicio: datetime | None = None,
        fim: datetime | None = None,
        status: StatusPeca | None = None,
    ) -> list[Peca]:
        filtros = [Peca.consignante_id == consignante_id]
        if inicio is not None:
            filtros.append(Peca.created_at >= inicio)
        if fim is not None:
            filtros.append(Peca.created_at < fim)
        if status is not None:
            filtros.append(Peca.status == status)

        stmt = select(Peca).where(*filtros).order_by(Peca.codigo.asc())
        return list(db.session.scalars(stmt).all())

    def ultimas_vendas_por_pecas(self, peca_ids: list[int]) -> dict[int, tuple]:
        if not peca_ids:
            return {}

        stmt = (
            select(VendaItem, Venda)
            .join(Venda, VendaItem.venda_id == Venda.id)
            .where(
                VendaItem.peca_id.in_(peca_ids),
                Venda.status_venda == StatusVenda.CONCLUIDA,
            )
            .order_by(Venda.created_at.desc(), VendaItem.id.desc())
        )

        ultimas: dict[int, tuple] = {}
        for item, venda in db.session.execute(stmt).all():
            ultimas.setdefault(item.peca_id, (item, venda))
        return ultimas

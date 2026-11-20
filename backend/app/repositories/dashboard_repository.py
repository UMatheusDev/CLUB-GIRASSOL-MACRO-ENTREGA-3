from datetime import datetime

from sqlalchemy import extract, func, select

from app.extensions import db
from app.models.consignante import Consignante
from app.models.enums import StatusPeca, StatusVenda
from app.models.peca import Peca
from app.models.venda import Venda, VendaItem


class DashboardRepository:
    """Consultas agregadas para os indicadores. Sem regras de negócio."""

    @staticmethod
    def _filtros_vendas(inicio: datetime, fim: datetime) -> list:
        return [
            Venda.status_venda == StatusVenda.CONCLUIDA,
            Venda.created_at >= inicio,
            Venda.created_at < fim,
        ]

    def count_consignantes_ativas(self) -> int:
        total = db.session.scalar(
            select(func.count(func.distinct(Peca.consignante_id))).where(
                Peca.status == StatusPeca.DISPONIVEL
            )
        )
        return int(total or 0)

    def count_consignantes_total(self) -> int:
        total = db.session.scalar(
            select(func.count()).select_from(Consignante)
        )
        return int(total or 0)

    def count_pecas_total(self) -> int:
        total = db.session.scalar(select(func.count()).select_from(Peca))
        return int(total or 0)

    def count_pecas_em_estoque(self) -> int:
        total = db.session.scalar(
            select(func.count())
            .select_from(Peca)
            .where(Peca.status == StatusPeca.DISPONIVEL)
        )
        return int(total or 0)

    def resumo_vendas(self, inicio: datetime, fim: datetime) -> tuple[int, int]:
        total_vendas, faturamento = db.session.execute(
            select(
                func.count(Venda.id),
                func.coalesce(func.sum(Venda.valor_total), 0),
            ).where(*self._filtros_vendas(inicio, fim))
        ).one()
        return int(total_vendas or 0), int(faturamento or 0)

    def pecas_vendidas(self, inicio: datetime, fim: datetime) -> int:
        total = db.session.scalar(
            select(func.count(VendaItem.id))
            .select_from(VendaItem)
            .join(Venda, VendaItem.venda_id == Venda.id)
            .where(*self._filtros_vendas(inicio, fim))
        )
        return int(total or 0)

    def _top_por_coluna(self, coluna, inicio: datetime, fim: datetime):
        return db.session.execute(
            select(coluna, func.count(VendaItem.id).label("quantidade"))
            .select_from(VendaItem)
            .join(Venda, VendaItem.venda_id == Venda.id)
            .join(Peca, VendaItem.peca_id == Peca.id)
            .where(
                *self._filtros_vendas(inicio, fim),
                coluna.is_not(None),
                coluna != "",
            )
            .group_by(coluna)
            .order_by(func.count(VendaItem.id).desc(), coluna.asc())
            .limit(1)
        ).first()

    def categoria_mais_vendida(self, inicio: datetime, fim: datetime):
        return self._top_por_coluna(Peca.categoria, inicio, fim)

    def marca_mais_vendida(self, inicio: datetime, fim: datetime):
        return self._top_por_coluna(Peca.marca, inicio, fim)

    def ranking_consignantes(
        self, inicio: datetime, fim: datetime, limite: int = 5
    ) -> list:
        quantidade = func.count(VendaItem.id).label("quantidade")
        valor = func.coalesce(func.sum(VendaItem.valor_vendido), 0).label("valor")

        return list(
            db.session.execute(
                select(Consignante.id, Consignante.nome, quantidade, valor)
                .select_from(VendaItem)
                .join(Venda, VendaItem.venda_id == Venda.id)
                .join(Peca, VendaItem.peca_id == Peca.id)
                .join(Consignante, Peca.consignante_id == Consignante.id)
                .where(*self._filtros_vendas(inicio, fim))
                .group_by(Consignante.id, Consignante.nome)
                .order_by(quantidade.desc(), valor.desc())
                .limit(limite)
            ).all()
        )

    def faturamento_por_mes(
        self, inicio: datetime, fim: datetime
    ) -> list[tuple[int, int, int]]:
        ano = extract("year", Venda.created_at).label("ano")
        mes = extract("month", Venda.created_at).label("mes")

        linhas = db.session.execute(
            select(
                ano,
                mes,
                func.coalesce(func.sum(Venda.valor_total), 0),
            )
            .where(*self._filtros_vendas(inicio, fim))
            .group_by(ano, mes)
            .order_by(ano, mes)
        ).all()

        return [
            (int(linha[0]), int(linha[1]), int(linha[2] or 0)) for linha in linhas
        ]

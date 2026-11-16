from datetime import datetime

from sqlalchemy import Integer, func, select

from app.extensions import db
from app.models.consignante import Consignante
from app.models.enums import StatusVenda
from app.models.pagamento import Pagamento
from app.models.peca import Peca
from app.models.venda import Venda, VendaItem


class RelatorioRepository:
    """Consultas agregadas do relatório financeiro. Sem regras de negócio."""

    @staticmethod
    def _filtros_vendas(inicio: datetime, fim: datetime) -> list:
        return [
            Venda.status_venda == StatusVenda.CONCLUIDA,
            Venda.created_at >= inicio,
            Venda.created_at < fim,
        ]

    def resumo_vendas(self, inicio: datetime, fim: datetime) -> tuple[int, int, int, int]:
        total_vendas, total_bruto, comissao_loja, valor_consignantes = (
            db.session.execute(
                select(
                    func.count(Venda.id),
                    func.coalesce(func.sum(Venda.valor_total), 0),
                    func.coalesce(func.sum(Venda.comissao_loja_total), 0),
                    func.coalesce(func.sum(Venda.valor_consignantes_total), 0),
                ).where(*self._filtros_vendas(inicio, fim))
            ).one()
        )

        return (
            int(total_vendas or 0),
            int(total_bruto or 0),
            int(comissao_loja or 0),
            int(valor_consignantes or 0),
        )

    def por_forma_pagamento(self, inicio: datetime, fim: datetime) -> list:
        return list(
            db.session.execute(
                select(
                    Pagamento.forma_pagamento,
                    func.coalesce(func.sum(Pagamento.valor), 0),
                )
                .join(Venda, Pagamento.venda_id == Venda.id)
                .where(*self._filtros_vendas(inicio, fim))
                .group_by(Pagamento.forma_pagamento)
            ).all()
        )

    def por_consignante(self, inicio: datetime, fim: datetime) -> list:
        # Mesmo arredondamento do serviço de vendas, feito no banco em centavos.
        parte_consignante = func.cast(
            (
                VendaItem.valor_vendido * VendaItem.comissao_consignante + 50
            )
            / 100,
            Integer,
        )
        valor_a_receber = func.coalesce(func.sum(parte_consignante), 0).label(
            "valor_a_receber"
        )
        quantidade = func.count(VendaItem.id).label("quantidade")

        return list(
            db.session.execute(
                select(
                    Consignante.id,
                    Consignante.nome,
                    quantidade,
                    valor_a_receber,
                )
                .select_from(VendaItem)
                .join(Venda, VendaItem.venda_id == Venda.id)
                .join(Peca, VendaItem.peca_id == Peca.id)
                .join(Consignante, Peca.consignante_id == Consignante.id)
                .where(*self._filtros_vendas(inicio, fim))
                .group_by(Consignante.id, Consignante.nome)
                .order_by(valor_a_receber.desc(), Consignante.nome.asc())
            ).all()
        )

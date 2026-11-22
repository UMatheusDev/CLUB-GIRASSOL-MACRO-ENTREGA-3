from datetime import date, datetime, time, timedelta, timezone

from flask import current_app

from app.models.enums import FormaPagamento
from app.repositories.relatorio_repository import RelatorioRepository
from app.utils.errors import ValidationError


def _parse_data(valor: str | None, padrao: date) -> date:
    if not valor:
        return padrao

    try:
        return datetime.strptime(valor, "%Y-%m-%d").date()
    except (TypeError, ValueError) as exc:
        raise ValidationError(
            "Data inválida. Use o formato AAAA-MM-DD."
        ) from exc


class RelatorioService:
    """Relatório financeiro por período (prestação de contas)."""

    def __init__(
        self,
        repository: RelatorioRepository | None = None,
        agora: datetime | None = None,
    ) -> None:
        self.repository = repository or RelatorioRepository()
        self._agora = agora

    def gerar(self, data_inicio: str | None, data_fim: str | None) -> dict:
        offset = timedelta(
            minutes=current_app.config.get("TIMEZONE_OFFSET_MINUTES", -180)
        )
        agora_local = (
            self._agora or datetime.now(timezone.utc).replace(tzinfo=None)
        ) + offset
        hoje = agora_local.date()

        inicio_data = _parse_data(data_inicio, hoje.replace(day=1))
        fim_data = _parse_data(data_fim, hoje)

        if inicio_data > fim_data:
            raise ValidationError(
                "A data inicial não pode ser posterior à data final."
            )

        inicio = datetime.combine(inicio_data, time.min) - offset
        fim = datetime.combine(fim_data + timedelta(days=1), time.min) - offset

        (
            total_vendas,
            total_bruto,
            comissao_loja,
            valor_consignantes,
            total_descontos,
        ) = self.repository.resumo_vendas(inicio, fim)

        formas = {forma.value: 0 for forma in FormaPagamento}
        for forma, valor in self.repository.por_forma_pagamento(inicio, fim):
            chave = getattr(forma, "value", forma)
            formas[chave] = int(valor or 0)

        consignantes = [
            {
                "consignante_id": int(linha[0]),
                "nome": linha[1],
                "quantidade_pecas": int(linha[2]),
                "valor_a_receber": int(linha[3] or 0),
                "desconto_concedido": int(linha[4] or 0),
            }
            for linha in self.repository.por_consignante(inicio, fim)
        ]

        return {
            "periodo": {
                "data_inicio": inicio_data.isoformat(),
                "data_fim": fim_data.isoformat(),
            },
            "resumo": {
                "total_vendas": total_vendas,
                "total_bruto": total_bruto,
                "comissao_loja": comissao_loja,
                "valor_consignantes": valor_consignantes,
                "total_descontos": total_descontos,
                "ticket_medio": (
                    total_bruto // total_vendas if total_vendas else 0
                ),
            },
            "por_consignante": consignantes,
            "por_forma_pagamento": formas,
        }

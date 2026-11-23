from datetime import datetime, timedelta, timezone

from flask import current_app

from app.repositories.dashboard_repository import DashboardRepository


def _mes_menos(ano: int, mes: int, meses: int) -> tuple[int, int]:
    total = ano * 12 + (mes - 1) - meses
    return total // 12, total % 12 + 1


class DashboardService:
    """Indicadores de desempenho do mês atual."""

    def __init__(
        self,
        repository: DashboardRepository | None = None,
        agora: datetime | None = None,
    ) -> None:
        self.repository = repository or DashboardRepository()
        self._agora = agora

    def obter_indicadores(self) -> dict:
        offset = timedelta(
            minutes=current_app.config.get("TIMEZONE_OFFSET_MINUTES", -180)
        )
        agora_utc = self._agora or datetime.now(timezone.utc).replace(tzinfo=None)
        agora_local = agora_utc + offset

        inicio_local = agora_local.replace(
            day=1, hour=0, minute=0, second=0, microsecond=0
        )
        ano_proximo, mes_proximo = _mes_menos(
            inicio_local.year, inicio_local.month, -1
        )
        fim_local = inicio_local.replace(year=ano_proximo, month=mes_proximo)

        inicio = inicio_local - offset
        fim = fim_local - offset

        total_vendas, faturamento = self.repository.resumo_vendas(inicio, fim)
        categoria = self.repository.categoria_mais_vendida(inicio, fim)
        marca = self.repository.marca_mais_vendida(inicio, fim)

        return {
            "periodo": {
                "mes": inicio_local.strftime("%Y-%m"),
                "inicio": inicio.isoformat(),
                "fim": fim.isoformat(),
            },
            "consignantes_ativas": self.repository.count_consignantes_ativas(),
            "total_consignantes": self.repository.count_consignantes_total(),
            "total_pecas": self.repository.count_pecas_total(),
            "pecas_em_estoque": self.repository.count_pecas_em_estoque(),
            "pecas_vendidas_mes": self.repository.pecas_vendidas(inicio, fim),
            "total_vendas_mes": total_vendas,
            "faturamento_mes": faturamento,
            "ticket_medio_mes": faturamento // total_vendas if total_vendas else 0,
            "categoria_mais_vendida": (
                {"nome": categoria[0], "quantidade": int(categoria[1])}
                if categoria
                else None
            ),
            "marca_mais_vendida": (
                {"nome": marca[0], "quantidade": int(marca[1])} if marca else None
            ),
            "top_consignantes": [
                {
                    "id": int(linha[0]),
                    "nome": linha[1],
                    "quantidade": int(linha[2]),
                    "valor_total": int(linha[3] or 0),
                }
                for linha in self.repository.ranking_consignantes(inicio, fim)
            ],
            "faturamento_dias": self._serie_faturamento_diaria(
                inicio, fim, agora_local
            ),
        }

    def _serie_faturamento_diaria(
        self, inicio: datetime, fim: datetime, referencia_local: datetime
    ) -> list[dict]:
        por_dia = {
            dia: valor
            for dia, valor in self.repository.faturamento_por_dia(inicio, fim)
        }

        return [
            {
                "dia": (
                    f"{referencia_local.year:04d}-"
                    f"{referencia_local.month:02d}-{dia:02d}"
                ),
                "faturamento": por_dia.get(dia, 0),
            }
            for dia in range(1, referencia_local.day + 1)
        ]

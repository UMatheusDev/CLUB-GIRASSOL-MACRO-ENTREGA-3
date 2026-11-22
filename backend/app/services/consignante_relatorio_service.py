from app.models.consignante import Consignante
from app.models.enums import StatusPeca
from app.repositories.consignante_relatorio_repository import (
    ConsignanteRelatorioRepository,
)
from app.services.venda_service import dividir_valor
from app.utils.datetime import iso_utc
from app.utils.errors import NotFoundError, ValidationError
from app.utils.periodo import (
    agora_local,
    datetime_local,
    intervalo_utc,
    parse_data,
)


class ConsignanteRelatorioService:
    """Relatórios de consignação e de peças por consignante."""

    def __init__(self, repository: ConsignanteRelatorioRepository | None = None):
        self.repository = repository or ConsignanteRelatorioRepository()

    def _obter_consignante(self, consignante_id: int) -> Consignante:
        consignante = self.repository.obter(consignante_id)
        if consignante is None:
            raise NotFoundError("Consignante não encontrada.")
        return consignante

    @staticmethod
    def _consignante_dict(consignante: Consignante) -> dict:
        return {
            "id": consignante.id,
            "nome": consignante.nome,
            "cpf": consignante.cpf,
            "telefone": consignante.telefone,
            "email": consignante.email,
        }

    def relatorio_consignacao(
        self,
        consignante_id: int,
        data_inicio: str | None = None,
        data_fim: str | None = None,
    ) -> dict:
        consignante = self._obter_consignante(consignante_id)

        hoje = agora_local().date()
        inicio_data = parse_data(data_inicio, "Data inicial") or hoje.replace(day=1)
        fim_data = parse_data(data_fim, "Data final") or hoje
        inicio, fim = intervalo_utc(inicio_data, fim_data)

        linhas = self.repository.vendas_periodo(consignante.id, inicio, fim)

        itens = []
        acumulado = 0
        total_vendido = 0
        total_loja = 0
        total_repasse = 0
        total_descontos = 0
        percentuais: set[int] = set()

        for item, venda, peca in linhas:
            valor_original = item.valor_original_centavos or item.valor_vendido
            desconto_centavos = item.desconto_centavos or 0
            loja_centavos, repasse_centavos = dividir_valor(
                item.valor_vendido, item.comissao_consignante
            )
            acumulado += repasse_centavos
            total_vendido += item.valor_vendido
            total_loja += loja_centavos
            total_repasse += repasse_centavos
            total_descontos += desconto_centavos
            percentuais.add(item.comissao_consignante)

            local = datetime_local(venda.created_at)
            itens.append(
                {
                    "data_venda": iso_utc(venda.created_at),
                    "data_venda_formatada": (
                        local.strftime("%d/%m/%Y") if local else ""
                    ),
                    "peca_id": item.peca_id,
                    "codigo": peca.codigo,
                    "descricao": peca.descricao,
                    "percentual_loja": item.comissao_loja,
                    "percentual_consignante": item.comissao_consignante,
                    "valor_original_centavos": valor_original,
                    "valor_centavos": item.valor_vendido,
                    "desconto_tipo": item.desconto_tipo,
                    "desconto_percentual": item.desconto_percentual,
                    "desconto_centavos": desconto_centavos,
                    "loja_centavos": loja_centavos,
                    "repasse_centavos": repasse_centavos,
                    "acumulado_repasse_centavos": acumulado,
                }
            )

        if not percentuais:
            resumo_comissao = "—"
        elif len(percentuais) == 1:
            resumo_comissao = f"{next(iter(percentuais))}%"
        else:
            resumo_comissao = "Comissão variável"

        return {
            "consignante": {
                **self._consignante_dict(consignante),
                "resumo_comissao": resumo_comissao,
            },
            "periodo": {
                "data_inicio": inicio_data.isoformat(),
                "data_fim": fim_data.isoformat(),
            },
            "resumo": {
                "pecas_cadastradas": self.repository.contar_pecas(
                    consignante.id
                ),
                "pecas_disponiveis": self.repository.contar_pecas_disponiveis(
                    consignante.id
                ),
                "pecas_vendidas": len(itens),
                "total_vendido_centavos": total_vendido,
                "total_descontos_centavos": total_descontos,
                "total_loja_centavos": total_loja,
                "total_repasse_centavos": total_repasse,
            },
            "itens": itens,
        }

    @staticmethod
    def _status_filtro(valor: str | None) -> StatusPeca | None:
        normalizado = (valor or "todas").strip().casefold()
        mapa = {
            "todas": None,
            "disponivel": StatusPeca.DISPONIVEL,
            "vendida": StatusPeca.VENDIDA,
        }
        if normalizado not in mapa:
            raise ValidationError(
                "Status inválido. Use: todas, disponivel ou vendida."
            )
        return mapa[normalizado]

    @staticmethod
    def _tipo_filtro(valor: str | None) -> str:
        normalizado = (valor or "todas").strip().casefold()
        if normalizado not in {"todas", "fixa", "variavel"}:
            raise ValidationError(
                "Tipo de comissão inválido. Use: todas, fixa ou variavel."
            )
        return normalizado

    def relatorio_pecas(
        self,
        consignante_id: int,
        data_inicio: str | None = None,
        data_fim: str | None = None,
        status: str | None = None,
        tipo_comissao: str | None = None,
    ) -> dict:
        consignante = self._obter_consignante(consignante_id)
        inicio_data = parse_data(data_inicio, "Data inicial")
        fim_data = parse_data(data_fim, "Data final")
        inicio, fim = intervalo_utc(inicio_data, fim_data)
        status_filtro = self._status_filtro(status)
        tipo_filtro = self._tipo_filtro(tipo_comissao)

        pecas = self.repository.pecas(
            consignante.id, inicio, fim, status_filtro
        )
        ultimas_vendas = self.repository.ultimas_vendas_por_pecas(
            [peca.id for peca in pecas]
        )

        grupos = {
            "fixa": {
                "total_pecas": 0,
                "valor_total_centavos": 0,
                "loja_total_centavos": 0,
                "repasse_total_centavos": 0,
                "itens": [],
            },
            "variavel": {
                "total_pecas": 0,
                "valor_total_centavos": 0,
                "loja_total_centavos": 0,
                "repasse_total_centavos": 0,
                "itens": [],
            },
        }

        total_pecas = 0
        valor_total = 0
        loja_total = 0
        repasse_total = 0

        for peca in pecas:
            valor_original = peca.valor_venda
            desconto_tipo = peca.desconto_tipo
            desconto_percentual = peca.desconto_percentual
            desconto_centavos = peca.desconto_centavos or 0
            valor = valor_original - desconto_centavos
            percentual_loja = peca.comissao_loja
            percentual_consignante = peca.comissao_consignante

            venda = ultimas_vendas.get(peca.id)
            if peca.status == StatusPeca.VENDIDA and venda is not None:
                item, _ = venda
                valor_original = (
                    item.valor_original_centavos or item.valor_vendido
                )
                desconto_tipo = item.desconto_tipo
                desconto_percentual = item.desconto_percentual
                desconto_centavos = item.desconto_centavos or 0
                valor = item.valor_vendido
                percentual_loja = item.comissao_loja
                percentual_consignante = item.comissao_consignante

            loja_centavos, repasse_centavos = dividir_valor(
                valor, percentual_consignante
            )
            fixa = percentual_loja == 65 and percentual_consignante == 35
            chave = "fixa" if fixa else "variavel"
            tipo = "Fixa" if fixa else "Variável"

            if tipo_filtro != "todas" and chave != tipo_filtro:
                continue

            local = datetime_local(peca.created_at)
            item = {
                "id": peca.id,
                "codigo": peca.codigo,
                "descricao": peca.descricao,
                "categoria": peca.categoria,
                "marca": peca.marca,
                "tamanho": peca.tamanho,
                "cor": peca.cor,
                "foto_path": peca.foto_path,
                "tipo_comissao": tipo,
                "percentual_loja": percentual_loja,
                "percentual_consignante": percentual_consignante,
                "valor_original_centavos": valor_original,
                "valor_centavos": valor,
                "valor_com_desconto_centavos": valor,
                "desconto_tipo": desconto_tipo,
                "desconto_percentual": desconto_percentual,
                "desconto_centavos": desconto_centavos,
                "em_promocao": desconto_centavos > 0,
                "loja_centavos": loja_centavos,
                "repasse_centavos": repasse_centavos,
                "status": peca.status.value,
                "data_cadastro": iso_utc(peca.created_at),
                "data_cadastro_formatada": (
                    local.strftime("%d/%m/%Y") if local else ""
                ),
            }

            grupos[chave]["itens"].append(item)
            grupos[chave]["total_pecas"] += 1
            grupos[chave]["valor_total_centavos"] += valor
            grupos[chave]["loja_total_centavos"] += loja_centavos
            grupos[chave]["repasse_total_centavos"] += repasse_centavos

            total_pecas += 1
            valor_total += valor
            loja_total += loja_centavos
            repasse_total += repasse_centavos

        if tipo_filtro != "todas":
            grupos_publicos = {tipo_filtro: grupos[tipo_filtro]}
        else:
            grupos_publicos = grupos

        return {
            "consignante": self._consignante_dict(consignante),
            "filtros": {
                "data_inicio": inicio_data.isoformat() if inicio_data else None,
                "data_fim": fim_data.isoformat() if fim_data else None,
                "status": (status or "todas").strip().casefold(),
                "tipo_comissao": tipo_filtro,
            },
            "resumo": {
                "total_pecas": total_pecas,
                "valor_total_centavos": valor_total,
                "loja_total_centavos": loja_total,
                "repasse_total_centavos": repasse_total,
            },
            "grupos": grupos_publicos,
        }

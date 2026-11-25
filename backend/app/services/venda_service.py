from datetime import date, datetime, time, timedelta, timezone

from flask import current_app
from sqlalchemy.exc import IntegrityError

from app.models.enums import FormaPagamento, StatusPeca, StatusVenda
from app.models.pagamento import Pagamento
from app.models.venda import Venda, VendaItem
from app.repositories.venda_repository import VendaRepository
from app.utils.errors import BusinessRuleError, NotFoundError, ValidationError
from app.utils.money import (
    calcular_desconto,
    desconto_basis_points,
    dividir_valor,
    format_centavos,
)
from app.utils.validation import extrair_inteiro


def _forma_pagamento(valor: object) -> FormaPagamento:
    if isinstance(valor, FormaPagamento):
        return valor
    if isinstance(valor, str):
        normalizado = valor.strip().casefold()
        for forma in FormaPagamento:
            if (
                forma.value.casefold() == normalizado
                or forma.name.casefold() == normalizado
            ):
                return forma

    opcoes = ", ".join(forma.value for forma in FormaPagamento)
    raise ValidationError(f"Forma de pagamento inválida. Use uma de: {opcoes}.")


class VendaService:
    """Regras de negócio da realização de vendas (PDV)."""

    def __init__(
        self,
        venda_repository: VendaRepository | None = None,
    ) -> None:
        self.venda_repository = venda_repository or VendaRepository()

    def listar(self) -> list[Venda]:
        return self.venda_repository.list_all()

    def excluir(self, venda_id: int) -> dict:
        """Exclui a venda e devolve as peças disponíveis novamente.

        Se a peça aparecer em outra venda, o status não é alterado.
        """
        venda = self.venda_repository.get_by_id(venda_id)
        if venda is None:
            raise NotFoundError("Venda não encontrada.")

        identificador = venda.identificador_grupo
        for item in venda.itens:
            if item.peca is None:
                continue
            if not self.venda_repository.peca_tem_outra_venda(
                item.peca_id, venda.id
            ):
                item.peca.status = StatusPeca.DISPONIVEL

        self.venda_repository.excluir(venda)
        return {"id": venda_id, "identificador_grupo": identificador}

    def realizar_venda(
        self,
        peca_ids: object = None,
        pagamentos: object = None,
        itens: object = None,
        data_venda: object = None,
    ) -> Venda:
        data_venda_normalizada = self._normalizar_data_venda(data_venda)
        itens_normalizados = self._normalizar_itens(itens, peca_ids)
        pagamentos_validos = self._normalizar_pagamentos(pagamentos)

        ids = [item["peca_id"] for item in itens_normalizados]
        pecas = self.venda_repository.get_pecas_por_ids(ids)
        por_id = {peca.id: peca for peca in pecas}

        ausentes = [str(peca_id) for peca_id in ids if peca_id not in por_id]
        if ausentes:
            raise NotFoundError(
                "Peça(s) não encontrada(s): " + ", ".join(ausentes) + "."
            )

        indisponiveis = [
            f"{peca.codigo} ({peca.status.value})"
            for peca in pecas
            if peca.status is not StatusPeca.DISPONIVEL
        ]
        if indisponiveis:
            raise BusinessRuleError(
                "Peça(s) indisponível(is) para venda (RN-06): "
                + ", ".join(indisponiveis)
                + "."
            )

        itens_venda: list[VendaItem] = []
        comissao_loja_total = 0
        valor_consignantes_total = 0
        desconto_total = 0

        for entrada in itens_normalizados:
            peca = por_id[entrada["peca_id"]]
            valor_original = peca.valor_venda

            if entrada["desconto_informado"]:
                tipo, percentual, desconto = calcular_desconto(
                    valor_original,
                    entrada["desconto_tipo"],
                    entrada["desconto_valor"],
                )
            elif (
                peca.desconto_tipo == "percentual"
                and peca.desconto_percentual
            ):
                tipo = "percentual"
                percentual = peca.desconto_percentual
                desconto = desconto_basis_points(
                    valor_original, peca.desconto_percentual
                )
            elif peca.desconto_tipo == "valor" and peca.desconto_centavos > 0:
                tipo = "valor"
                percentual = None
                desconto = min(peca.desconto_centavos, valor_original)
            else:
                tipo, percentual, desconto = None, None, 0

            valor_final = valor_original - desconto
            parte_loja, parte_consignante = dividir_valor(
                valor_final, peca.comissao_consignante
            )

            itens_venda.append(
                VendaItem(
                    peca=peca,
                    valor_vendido=valor_final,
                    valor_original_centavos=valor_original,
                    desconto_tipo=tipo,
                    desconto_percentual=percentual,
                    desconto_centavos=desconto,
                    comissao_loja=peca.comissao_loja,
                    comissao_consignante=peca.comissao_consignante,
                )
            )
            comissao_loja_total += parte_loja
            valor_consignantes_total += parte_consignante
            desconto_total += desconto

        valor_total = sum(item.valor_vendido for item in itens_venda)

        if valor_total <= 0:
            raise ValidationError("O valor total da venda deve ser maior que zero.")

        soma_pagamentos = sum(pagamento.valor for pagamento in pagamentos_validos)

        excedentes = [
            pagamento
            for pagamento in pagamentos_validos
            if pagamento.valor > valor_total
        ]
        if excedentes:
            raise BusinessRuleError(
                "Um pagamento individual não pode superar o total da venda (RN-08): "
                f"{format_centavos(max(p.valor for p in excedentes))} > "
                f"{format_centavos(valor_total)}."
            )

        if soma_pagamentos != valor_total:
            raise ValidationError(
                "A soma dos pagamentos "
                f"({format_centavos(soma_pagamentos)}) deve ser exatamente igual "
                f"ao total da venda ({format_centavos(valor_total)}) (RN-07)."
            )

        if comissao_loja_total + valor_consignantes_total != valor_total:
            raise BusinessRuleError(
                "Falha de consistência no cálculo financeiro da venda."
            )

        venda = Venda(
            valor_total=valor_total,
            comissao_loja_total=comissao_loja_total,
            valor_consignantes_total=valor_consignantes_total,
            desconto_total_centavos=desconto_total,
            status_venda=StatusVenda.CONCLUIDA,
            itens=itens_venda,
            pagamentos=pagamentos_validos,
        )
        if data_venda_normalizada is not None:
            venda.created_at = data_venda_normalizada

        for entrada in itens_normalizados:
            por_id[entrada["peca_id"]].status = StatusPeca.VENDIDA

        try:
            return self.venda_repository.registrar_venda(venda)
        except IntegrityError as exc:
            raise BusinessRuleError(
                "Não foi possível concluir a venda: conflito de dados."
            ) from exc

    @staticmethod
    def _normalizar_data_venda(data_venda: object) -> datetime | None:
        if data_venda is None:
            return None
        if not isinstance(data_venda, str):
            raise ValidationError(
                "Data da venda inválida. Use o formato AAAA-MM-DD."
            )

        texto = data_venda.strip()
        if not texto:
            return None

        offset = timedelta(
            minutes=current_app.config.get("TIMEZONE_OFFSET_MINUTES", -180)
        )

        try:
            if len(texto) == 10:
                data = date.fromisoformat(texto)
            else:
                momento = datetime.fromisoformat(texto.replace("Z", "+00:00"))
                if momento.tzinfo is None:
                    data = momento.date()
                else:
                    momento_utc = momento.astimezone(timezone.utc).replace(
                        tzinfo=None
                    )
                    data = (momento_utc + offset).date()
        except ValueError as exc:
            raise ValidationError(
                "Data da venda inválida. Use AAAA-MM-DD ou uma data/hora ISO."
            ) from exc

        hoje_local = (
            datetime.now(timezone.utc).replace(tzinfo=None) + offset
        ).date()
        if data > hoje_local:
            raise ValidationError("A data da venda não pode ser futura.")

        # Meio-dia local convertido para UTC evita deslocamento de dia.
        return datetime.combine(data, time(12, 0)) - offset

    @staticmethod
    def _normalizar_itens(itens: object, peca_ids: object) -> list[dict]:
        if itens is not None:
            if not isinstance(itens, list) or not itens:
                raise ValidationError("Informe ao menos uma peça para a venda.")

            normalizados: list[dict] = []
            for item in itens:
                if not isinstance(item, dict):
                    raise ValidationError(
                        "Cada item da venda deve ser um objeto com peca_id."
                    )

                peca_id = item.get("peca_id")
                if isinstance(peca_id, bool):
                    raise ValidationError(
                        "Os IDs de peça devem ser números inteiros positivos."
                    )
                if isinstance(peca_id, int):
                    valor_id = peca_id
                elif isinstance(peca_id, str) and peca_id.strip().isdigit():
                    valor_id = int(peca_id.strip())
                else:
                    raise ValidationError(
                        "Os IDs de peça devem ser números inteiros positivos."
                    )
                if valor_id <= 0:
                    raise ValidationError(
                        "Os IDs de peça devem ser números inteiros positivos."
                    )

                normalizados.append(
                    {
                        "peca_id": valor_id,
                        "desconto_tipo": item.get("desconto_tipo"),
                        "desconto_valor": item.get("desconto_valor"),
                        "desconto_informado": "desconto_tipo" in item,
                    }
                )

            ids = [item["peca_id"] for item in normalizados]
            if len(set(ids)) != len(ids):
                raise ValidationError("Há peças repetidas na mesma venda.")
            return normalizados

        ids = VendaService._normalizar_ids(peca_ids)
        return [
            {
                "peca_id": peca_id,
                "desconto_tipo": None,
                "desconto_valor": None,
                "desconto_informado": False,
            }
            for peca_id in ids
        ]

    @staticmethod
    def _normalizar_ids(peca_ids: object) -> list[int]:
        if not isinstance(peca_ids, list) or not peca_ids:
            raise ValidationError("Informe ao menos uma peça para a venda.")

        ids: list[int] = []
        for item in peca_ids:
            if isinstance(item, bool):
                raise ValidationError("Os IDs de peça devem ser números inteiros.")
            if isinstance(item, int):
                valor = item
            elif isinstance(item, str) and item.strip().isdigit():
                valor = int(item.strip())
            else:
                raise ValidationError(
                    "Os IDs de peça devem ser números inteiros positivos."
                )

            if valor <= 0:
                raise ValidationError(
                    "Os IDs de peça devem ser números inteiros positivos."
                )
            ids.append(valor)

        if len(set(ids)) != len(ids):
            raise ValidationError("Há peças repetidas na mesma venda.")

        return ids

    @staticmethod
    def _normalizar_pagamentos(pagamentos: object) -> list[Pagamento]:
        if not isinstance(pagamentos, list) or not pagamentos:
            raise ValidationError("Informe ao menos uma forma de pagamento.")

        normalizados: list[Pagamento] = []
        for item in pagamentos:
            if not isinstance(item, dict):
                raise ValidationError(
                    "Cada pagamento deve ser um objeto com forma e valor."
                )

            forma = _forma_pagamento(item.get("forma_pagamento"))
            if forma is FormaPagamento.NAO_INFORMADO:
                raise ValidationError(
                    "A forma 'Nao Informado' é exclusiva de registros históricos "
                    "e não pode ser usada em novas vendas."
                )
            if forma is FormaPagamento.CREDITO_CLUB:
                raise ValidationError(
                    "A forma de pagamento Crédito do Club está temporariamente "
                    "desativada e estará disponível em breve."
                )

            valor = extrair_inteiro(item, "valor", "valor do pagamento")

            if valor <= 0:
                raise ValidationError(
                    "O valor de cada pagamento deve ser maior que zero."
                )

            normalizados.append(Pagamento(forma_pagamento=forma, valor=valor))

        return normalizados

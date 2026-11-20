from sqlalchemy.exc import IntegrityError

from app.models.enums import FormaPagamento, StatusPeca, StatusVenda
from app.models.pagamento import Pagamento
from app.models.venda import Venda, VendaItem
from app.repositories.venda_repository import VendaRepository
from app.utils.errors import BusinessRuleError, NotFoundError, ValidationError
from app.utils.money import format_centavos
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


def dividir_valor(valor: int, percentual_consignante: int) -> tuple[int, int]:
    """Divide o valor entre loja e consignante sem perder centavos.

    A parte da consignante é arredondada para o centavo mais próximo (meio para
    cima) e a loja recebe o restante, garantindo `loja + consignante == valor`.
    """
    parte_consignante = (valor * percentual_consignante + 50) // 100
    return valor - parte_consignante, parte_consignante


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

    def realizar_venda(self, peca_ids: object, pagamentos: object) -> Venda:
        ids = self._normalizar_ids(peca_ids)
        pagamentos_validos = self._normalizar_pagamentos(pagamentos)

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

        pecas_ordenadas = [por_id[peca_id] for peca_id in ids]
        valor_total = sum(peca.valor_venda for peca in pecas_ordenadas)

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
            raise BusinessRuleError(
                "A soma dos pagamentos "
                f"({format_centavos(soma_pagamentos)}) deve ser exatamente igual "
                f"ao total da venda ({format_centavos(valor_total)}) (RN-07)."
            )

        itens: list[VendaItem] = []
        comissao_loja_total = 0
        valor_consignantes_total = 0

        for peca in pecas_ordenadas:
            parte_loja, parte_consignante = dividir_valor(
                peca.valor_venda, peca.comissao_consignante
            )
            itens.append(
                VendaItem(
                    peca=peca,
                    valor_vendido=peca.valor_venda,
                    comissao_loja=peca.comissao_loja,
                    comissao_consignante=peca.comissao_consignante,
                )
            )
            comissao_loja_total += parte_loja
            valor_consignantes_total += parte_consignante

        if comissao_loja_total + valor_consignantes_total != valor_total:
            raise BusinessRuleError(
                "Falha de consistência no cálculo financeiro da venda."
            )

        venda = Venda(
            valor_total=valor_total,
            comissao_loja_total=comissao_loja_total,
            valor_consignantes_total=valor_consignantes_total,
            status_venda=StatusVenda.CONCLUIDA,
            itens=itens,
            pagamentos=pagamentos_validos,
        )

        for peca in pecas_ordenadas:
            peca.status = StatusPeca.VENDIDA

        try:
            return self.venda_repository.registrar_venda(venda)
        except IntegrityError as exc:
            raise BusinessRuleError(
                "Não foi possível concluir a venda: conflito de dados."
            ) from exc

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

            valor = extrair_inteiro(item, "valor", "valor do pagamento")

            if valor <= 0:
                raise ValidationError(
                    "O valor de cada pagamento deve ser maior que zero."
                )

            normalizados.append(Pagamento(forma_pagamento=forma, valor=valor))

        return normalizados

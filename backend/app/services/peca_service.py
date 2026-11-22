import re
from pathlib import Path

from flask import current_app
from sqlalchemy.exc import IntegrityError
from werkzeug.datastructures import FileStorage

from app.models.enums import StatusPeca
from app.models.peca import Peca
from app.repositories.consignante_repository import ConsignanteRepository
from app.repositories.peca_repository import PecaRepository
from app.utils.errors import BusinessRuleError, NotFoundError, ValidationError
from app.utils.money import (
    calcular_desconto,
    desconto_basis_points,
    tipo_desconto,
    valor_vazio,
)
from app.utils.storage import delete_product_photo, save_product_photo
from app.utils.validation import extrair_inteiro, extrair_texto

CODIGO_PATTERN = re.compile(r"^CG-(\d{4})$")
CODIGO_LIMITE = 9999
TENTATIVAS_CODIGO = 3

CAMPOS_TEXTO = {
    "descricao": ("descrição", 2000, False),
    "categoria": ("categoria", 60, False),
    "marca": ("marca", 60, False),
    "tamanho": ("tamanho", 20, False),
    "cor": ("cor", 40, False),
}


def _status_por_valor(valor: object) -> StatusPeca:
    if isinstance(valor, StatusPeca):
        return valor
    if isinstance(valor, str):
        normalizado = valor.strip().casefold()
        for status in StatusPeca:
            if status.value.casefold() == normalizado or status.name.casefold() == normalizado:
                return status
    opcoes = ", ".join(status.value for status in StatusPeca)
    raise ValidationError(f"Status inválido. Use um de: {opcoes}.")


def _tipo_comissao_por_valor(valor: object) -> str:
    if valor is None:
        return "todas"
    if isinstance(valor, str):
        normalizado = valor.strip().casefold()
        if normalizado == "variável":
            normalizado = "variavel"
        if normalizado in {"todas", "fixa", "variavel"}:
            return normalizado
    raise ValidationError(
        "Tipo de comissão inválido. Use: todas, fixa ou variavel."
    )


def _validar_comissoes(
    comissao_loja: int | None, comissao_consignante: int | None
) -> tuple[int, int]:
    if comissao_loja is None and comissao_consignante is None:
        return 65, 35

    if comissao_loja is None or comissao_consignante is None:
        raise ValidationError(
            "Informe as duas comissões (loja e consignante) ou nenhuma delas."
        )

    for valor, rotulo in (
        (comissao_loja, "comissão da loja"),
        (comissao_consignante, "comissão da consignante"),
    ):
        if not 0 <= valor <= 100:
            raise ValidationError(f"A {rotulo} deve estar entre 0 e 100.")

    if comissao_loja + comissao_consignante != 100:
        raise ValidationError(
            "A soma das comissões deve ser exatamente 100 (RN-02)."
        )

    return comissao_loja, comissao_consignante


class PecaService:
    """Regras de negócio de peças."""

    def __init__(
        self,
        repository: PecaRepository | None = None,
        consignante_repository: ConsignanteRepository | None = None,
    ) -> None:
        self.repository = repository or PecaRepository()
        self.consignante_repository = (
            consignante_repository or ConsignanteRepository()
        )

    @property
    def storage_path(self) -> Path:
        return Path(current_app.config["STORAGE_PATH"])

    def listar(
        self,
        busca: str | None = None,
        status: str | None = None,
        consignante_id: int | None = None,
        tipo_comissao: str | None = None,
    ) -> list[Peca]:
        status_normalizado = _status_por_valor(status).value if status else None
        tipo_normalizado = _tipo_comissao_por_valor(tipo_comissao)
        termo = (busca or "").strip() or None
        return self.repository.list_all(
            termo, status_normalizado, consignante_id, tipo_normalizado
        )

    def obter(self, peca_id: int) -> Peca:
        peca = self.repository.get_by_id(peca_id)
        if peca is None:
            raise NotFoundError("Peça não encontrada.")
        return peca

    def aplicar_promocao(self, peca_id: int, payload: dict) -> Peca:
        peca = self.obter(peca_id)

        if peca.status is not StatusPeca.DISPONIVEL:
            raise ValidationError(
                "Somente peças disponíveis podem receber ou alterar promoção. "
                f"Status atual: {peca.status.value}."
            )

        tipo_normalizado = tipo_desconto(payload.get("desconto_tipo"))
        if tipo_normalizado is None or (
            tipo_normalizado == "valor"
            and valor_vazio(payload.get("desconto_valor"))
        ):
            peca.desconto_tipo = None
            peca.desconto_percentual = None
            peca.desconto_centavos = 0
            return self.repository.save(peca)

        tipo, percentual, desconto = calcular_desconto(
            peca.valor_venda,
            tipo_normalizado,
            payload.get("desconto_valor"),
        )

        peca.desconto_tipo = tipo
        peca.desconto_percentual = percentual
        peca.desconto_centavos = desconto
        return self.repository.save(peca)

    def criar(self, payload: dict, foto: FileStorage | None = None) -> Peca:
        consignante_id = extrair_inteiro(payload, "consignante_id", "consignante_id")
        consignante = self.consignante_repository.get_by_id(consignante_id)
        if consignante is None:
            raise NotFoundError("Consignante não encontrada.")

        valor_venda = extrair_inteiro(payload, "valor_venda", "valor de venda")
        if valor_venda < 0:
            raise ValidationError("O valor de venda não pode ser negativo.")

        comissao_loja, comissao_consignante = _validar_comissoes(
            extrair_inteiro(payload, "comissao_loja", "comissão da loja", False),
            extrair_inteiro(
                payload, "comissao_consignante", "comissão da consignante", False
            ),
        )

        dados_texto = {
            campo: extrair_texto(payload, campo, rotulo, limite)
            for campo, (rotulo, limite, _) in CAMPOS_TEXTO.items()
        }

        foto_path = (
            save_product_photo(foto, self.storage_path) if foto is not None else None
        )

        for _ in range(TENTATIVAS_CODIGO):
            peca = Peca(
                codigo=self._proximo_codigo(),
                consignante_id=consignante_id,
                valor_venda=valor_venda,
                comissao_loja=comissao_loja,
                comissao_consignante=comissao_consignante,
                status=StatusPeca.DISPONIVEL,
                foto_path=foto_path,
                **dados_texto,
            )
            try:
                return self.repository.create(peca)
            except IntegrityError:
                continue

        delete_product_photo(foto_path, self.storage_path)
        raise BusinessRuleError(
            "Não foi possível gerar um código único para a peça. Tente novamente."
        )

    def atualizar(
        self, peca_id: int, payload: dict, foto: FileStorage | None = None
    ) -> Peca:
        peca = self.obter(peca_id)

        campos_validos = set(CAMPOS_TEXTO) | {
            "consignante_id",
            "valor_venda",
            "comissao_loja",
            "comissao_consignante",
            "status",
        }
        if not any(campo in payload for campo in campos_validos) and foto is None:
            raise ValidationError("Nenhum campo válido foi informado para atualização.")

        dados_texto = {
            campo: extrair_texto(payload, campo, rotulo, limite)
            for campo, (rotulo, limite, _) in CAMPOS_TEXTO.items()
            if campo in payload
        }

        if "consignante_id" in payload:
            consignante_id = extrair_inteiro(
                payload, "consignante_id", "consignante_id"
            )
            if self.consignante_repository.get_by_id(consignante_id) is None:
                raise NotFoundError("Consignante não encontrada.")

        valor_venda = None
        if "valor_venda" in payload:
            valor_venda = extrair_inteiro(payload, "valor_venda", "valor de venda")
            if valor_venda < 0:
                raise ValidationError("O valor de venda não pode ser negativo.")
            if (
                peca.desconto_tipo == "valor"
                and peca.desconto_centavos > valor_venda
            ):
                raise ValidationError(
                    "O novo valor de venda é menor que o desconto fixo da "
                    "promoção. Ajuste ou remova a promoção antes de alterar "
                    "o preço."
                )

        comissoes = None
        if "comissao_loja" in payload or "comissao_consignante" in payload:
            comissoes = _validar_comissoes(
                extrair_inteiro(payload, "comissao_loja", "comissão da loja")
                if "comissao_loja" in payload
                else None,
                extrair_inteiro(
                    payload, "comissao_consignante", "comissão da consignante"
                )
                if "comissao_consignante" in payload
                else None,
            )

        status = _status_por_valor(payload["status"]) if "status" in payload else None

        for campo, valor in dados_texto.items():
            setattr(peca, campo, valor)
        if "consignante_id" in payload:
            peca.consignante_id = extrair_inteiro(
                payload, "consignante_id", "consignante_id"
            )
        if valor_venda is not None:
            peca.valor_venda = valor_venda
            if peca.desconto_tipo == "percentual" and peca.desconto_percentual:
                peca.desconto_centavos = desconto_basis_points(
                    valor_venda, peca.desconto_percentual
                )
        if comissoes is not None:
            peca.comissao_loja, peca.comissao_consignante = comissoes
        if status is not None:
            peca.status = status

        foto_anterior = peca.foto_path
        nova_foto = None
        if foto is not None:
            nova_foto = save_product_photo(foto, self.storage_path)
            peca.foto_path = nova_foto

        try:
            peca = self.repository.save(peca)
        except IntegrityError as exc:
            delete_product_photo(nova_foto, self.storage_path)
            raise BusinessRuleError(
                "Não foi possível atualizar a peça: dados em conflito."
            ) from exc

        if nova_foto is not None:
            delete_product_photo(foto_anterior, self.storage_path)

        return peca

    def excluir(self, peca_id: int) -> None:
        peca = self.obter(peca_id)

        if self.repository.count_venda_itens(peca_id) > 0:
            raise BusinessRuleError(
                "Não é possível excluir uma peça com vendas associadas (RN-04)."
            )

        foto_path = peca.foto_path
        try:
            self.repository.delete(peca)
        except IntegrityError as exc:
            raise BusinessRuleError(
                "Não é possível excluir a peça por vínculos existentes (RN-04)."
            ) from exc

        delete_product_photo(foto_path, self.storage_path)

    def _proximo_codigo(self) -> str:
        maior = 0
        for codigo in self.repository.list_codigos():
            encontrado = CODIGO_PATTERN.match(codigo or "")
            if encontrado:
                maior = max(maior, int(encontrado.group(1)))

        proximo = maior + 1
        if proximo > CODIGO_LIMITE:
            raise BusinessRuleError(
                "Limite de códigos no formato CG-#### atingido. "
                "Um novo formato precisa ser definido."
            )
        return f"CG-{proximo:04d}"

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from app.utils.errors import ValidationError


def tipo_desconto(valor: object) -> str | None:
    if valor is None:
        return None
    if not isinstance(valor, str):
        raise ValidationError(
            "Tipo de desconto inválido. Use 'valor' ou 'percentual'."
        )
    normalizado = valor.strip().casefold()
    if not normalizado:
        return None
    if normalizado not in {"valor", "percentual"}:
        raise ValidationError(
            "Tipo de desconto inválido. Use 'valor' ou 'percentual'."
        )
    return normalizado


def valor_vazio(valor: object) -> bool:
    if valor is None:
        return True
    if isinstance(valor, str):
        return not valor.strip()
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return valor == 0
    return False


def desconto_em_centavos(valor: object) -> int:
    if isinstance(valor, bool):
        raise ValidationError("O desconto deve ser informado em centavos inteiros.")
    if isinstance(valor, int):
        return valor
    if isinstance(valor, float) and valor.is_integer():
        return int(valor)
    if isinstance(valor, str) and valor.strip().isdigit():
        return int(valor.strip())
    raise ValidationError("O desconto deve ser informado em centavos inteiros.")


def desconto_percentual(valor: object) -> Decimal:
    if isinstance(valor, bool):
        raise ValidationError("O percentual de desconto deve ser um número.")
    if isinstance(valor, (int, float, str)):
        texto = str(valor).strip().replace(",", ".")
        try:
            percentual = Decimal(texto)
        except InvalidOperation as exc:
            raise ValidationError(
                "O percentual de desconto deve ser um número."
            ) from exc
        if percentual.is_finite():
            return percentual
    raise ValidationError("O percentual de desconto deve ser um número.")


def desconto_basis_points(valor_original: int, basis_points: int) -> int:
    """Calcula o desconto em centavos a partir de basis points (1500 = 15%)."""
    return min(
        valor_original,
        (valor_original * basis_points + 5000) // 10000,
    )


def calcular_desconto(
    valor_original: int, tipo: object, valor: object
) -> tuple[str | None, int | None, int]:
    """Retorna (tipo, basis points, centavos de desconto)."""
    tipo_normalizado = tipo_desconto(tipo)

    if tipo_normalizado is None:
        if not valor_vazio(valor):
            raise ValidationError(
                "Informe o tipo de desconto ('valor' ou 'percentual')."
            )
        return None, None, 0

    if valor is None:
        raise ValidationError("Informe o valor do desconto.")

    if tipo_normalizado == "valor":
        centavos = desconto_em_centavos(valor)
        if centavos < 0:
            raise ValidationError("O desconto não pode ser negativo.")
        if centavos == 0:
            return None, None, 0
        if centavos > valor_original:
            raise ValidationError(
                "O desconto não pode ser maior que o valor da peça."
            )
        return "valor", None, centavos

    percentual = desconto_percentual(valor)
    if percentual <= 0:
        raise ValidationError(
            "O percentual de desconto deve ser maior que zero."
        )
    if percentual > 100:
        raise ValidationError(
            "O percentual de desconto não pode ser maior que 100%."
        )

    basis_points = int(
        (percentual * 100).to_integral_value(rounding=ROUND_HALF_UP)
    )
    return (
        "percentual",
        basis_points,
        desconto_basis_points(valor_original, basis_points),
    )


def dividir_valor(valor: int, percentual_consignante: int) -> tuple[int, int]:
    """Divide o valor entre loja e consignante sem perder centavos.

    A parte da consignante é arredondada para o centavo mais próximo (meio para
    cima) e a loja recebe o restante, garantindo `loja + consignante == valor`.
    """
    parte_consignante = (valor * percentual_consignante + 50) // 100
    return valor - parte_consignante, parte_consignante


def format_centavos(centavos: int) -> str:
    """Formata centavos como moeda brasileira, sem depender de float."""
    sinal = "-" if centavos < 0 else ""
    inteiro, resto = divmod(abs(centavos), 100)
    milhares = f"{inteiro:,}".replace(",", ".")
    return f"{sinal}R$ {milhares},{resto:02d}"

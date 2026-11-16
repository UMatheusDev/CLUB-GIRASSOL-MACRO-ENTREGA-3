from app.utils.errors import ValidationError


def extrair_texto(
    payload: dict, campo: str, rotulo: str, limite: int, obrigatorio: bool = False
) -> str | None:
    valor = payload.get(campo)

    if valor is None:
        if obrigatorio:
            raise ValidationError(f"O campo '{rotulo}' é obrigatório.")
        return None

    if not isinstance(valor, str):
        raise ValidationError(f"O campo '{rotulo}' deve ser um texto.")

    valor = valor.strip()
    if obrigatorio and not valor:
        raise ValidationError(f"O campo '{rotulo}' é obrigatório.")
    if len(valor) > limite:
        raise ValidationError(
            f"O campo '{rotulo}' deve ter no máximo {limite} caracteres."
        )

    return valor or None


def extrair_inteiro(
    payload: dict, campo: str, rotulo: str, obrigatorio: bool = True
) -> int | None:
    valor = payload.get(campo)

    if valor is None or (isinstance(valor, str) and not valor.strip()):
        if obrigatorio:
            raise ValidationError(f"O campo '{rotulo}' é obrigatório.")
        return None

    if isinstance(valor, bool):
        raise ValidationError(f"O campo '{rotulo}' deve ser um número inteiro.")

    if isinstance(valor, int):
        return valor

    if isinstance(valor, str):
        try:
            return int(valor.strip())
        except ValueError as exc:
            raise ValidationError(
                f"O campo '{rotulo}' deve ser um número inteiro."
            ) from exc

    raise ValidationError(f"O campo '{rotulo}' deve ser um número inteiro.")


def extrair_lista(payload: dict, campo: str, rotulo: str) -> list:
    valor = payload.get(campo)
    if not isinstance(valor, list) or not valor:
        raise ValidationError(f"O campo '{rotulo}' deve ser uma lista não vazia.")
    return valor

from datetime import date, datetime, time, timedelta, timezone

from flask import current_app

from app.utils.errors import ValidationError


def offset_loja() -> timedelta:
    return timedelta(
        minutes=current_app.config.get("TIMEZONE_OFFSET_MINUTES", -180)
    )


def agora_local() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None) + offset_loja()


def parse_data(valor: str | None, campo: str) -> date | None:
    if not valor or not str(valor).strip():
        return None
    try:
        return datetime.strptime(str(valor).strip(), "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValidationError(
            f"{campo} inválida. Use o formato AAAA-MM-DD."
        ) from exc


def intervalo_utc(inicio: date | None, fim: date | None) -> tuple[datetime | None, datetime | None]:
    """Converte datas locais (UTC-3) em limites UTC [início, fim)."""
    offset = offset_loja()
    inicio_utc = (
        datetime.combine(inicio, time.min) - offset if inicio else None
    )
    fim_utc = (
        datetime.combine(fim + timedelta(days=1), time.min) - offset
        if fim
        else None
    )
    if inicio and fim and inicio > fim:
        raise ValidationError(
            "A data inicial não pode ser posterior à data final."
        )
    return inicio_utc, fim_utc


def datetime_local(valor: datetime | None) -> datetime | None:
    if valor is None:
        return None
    if valor.tzinfo is not None:
        valor = valor.astimezone(timezone.utc).replace(tzinfo=None)
    return valor + offset_loja()

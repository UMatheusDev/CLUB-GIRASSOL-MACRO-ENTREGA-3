from datetime import datetime, timezone


def iso_utc(valor: datetime | None) -> str | None:
    """Serializa timestamps como UTC explícito.

    O SQLite devolve datetimes sem timezone (CURRENT_TIMESTAMP é UTC), então
    marcamos como UTC para que o frontend converta para o horário local.
    """
    if valor is None:
        return None
    if valor.tzinfo is None:
        valor = valor.replace(tzinfo=timezone.utc)
    return valor.isoformat()

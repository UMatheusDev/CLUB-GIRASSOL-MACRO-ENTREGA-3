def format_centavos(centavos: int) -> str:
    """Formata centavos como moeda brasileira, sem depender de float."""
    sinal = "-" if centavos < 0 else ""
    inteiro, resto = divmod(abs(centavos), 100)
    milhares = f"{inteiro:,}".replace(",", ".")
    return f"{sinal}R$ {milhares},{resto:02d}"

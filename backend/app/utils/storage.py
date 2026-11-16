import uuid
from pathlib import Path

from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from app.utils.errors import ValidationError

EXTENSOES_PERMITIDAS = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}
MIMETYPES_PERMITIDOS = set(EXTENSOES_PERMITIDAS.values())


def save_product_photo(arquivo: FileStorage, storage_path: str | Path) -> str:
    """Grava a foto em storage/products e devolve o caminho relativo."""
    extensao = Path(secure_filename(arquivo.filename or "")).suffix.lower()

    if extensao not in EXTENSOES_PERMITIDAS:
        raise ValidationError("Formato de foto inválido. Use JPG, PNG ou WEBP.")
    if arquivo.mimetype not in MIMETYPES_PERMITIDOS:
        raise ValidationError("Tipo de arquivo de foto inválido. Use JPG, PNG ou WEBP.")

    destino = Path(storage_path) / "products"
    destino.mkdir(parents=True, exist_ok=True)

    nome_arquivo = f"{uuid.uuid4().hex}{extensao}"
    arquivo.save(destino / nome_arquivo)

    return f"products/{nome_arquivo}"


def delete_product_photo(foto_path: str | None, storage_path: str | Path) -> None:
    """Remove a foto do disco, ignorando caminhos inválidos ou ausentes."""
    if not foto_path:
        return

    base = Path(storage_path).resolve()
    caminho = (base / foto_path).resolve()

    if not caminho.is_relative_to(base):
        return

    caminho.unlink(missing_ok=True)

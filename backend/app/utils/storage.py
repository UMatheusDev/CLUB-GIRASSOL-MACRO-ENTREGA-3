import uuid
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError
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
FORMATOS_ACEITOS = {"JPEG", "PNG", "WEBP"}

LARGURA_MAXIMA = 1080
QUALIDADE_WEBP = 80

# Evita consumo de memoria com imagens maliciosamente grandes (decompression bomb).
Image.MAX_IMAGE_PIXELS = 40_000_000


def _abrir_imagem(arquivo: FileStorage) -> Image.Image:
    try:
        imagem = Image.open(arquivo.stream)
        imagem.load()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise ValidationError("Arquivo de imagem inválido ou corrompido.") from exc

    if imagem.format not in FORMATOS_ACEITOS:
        raise ValidationError("Formato de foto inválido. Use JPG, PNG ou WEBP.")

    return imagem


def _normalizar_para_rgb(imagem: Image.Image) -> Image.Image:
    if imagem.mode in ("RGBA", "LA") or (
        imagem.mode == "P" and "transparency" in imagem.info
    ):
        convertida = imagem.convert("RGBA")
        fundo = Image.new("RGB", convertida.size, (255, 255, 255))
        fundo.paste(convertida, mask=convertida.split()[-1])
        return fundo

    return imagem.convert("RGB")


def _redimensionar(imagem: Image.Image) -> Image.Image:
    if imagem.width <= LARGURA_MAXIMA:
        return imagem

    nova_altura = max(1, round(imagem.height * LARGURA_MAXIMA / imagem.width))
    return imagem.resize(
        (LARGURA_MAXIMA, nova_altura), Image.Resampling.LANCZOS
    )


def save_product_photo(arquivo: FileStorage, storage_path: str | Path) -> str:
    """Redimensiona (máx. 1080px) e grava a foto como WEBP em storage/products."""
    extensao = Path(secure_filename(arquivo.filename or "")).suffix.lower()

    if extensao not in EXTENSOES_PERMITIDAS:
        raise ValidationError("Formato de foto inválido. Use JPG, PNG ou WEBP.")
    if arquivo.mimetype not in MIMETYPES_PERMITIDOS:
        raise ValidationError("Tipo de arquivo de foto inválido. Use JPG, PNG ou WEBP.")

    imagem = _abrir_imagem(arquivo)

    with imagem:
        imagem = ImageOps.exif_transpose(imagem)
        imagem = _redimensionar(imagem)
        imagem = _normalizar_para_rgb(imagem)

        destino = Path(storage_path) / "products"
        destino.mkdir(parents=True, exist_ok=True)

        nome_arquivo = f"{uuid.uuid4().hex}.webp"
        imagem.save(
            destino / nome_arquivo,
            format="WEBP",
            quality=QUALIDADE_WEBP,
            method=6,
            optimize=True,
        )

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

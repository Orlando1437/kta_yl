"""Fotos de los trabajos. El archivo va al almacen (local o R2); en la base solo su URL."""

import io
import uuid

from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.almacenamiento import obtener_almacen
from app.core.config import FOTOS_MAX_MB
from app.exceptions.negocio import (
    FotoInvalidaException,
    FotoMuyGrandeException,
    FotoNotFoundException,
    TrabajoNotFoundException,
)
from app.models.trabajo import Trabajo
from app.models.trabajo_foto import TrabajoFoto
from app.schemas.foto import FotoOut

FORMATOS_PERMITIDOS = {"JPEG", "PNG", "WEBP", "MPO"}  # MPO = JPEG de algunas camaras
LADO_MAXIMO = 1600
CALIDAD_WEBP = 80
# Evita "bombas" de pixeles (imagenes enormes que llenan la memoria).
Image.MAX_IMAGE_PIXELS = 60_000_000


def procesar_imagen(contenido: bytes) -> bytes:
    """Valida que sea una foto y la deja como WEBP de hasta 1600 px, derecha y SIN metadatos.

    Quitar los metadatos (EXIF) es importante: las fotos del celular guardan la ubicacion GPS.
    """
    try:
        with Image.open(io.BytesIO(contenido)) as imagen:
            if imagen.format not in FORMATOS_PERMITIDOS:
                raise FotoInvalidaException()
            imagen = ImageOps.exif_transpose(imagen)  # aplica la rotacion antes de perder el EXIF
            imagen = imagen.convert("RGB")
            imagen.thumbnail((LADO_MAXIMO, LADO_MAXIMO))
            salida = io.BytesIO()
            # Una imagen nueva sin exif/info: no se copia ningun metadato.
            limpia = Image.new("RGB", imagen.size)
            limpia.paste(imagen)
            limpia.save(salida, "WEBP", quality=CALIDAD_WEBP, method=4)
            return salida.getvalue()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as e:
        raise FotoInvalidaException() from e


def listar(db: Session, id_trabajo: int) -> list[FotoOut]:
    if db.get(Trabajo, id_trabajo) is None:
        raise TrabajoNotFoundException()
    fotos = db.scalars(
        select(TrabajoFoto)
        .where(TrabajoFoto.id_trabajo == id_trabajo, TrabajoFoto.estado == "ACTIVO")
        .order_by(TrabajoFoto.fecha_registro.desc(), TrabajoFoto.id.desc())
    )
    return [FotoOut.model_validate(f) for f in fotos]


def subir(db: Session, id_trabajo: int, nombre_archivo: str | None, contenido: bytes) -> FotoOut:
    if db.get(Trabajo, id_trabajo) is None:
        raise TrabajoNotFoundException()
    if len(contenido) > FOTOS_MAX_MB * 1024 * 1024:
        raise FotoMuyGrandeException(FOTOS_MAX_MB)
    webp = procesar_imagen(contenido)

    # Nombre imposible de adivinar: la URL publica no deja ver otras fotos.
    clave = f"trabajos/{id_trabajo}/{uuid.uuid4().hex}.webp"
    url = obtener_almacen().guardar(clave, webp, "image/webp")

    foto = TrabajoFoto(
        id_trabajo=id_trabajo,
        url=url,
        nombre_archivo=(nombre_archivo or "foto")[:255],
    )
    db.add(foto)
    db.commit()
    db.refresh(foto)
    return FotoOut.model_validate(foto)


def quitar(db: Session, id_foto: int) -> FotoOut:
    """La foto deja de mostrarse (ANULADO). El archivo se conserva."""
    foto = db.get(TrabajoFoto, id_foto)
    if foto is None or foto.estado != "ACTIVO":
        raise FotoNotFoundException()
    foto.estado = "ANULADO"
    db.commit()
    db.refresh(foto)
    return FotoOut.model_validate(foto)

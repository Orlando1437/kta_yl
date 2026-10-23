"""Donde se guardan los archivos (fotos). Local en desarrollo, Cloudflare R2 en produccion.

Se elige con FOTOS_ALMACEN; el resto del codigo solo llama a obtener_almacen().guardar(...).
"""

from functools import lru_cache
from pathlib import Path
from typing import Protocol

from app.core import config


class Almacen(Protocol):
    def guardar(self, clave: str, contenido: bytes, tipo: str) -> str:
        """Guarda el archivo y devuelve la URL con la que se ve."""
        ...


class AlmacenLocal:
    """Carpeta del servidor; main.py la publica en /uploads. Solo para desarrollo."""

    PREFIJO_URL = "/uploads"

    def __init__(self, carpeta: str):
        self.carpeta = Path(carpeta)

    def guardar(self, clave: str, contenido: bytes, tipo: str) -> str:
        destino = self.carpeta / clave
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(contenido)
        return f"{self.PREFIJO_URL}/{clave}"


class AlmacenR2:
    """Cloudflare R2 (compatible con S3). El bucket se publica con R2_PUBLIC_URL."""

    def __init__(self):
        import boto3

        faltan = [
            nombre
            for nombre in ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET", "R2_PUBLIC_URL")
            if not getattr(config, nombre)
        ]
        if faltan:
            raise RuntimeError(f"Faltan variables para R2: {', '.join(faltan)}")
        self.bucket = config.R2_BUCKET
        self.cliente = boto3.client(
            "s3",
            endpoint_url=f"https://{config.R2_ACCOUNT_ID}.r2.cloudflarestorage.com",
            aws_access_key_id=config.R2_ACCESS_KEY_ID,
            aws_secret_access_key=config.R2_SECRET_ACCESS_KEY,
            region_name="auto",
        )

    def guardar(self, clave: str, contenido: bytes, tipo: str) -> str:
        self.cliente.put_object(
            Bucket=self.bucket,
            Key=clave,
            Body=contenido,
            ContentType=tipo,
            # El nombre es unico y el archivo no cambia nunca: se puede guardar en cache para siempre.
            CacheControl="public, max-age=31536000, immutable",
        )
        return f"{config.R2_PUBLIC_URL}/{clave}"


@lru_cache
def obtener_almacen() -> Almacen:
    if config.FOTOS_ALMACEN == "r2":
        return AlmacenR2()
    if config.FOTOS_ALMACEN == "local":
        return AlmacenLocal(config.FOTOS_DIR_LOCAL)
    raise RuntimeError(f"FOTOS_ALMACEN no valido: {config.FOTOS_ALMACEN} (usar local o r2)")

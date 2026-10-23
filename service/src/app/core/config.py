import os
from pathlib import Path

from dotenv import load_dotenv

# En local se lee src/.env; en produccion las variables vienen del panel de Render.
# No pisa variables que ya existan (asi las pruebas pueden usar otra base).
load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def _requerida(nombre: str) -> str:
    valor = os.getenv(nombre)
    if not valor:
        raise RuntimeError(f"Falta la variable de entorno {nombre} (ver src/.env.example)")
    return valor


def _con_driver(url: str) -> str:
    """Acepta el enlace tal como lo copia Supabase ("postgresql://...") y le pone el driver psycopg."""
    for prefijo in ("postgres://", "postgresql://"):
        if url.startswith(prefijo):
            return "postgresql+psycopg://" + url.removeprefix(prefijo)
    return url


DATABASE_URL: str = _con_driver(_requerida("DATABASE_URL"))

APP_NAME: str = os.getenv("APP_NAME", "kta_yl-service")
APP_TIMEZONE: str = os.getenv("APP_TIMEZONE", "America/Lima")
CORS_ORIGINS: list[str] = [
    o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()
]

TOKEN_VALIDITY_HOURS: int = int(os.getenv("TOKEN_VALIDITY_HOURS", "8"))
LOGIN_MAX_INTENTOS: int = int(os.getenv("LOGIN_MAX_INTENTOS", "5"))
LOGIN_BLOQUEO_MINUTOS: int = int(os.getenv("LOGIN_BLOQUEO_MINUTOS", "15"))

DEFAULT_PAGE_LIMIT: int = int(os.getenv("DEFAULT_PAGE_LIMIT", "50"))
MAX_PAGE_LIMIT: int = int(os.getenv("MAX_PAGE_LIMIT", "200"))

# Fotos de los trabajos: "local" (carpeta, servida en /uploads) o "r2" (Cloudflare R2)
FOTOS_ALMACEN: str = os.getenv("FOTOS_ALMACEN", "local")
FOTOS_DIR_LOCAL: str = os.getenv(
    "FOTOS_DIR_LOCAL", str(Path(__file__).resolve().parents[2] / "uploads")
)
FOTOS_MAX_MB: int = int(os.getenv("FOTOS_MAX_MB", "10"))
R2_ACCOUNT_ID: str = os.getenv("R2_ACCOUNT_ID", "")
R2_ACCESS_KEY_ID: str = os.getenv("R2_ACCESS_KEY_ID", "")
R2_SECRET_ACCESS_KEY: str = os.getenv("R2_SECRET_ACCESS_KEY", "")
R2_BUCKET: str = os.getenv("R2_BUCKET", "")
R2_PUBLIC_URL: str = os.getenv("R2_PUBLIC_URL", "").rstrip("/")

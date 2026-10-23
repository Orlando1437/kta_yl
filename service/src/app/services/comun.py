from datetime import date, datetime
from typing import Callable
from zoneinfo import ZoneInfo

from pydantic import BaseModel
from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.core.config import APP_TIMEZONE
from app.utils.pagination import PaginationParams, paginated_result


def hoy() -> date:
    """Fecha de hoy en la zona horaria del negocio (Lima)."""
    return datetime.now(ZoneInfo(APP_TIMEZONE)).date()


def filtro_texto(texto: str | None, *columnas):
    """Condicion "alguna columna contiene el texto" (sin distinguir mayúsculas), o None."""
    if not texto or not texto.strip():
        return None
    t = texto.strip().lower()
    return or_(*(func.lower(c).contains(t, autoescape=True) for c in columnas))


def paginar(
    db: Session,
    consulta: Select,
    pagination: PaginationParams,
    a_salida: Callable[[object], BaseModel | dict],
) -> dict:
    total = db.scalar(select(func.count()).select_from(consulta.order_by(None).subquery()))
    filas = db.execute(consulta.limit(pagination.limit).offset(pagination.offset)).all()
    items = [a_salida(f[0] if len(f) == 1 else f) for f in filas]
    return paginated_result(items, total, pagination.limit, pagination.offset)

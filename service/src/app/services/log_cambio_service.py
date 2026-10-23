from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import APP_TIMEZONE
from app.models.log_cambio import LogCambio
from app.models.usuario import Usuario
from app.schemas.log_cambio import LogCambioOut
from app.services.comun import paginar
from app.utils.pagination import PaginationParams


def _inicio_del_dia(dia: date) -> datetime:
    return datetime.combine(dia, time.min, tzinfo=ZoneInfo(APP_TIMEZONE))


def _a_salida(fila) -> LogCambioOut:
    log, nombre, apellido = fila
    return LogCambioOut(
        id=log.id, fecha=log.fecha, id_usuario=log.id_usuario, usuario=f"{nombre} {apellido}",
        tabla=log.tabla, id_registro=log.id_registro, accion=log.accion, cambios=log.cambios,
    )


def listar(
    db: Session,
    pagination: PaginationParams,
    tabla: str | None,
    id_registro: int | None,
    id_usuario: int | None,
    accion: str | None,
    fecha_desde: date | None,
    fecha_hasta: date | None,
) -> dict:
    q = (
        select(LogCambio, Usuario.nombre, Usuario.apellido)
        .join(Usuario, Usuario.id == LogCambio.id_usuario)
        .order_by(LogCambio.fecha.desc(), LogCambio.id.desc())
    )
    if tabla:
        q = q.where(LogCambio.tabla == tabla)
    if id_registro:
        q = q.where(LogCambio.id_registro == id_registro)
    if id_usuario:
        q = q.where(LogCambio.id_usuario == id_usuario)
    if accion:
        q = q.where(LogCambio.accion == accion)
    if fecha_desde:
        q = q.where(LogCambio.fecha >= _inicio_del_dia(fecha_desde))
    if fecha_hasta:
        q = q.where(LogCambio.fecha < _inicio_del_dia(fecha_hasta + timedelta(days=1)))
    return paginar(db, q, pagination, _a_salida)

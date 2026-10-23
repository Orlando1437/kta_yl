from sqlalchemy import case, exists, func, select
from sqlalchemy.orm import Session

from app.exceptions.negocio import (
    AsignacionConJornadasPendientesException,
    AsignacionDuplicadaException,
    AsignacionNoEditableException,
    AsignacionNotFoundException,
    RegistroInactivoException,
    TrabajadorNotFoundException,
    TrabajoInactivoException,
    TrabajoNotFoundException,
)
from app.models.jornada import Jornada
from app.models.trabajador import Trabajador
from app.models.trabajo import Trabajo
from app.models.trabajo_trabajador import TrabajoTrabajador
from app.models.unidad import Unidad
from app.schemas.asignacion import AsignacionCreate, AsignacionOut
from app.services.calculos import monto


def _get_asignacion_or_raise(db: Session, id_asignacion: int) -> TrabajoTrabajador:
    asignacion = db.get(TrabajoTrabajador, id_asignacion)
    if asignacion is None:
        raise AsignacionNotFoundException()
    return asignacion


def _tiene_jornadas_pendientes(id_asignacion_col):
    return exists().where(
        Jornada.id_trabajo_trabajador == id_asignacion_col, Jornada.estado == "PENDIENTE"
    )


def _consulta():
    no_anulada = Jornada.estado != "ANULADA"
    pendiente = Jornada.estado == "PENDIENTE"
    piezas = (
        select(
            Jornada.id_trabajo_trabajador.label("id_tt"),
            func.coalesce(func.sum(case((no_anulada, Jornada.piezas), else_=0)), 0).label("total"),
            func.coalesce(func.sum(case((pendiente, Jornada.piezas), else_=0)), 0).label("pendientes"),
        )
        .group_by(Jornada.id_trabajo_trabajador)
        .subquery()
    )
    return (
        select(
            TrabajoTrabajador,
            Trabajador,
            Unidad.equivalencia,
            func.coalesce(piezas.c.total, 0),
            func.coalesce(piezas.c.pendientes, 0),
        )
        .join(Trabajador, Trabajador.id == TrabajoTrabajador.id_trabajador)
        .join(Trabajo, Trabajo.id == TrabajoTrabajador.id_trabajo)
        .join(Unidad, Unidad.id == Trabajo.id_unidad)
        .outerjoin(piezas, piezas.c.id_tt == TrabajoTrabajador.id)
    )


def _a_salida(fila) -> AsignacionOut:
    tt, trabajador, equivalencia, piezas_total, piezas_pendientes = fila
    return AsignacionOut(
        id=tt.id,
        id_trabajo=tt.id_trabajo,
        id_trabajador=tt.id_trabajador,
        trabajador=f"{trabajador.nombre} {trabajador.apellido}",
        dni=trabajador.dni,
        precio_trabajador=tt.precio_trabajador,
        estado=tt.estado,
        piezas_total=piezas_total,
        piezas_pendientes=piezas_pendientes,
        monto_pendiente=monto(piezas_pendientes, tt.precio_trabajador, equivalencia),
    )


def _salida(db: Session, id_asignacion: int) -> AsignacionOut:
    return _a_salida(db.execute(_consulta().where(TrabajoTrabajador.id == id_asignacion)).one())


def listar_por_trabajo(db: Session, id_trabajo: int) -> list[AsignacionOut]:
    if db.get(Trabajo, id_trabajo) is None:
        raise TrabajoNotFoundException()
    q = _consulta().where(TrabajoTrabajador.id_trabajo == id_trabajo).order_by(
        Trabajador.nombre, Trabajador.apellido
    )
    return [_a_salida(f) for f in db.execute(q).all()]


def asignar(db: Session, id_trabajo: int, body: AsignacionCreate) -> AsignacionOut:
    trabajo = db.get(Trabajo, id_trabajo)
    if trabajo is None:
        raise TrabajoNotFoundException()
    if trabajo.estado != "ACTIVO":
        raise TrabajoInactivoException()
    trabajador = db.get(Trabajador, body.id_trabajador)
    if trabajador is None:
        raise TrabajadorNotFoundException()
    if trabajador.estado != "ACTIVO":
        raise RegistroInactivoException("El trabajador")

    existente = db.scalar(
        select(TrabajoTrabajador).where(
            TrabajoTrabajador.id_trabajo == id_trabajo,
            TrabajoTrabajador.id_trabajador == body.id_trabajador,
        )
    )
    if existente is not None:
        if existente.estado != "ANULADO":
            raise AsignacionDuplicadaException()
        # Se habia anulado: se reactiva con el precio nuevo.
        existente.estado = "PENDIENTE"
        existente.precio_trabajador = body.precio_trabajador
        asignacion = existente
    else:
        asignacion = TrabajoTrabajador(id_trabajo=id_trabajo, **body.model_dump())
        db.add(asignacion)
    db.commit()
    return _salida(db, asignacion.id)


def actualizar_precio(db: Session, id_asignacion: int, precio) -> AsignacionOut:
    """El precio nuevo vale para lo que falta pagar; los pagos hechos guardan el precio de ese momento."""
    asignacion = _get_asignacion_or_raise(db, id_asignacion)
    if asignacion.estado != "PENDIENTE":
        raise AsignacionNoEditableException(asignacion.estado)
    asignacion.precio_trabajador = precio
    db.commit()
    return _salida(db, asignacion.id)


def cambiar_estado(db: Session, id_asignacion: int, estado: str) -> AsignacionOut:
    asignacion = _get_asignacion_or_raise(db, id_asignacion)
    if asignacion.estado == "PAGADO":
        raise AsignacionNoEditableException(asignacion.estado)
    if estado == "ANULADO" and db.scalar(select(_tiene_jornadas_pendientes(asignacion.id))):
        raise AsignacionConJornadasPendientesException()
    if estado == "PENDIENTE":
        trabajo = db.get(Trabajo, asignacion.id_trabajo)
        if trabajo.estado != "ACTIVO":
            raise TrabajoInactivoException()
        if db.get(Trabajador, asignacion.id_trabajador).estado != "ACTIVO":
            raise RegistroInactivoException("El trabajador")
    asignacion.estado = estado
    db.commit()
    return _salida(db, asignacion.id)


# --- Estado PAGADO automatico ---------------------------------------------------------------


def marcar_pagadas(db: Session, ids_trabajo: set[int]) -> None:
    """PENDIENTE -> PAGADO en trabajos INACTIVO sin jornadas por pagar. No hace commit."""
    if not ids_trabajo:
        return
    q = (
        select(TrabajoTrabajador)
        .join(Trabajo, Trabajo.id == TrabajoTrabajador.id_trabajo)
        .where(
            TrabajoTrabajador.id_trabajo.in_(ids_trabajo),
            Trabajo.estado == "INACTIVO",
            TrabajoTrabajador.estado == "PENDIENTE",
            ~_tiene_jornadas_pendientes(TrabajoTrabajador.id),
        )
    )
    for asignacion in db.scalars(q):
        asignacion.estado = "PAGADO"


def reabrir_pagadas(db: Session, ids_asignacion: set[int]) -> None:
    """PAGADO -> PENDIENTE (al reactivar un trabajo o anular un pago). No hace commit."""
    if not ids_asignacion:
        return
    q = select(TrabajoTrabajador).where(
        TrabajoTrabajador.id.in_(ids_asignacion), TrabajoTrabajador.estado == "PAGADO"
    )
    for asignacion in db.scalars(q):
        asignacion.estado = "PENDIENTE"

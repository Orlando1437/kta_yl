from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.exceptions.negocio import (
    CambioUnidadConJornadasException,
    ClienteNotFoundException,
    RegistroInactivoException,
    TrabajoNotFoundException,
    UnidadNotFoundException,
)
from app.models.cliente import Cliente
from app.models.jornada import Jornada
from app.models.trabajo import Trabajo
from app.models.trabajo_trabajador import TrabajoTrabajador
from app.models.unidad import Unidad
from app.schemas.trabajo import TrabajoCreate, TrabajoOut, TrabajoUpdate
from app.services import asignacion_service
from app.services.calculos import en_unidad, redondear
from app.services.comun import filtro_texto, paginar
from app.utils.pagination import PaginationParams


def _get_trabajo_or_raise(db: Session, id_trabajo: int) -> Trabajo:
    trabajo = db.get(Trabajo, id_trabajo)
    if trabajo is None:
        raise TrabajoNotFoundException()
    return trabajo


def _consulta():
    piezas = (
        select(
            TrabajoTrabajador.id_trabajo.label("id_trabajo"),
            func.sum(Jornada.piezas).label("piezas"),
        )
        .join(Jornada, Jornada.id_trabajo_trabajador == TrabajoTrabajador.id)
        .where(Jornada.estado != "ANULADA")
        .group_by(TrabajoTrabajador.id_trabajo)
        .subquery()
    )
    return (
        select(
            Trabajo,
            Cliente.razon_social,
            Unidad.nombre,
            Unidad.equivalencia,
            func.coalesce(piezas.c.piezas, 0),
        )
        .join(Cliente, Cliente.id == Trabajo.id_cliente)
        .join(Unidad, Unidad.id == Trabajo.id_unidad)
        .outerjoin(piezas, piezas.c.id_trabajo == Trabajo.id)
    )


def a_salida(fila) -> TrabajoOut:
    trabajo, cliente, unidad, equivalencia, piezas = fila
    avance = en_unidad(piezas, equivalencia)
    return TrabajoOut(
        id=trabajo.id,
        id_cliente=trabajo.id_cliente,
        cliente=cliente,
        nombre=trabajo.nombre,
        id_unidad=trabajo.id_unidad,
        unidad=unidad,
        equivalencia=equivalencia,
        cantidad=trabajo.cantidad,
        precio=trabajo.precio,
        total=redondear(trabajo.cantidad * trabajo.precio),
        piezas_registradas=piezas,
        avance=avance,
        porcentaje_avance=redondear(avance * Decimal(100) / trabajo.cantidad),
        descripcion=trabajo.descripcion,
        estado=trabajo.estado,
        fecha_registro=trabajo.fecha_registro,
    )


def _salida(db: Session, id_trabajo: int) -> TrabajoOut:
    return a_salida(db.execute(_consulta().where(Trabajo.id == id_trabajo)).one())


def _validar_cliente(db: Session, id_cliente: int) -> None:
    cliente = db.get(Cliente, id_cliente)
    if cliente is None:
        raise ClienteNotFoundException()
    if cliente.estado != "ACTIVO":
        raise RegistroInactivoException("El cliente")


def _validar_unidad(db: Session, id_unidad: int) -> None:
    unidad = db.get(Unidad, id_unidad)
    if unidad is None:
        raise UnidadNotFoundException()
    if unidad.estado != "ACTIVO":
        raise RegistroInactivoException("La unidad")


def consulta_activos():
    """Trabajos activos con su avance (lo usa también el resumen de inicio)."""
    return _consulta().where(Trabajo.estado == "ACTIVO")


def listar(
    db: Session,
    pagination: PaginationParams,
    search: str | None,
    estado: str | None,
    id_cliente: int | None,
) -> dict:
    q = _consulta().order_by(Trabajo.fecha_registro.desc(), Trabajo.id.desc())
    condicion = filtro_texto(search, Trabajo.nombre, Cliente.razon_social)
    if condicion is not None:
        q = q.where(condicion)
    if estado:
        q = q.where(Trabajo.estado == estado)
    if id_cliente:
        q = q.where(Trabajo.id_cliente == id_cliente)
    return paginar(db, q, pagination, a_salida)


def obtener(db: Session, id_trabajo: int) -> TrabajoOut:
    _get_trabajo_or_raise(db, id_trabajo)
    return _salida(db, id_trabajo)


def crear(db: Session, body: TrabajoCreate) -> TrabajoOut:
    _validar_cliente(db, body.id_cliente)
    _validar_unidad(db, body.id_unidad)
    trabajo = Trabajo(**body.model_dump())
    db.add(trabajo)
    db.commit()
    return _salida(db, trabajo.id)


def actualizar(db: Session, id_trabajo: int, body: TrabajoUpdate) -> TrabajoOut:
    trabajo = _get_trabajo_or_raise(db, id_trabajo)
    if body.id_cliente != trabajo.id_cliente:
        _validar_cliente(db, body.id_cliente)
    if body.id_unidad != trabajo.id_unidad:
        # Las jornadas estan en piezas: con otra unidad cambiaria lo que se debe.
        tiene_jornadas = db.scalar(
            select(Jornada.id)
            .join(TrabajoTrabajador, TrabajoTrabajador.id == Jornada.id_trabajo_trabajador)
            .where(TrabajoTrabajador.id_trabajo == id_trabajo, Jornada.estado != "ANULADA")
            .limit(1)
        )
        if tiene_jornadas:
            raise CambioUnidadConJornadasException()
        _validar_unidad(db, body.id_unidad)
    for campo, valor in body.model_dump().items():
        setattr(trabajo, campo, valor)
    db.commit()
    return _salida(db, id_trabajo)


def cambiar_estado(db: Session, id_trabajo: int, estado: str) -> TrabajoOut:
    """INACTIVO: las asignaciones sin nada por pagar pasan a PAGADO. ACTIVO: vuelven a PENDIENTE."""
    trabajo = _get_trabajo_or_raise(db, id_trabajo)
    if estado == "ACTIVO" and trabajo.estado != "ACTIVO":
        _validar_cliente(db, trabajo.id_cliente)
    trabajo.estado = estado
    db.flush()
    if estado == "INACTIVO":
        asignacion_service.marcar_pagadas(db, {id_trabajo})
    else:
        ids = set(
            db.scalars(
                select(TrabajoTrabajador.id).where(TrabajoTrabajador.id_trabajo == id_trabajo)
            )
        )
        asignacion_service.reabrir_pagadas(db, ids)
    db.commit()
    return _salida(db, id_trabajo)

"""Pago chapo por rango de fechas. Ver "Flujo del pago" en docs/modelo-datos.md."""

from collections import defaultdict
from datetime import date
from decimal import Decimal

from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from app.exceptions.negocio import (
    PagoAnuladoException,
    PagoNotFoundException,
    PagoSinJornadasException,
)
from app.models.cliente import Cliente
from app.models.jornada import Jornada
from app.models.pago import Pago
from app.models.pago_detalle import PagoDetalle
from app.models.trabajador import Trabajador
from app.models.trabajo import Trabajo
from app.models.trabajo_trabajador import TrabajoTrabajador
from app.models.unidad import Unidad
from app.models.usuario import Usuario
from app.schemas.pago import (
    LineaTrabajador,
    LineaTrabajo,
    PagoCalculoOut,
    PagoDetalleOut,
    PagoOut,
    TrabajadorPago,
    TrabajoPago,
)
from app.services import asignacion_service
from app.services.calculos import en_unidad, monto
from app.services.comun import paginar
from app.utils.pagination import PaginationParams


def _nombre(t: Trabajador) -> str:
    return f"{t.nombre} {t.apellido}"


def _por_trabajador(lineas: list[tuple[int, str, LineaTrabajador]]) -> list[TrabajadorPago]:
    """Agrupa (id_trabajador, nombre, linea) en el total de cada trabajador."""
    grupos: dict[int, TrabajadorPago] = {}
    for id_trabajador, nombre, linea in lineas:
        g = grupos.setdefault(
            id_trabajador,
            TrabajadorPago(id_trabajador=id_trabajador, trabajador=nombre, monto=Decimal("0"), trabajos=[]),
        )
        g.trabajos.append(linea)
        g.monto += linea.monto
    return sorted(grupos.values(), key=lambda g: g.trabajador)


# --- Calculo (vista previa y confirmacion usan el mismo) -----------------------------------


def _calcular(
    db: Session, fecha_inicio: date, fecha_fin: date, excluir: set[int], bloquear: bool
) -> tuple[PagoCalculoOut, list[Jornada], dict[int, LineaTrabajo], dict[int, int]]:
    q = (
        select(Jornada, TrabajoTrabajador, Trabajo, Trabajador, Unidad, Cliente.razon_social)
        .join(TrabajoTrabajador, TrabajoTrabajador.id == Jornada.id_trabajo_trabajador)
        .join(Trabajo, Trabajo.id == TrabajoTrabajador.id_trabajo)
        .join(Trabajador, Trabajador.id == TrabajoTrabajador.id_trabajador)
        .join(Unidad, Unidad.id == Trabajo.id_unidad)
        .join(Cliente, Cliente.id == Trabajo.id_cliente)
        .where(
            Jornada.estado == "PENDIENTE",
            Jornada.fecha.between(fecha_inicio, fecha_fin),
            TrabajoTrabajador.estado != "ANULADO",
        )
        .order_by(Trabajo.nombre, Trabajo.id, Trabajador.nombre, Trabajador.apellido)
    )
    if bloquear:
        # Nadie mas puede pagar o editar estas jornadas mientras se confirma.
        q = q.with_for_update(of=Jornada)

    # Suma de piezas por asignacion
    piezas: dict[int, int] = defaultdict(int)
    conteo: dict[int, int] = defaultdict(int)
    datos: dict[int, tuple] = {}
    jornadas_incluidas: list[Jornada] = []
    for j, tt, trabajo, trabajador, unidad, cliente in db.execute(q).all():
        piezas[tt.id] += j.piezas
        conteo[tt.id] += 1
        datos[tt.id] = (tt, trabajo, trabajador, unidad, cliente)
        if trabajo.id not in excluir:
            jornadas_incluidas.append(j)

    trabajos: dict[int, TrabajoPago] = {}
    lineas_incluidas: dict[int, LineaTrabajo] = {}
    por_trabajador: list[tuple[int, str, LineaTrabajador]] = []
    equivalencias: dict[int, int] = {}
    for id_tt, (tt, trabajo, trabajador, unidad, cliente) in datos.items():
        incluido = trabajo.id not in excluir
        linea = LineaTrabajo(
            id_trabajo_trabajador=id_tt,
            id_trabajador=trabajador.id,
            trabajador=_nombre(trabajador),
            piezas=piezas[id_tt],
            cantidad_en_unidad=en_unidad(piezas[id_tt], unidad.equivalencia),
            precio=tt.precio_trabajador,
            monto=monto(piezas[id_tt], tt.precio_trabajador, unidad.equivalencia),
            jornadas=conteo[id_tt],
        )
        g = trabajos.setdefault(
            trabajo.id,
            TrabajoPago(
                id_trabajo=trabajo.id, trabajo=trabajo.nombre, cliente=cliente, unidad=unidad.nombre,
                equivalencia=unidad.equivalencia, incluido=incluido, piezas=0,
                monto=Decimal("0"), trabajadores=[],
            ),
        )
        g.trabajadores.append(linea)
        g.piezas += linea.piezas
        g.monto += linea.monto
        if incluido:
            lineas_incluidas[id_tt] = linea
            equivalencias[id_tt] = unidad.equivalencia
            por_trabajador.append((
                trabajador.id,
                linea.trabajador,
                LineaTrabajador(
                    id_trabajo_trabajador=id_tt, id_trabajo=trabajo.id, trabajo=trabajo.nombre,
                    unidad=unidad.nombre, piezas=linea.piezas,
                    cantidad_en_unidad=linea.cantidad_en_unidad, precio=linea.precio,
                    monto=linea.monto,
                ),
            ))

    calculo = PagoCalculoOut(
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        trabajos=list(trabajos.values()),
        trabajadores=_por_trabajador(por_trabajador),
        jornadas=len(jornadas_incluidas),
        monto_total=sum((l.monto for l in lineas_incluidas.values()), Decimal("0")),
    )
    return calculo, jornadas_incluidas, lineas_incluidas, equivalencias


def vista_previa(db: Session, fecha_inicio: date, fecha_fin: date, excluir: set[int]) -> PagoCalculoOut:
    return _calcular(db, fecha_inicio, fecha_fin, excluir, bloquear=False)[0]


def confirmar(db: Session, fecha_inicio: date, fecha_fin: date, excluir: set[int]) -> PagoDetalleOut:
    calculo, jornadas, lineas, equivalencias = _calcular(
        db, fecha_inicio, fecha_fin, excluir, bloquear=True
    )
    if not jornadas:
        raise PagoSinJornadasException()

    pago = Pago(fecha_inicio=fecha_inicio, fecha_fin=fecha_fin, monto_total=calculo.monto_total)
    db.add(pago)
    db.flush()
    for id_tt, linea in lineas.items():
        db.add(
            PagoDetalle(
                id_pago=pago.id, id_trabajo_trabajador=id_tt, piezas_total=linea.piezas,
                equivalencia=equivalencias[id_tt], precio=linea.precio, monto=linea.monto,
            )
        )
    for j in jornadas:
        j.estado = "PAGADA"
        j.id_pago = pago.id
    db.flush()
    asignacion_service.marcar_pagadas(db, {t.id_trabajo for t in calculo.trabajos if t.incluido})
    db.commit()
    return obtener(db, pago.id)


def anular(db: Session, id_pago: int) -> PagoDetalleOut:
    """Las jornadas vuelven a PENDIENTE para pagarlas de nuevo. El detalle queda como historial."""
    pago = db.get(Pago, id_pago, with_for_update=True)
    if pago is None:
        raise PagoNotFoundException()
    if pago.estado == "ANULADO":
        raise PagoAnuladoException()

    ids_tt = set(
        db.scalars(select(PagoDetalle.id_trabajo_trabajador).where(PagoDetalle.id_pago == id_pago))
    )
    for j in db.scalars(select(Jornada).where(Jornada.id_pago == id_pago)):
        j.estado = "PENDIENTE"
        j.id_pago = None
    pago.estado = "ANULADO"
    db.flush()
    asignacion_service.reabrir_pagadas(db, ids_tt)
    db.commit()
    return obtener(db, id_pago)


# --- Consulta ------------------------------------------------------------------------------


def _consulta():
    trabajadores = (
        select(PagoDetalle.id_pago, func.count(distinct(TrabajoTrabajador.id_trabajador)).label("n"))
        .join(TrabajoTrabajador, TrabajoTrabajador.id == PagoDetalle.id_trabajo_trabajador)
        .group_by(PagoDetalle.id_pago)
        .subquery()
    )
    return (
        select(Pago, func.coalesce(trabajadores.c.n, 0), Usuario.nombre, Usuario.apellido)
        .outerjoin(trabajadores, trabajadores.c.id_pago == Pago.id)
        .outerjoin(Usuario, Usuario.id == Pago.usuario_registro)
    )


def _a_salida(fila) -> PagoOut:
    pago, n, nombre, apellido = fila
    return PagoOut(
        id=pago.id, fecha_inicio=pago.fecha_inicio, fecha_fin=pago.fecha_fin,
        monto_total=pago.monto_total, estado=pago.estado, trabajadores=n,
        registrado_por=f"{nombre} {apellido}" if nombre else None,
        fecha_registro=pago.fecha_registro,
    )


def listar(
    db: Session,
    pagination: PaginationParams,
    fecha_desde: date | None,
    fecha_hasta: date | None,
    estado: str | None,
) -> dict:
    q = _consulta().order_by(Pago.fecha_registro.desc(), Pago.id.desc())
    if fecha_desde:
        q = q.where(Pago.fecha_fin >= fecha_desde)
    if fecha_hasta:
        q = q.where(Pago.fecha_inicio <= fecha_hasta)
    if estado:
        q = q.where(Pago.estado == estado)
    return paginar(db, q, pagination, _a_salida)


def obtener(db: Session, id_pago: int) -> PagoDetalleOut:
    fila = db.execute(_consulta().where(Pago.id == id_pago)).one_or_none()
    if fila is None:
        raise PagoNotFoundException()
    detalle = db.execute(
        select(PagoDetalle, TrabajoTrabajador, Trabajo, Trabajador, Unidad.nombre)
        .join(TrabajoTrabajador, TrabajoTrabajador.id == PagoDetalle.id_trabajo_trabajador)
        .join(Trabajo, Trabajo.id == TrabajoTrabajador.id_trabajo)
        .join(Trabajador, Trabajador.id == TrabajoTrabajador.id_trabajador)
        .join(Unidad, Unidad.id == Trabajo.id_unidad)
        .where(PagoDetalle.id_pago == id_pago)
        .order_by(Trabajo.nombre)
    ).all()
    lineas = [
        (
            trabajador.id,
            _nombre(trabajador),
            LineaTrabajador(
                id_trabajo_trabajador=tt.id, id_trabajo=trabajo.id, trabajo=trabajo.nombre,
                unidad=unidad, piezas=d.piezas_total,
                cantidad_en_unidad=en_unidad(d.piezas_total, d.equivalencia), precio=d.precio,
                monto=d.monto,
            ),
        )
        for d, tt, trabajo, trabajador, unidad in detalle
    ]
    return PagoDetalleOut(**_a_salida(fila).model_dump(), detalle=_por_trabajador(lineas))

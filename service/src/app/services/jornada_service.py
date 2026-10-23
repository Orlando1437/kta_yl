from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.exceptions.negocio import (
    AsignacionNoDisponibleException,
    FechaFuturaException,
    JornadaNotFoundException,
    JornadaPagadaException,
)
from app.models.cliente import Cliente
from app.models.jornada import Jornada
from app.models.trabajador import Trabajador
from app.models.trabajo import Trabajo
from app.models.trabajo_trabajador import TrabajoTrabajador
from app.models.unidad import Unidad
from app.schemas.jornada import (
    GuardadoDiaOut,
    JornadaDelDia,
    JornadaDiaUpdate,
    JornadaOut,
    PlanillaOut,
    PlanillaTrabajador,
    PlanillaTrabajo,
)
from app.services.calculos import en_unidad, monto
from app.services.comun import hoy, paginar
from app.utils.pagination import PaginationParams


def _nombre(t: Trabajador) -> str:
    return f"{t.nombre} {t.apellido}"


# --- Planilla del dia ----------------------------------------------------------------------


def planilla(db: Session, fecha: date, id_trabajo: int | None) -> PlanillaOut:
    """Trabajos activos con sus trabajadores asignados y lo que ya se anotó ese día."""
    q = (
        select(TrabajoTrabajador, Trabajo, Trabajador, Cliente.razon_social, Unidad)
        .join(Trabajo, Trabajo.id == TrabajoTrabajador.id_trabajo)
        .join(Trabajador, Trabajador.id == TrabajoTrabajador.id_trabajador)
        .join(Cliente, Cliente.id == Trabajo.id_cliente)
        .join(Unidad, Unidad.id == Trabajo.id_unidad)
        .where(
            Trabajo.estado == "ACTIVO",
            TrabajoTrabajador.estado == "PENDIENTE",
            Trabajador.estado == "ACTIVO",
        )
        .order_by(Trabajo.nombre, Trabajo.id, Trabajador.nombre, Trabajador.apellido)
    )
    if id_trabajo:
        q = q.where(Trabajo.id == id_trabajo)
    filas = db.execute(q).all()

    ids_tt = [f[0].id for f in filas]
    jornadas = {
        j.id_trabajo_trabajador: j
        for j in db.scalars(
            select(Jornada).where(
                Jornada.id_trabajo_trabajador.in_(ids_tt),
                Jornada.fecha == fecha,
                Jornada.estado != "ANULADA",
            )
        )
    }

    trabajos: dict[int, PlanillaTrabajo] = {}
    for tt, trabajo, trabajador, cliente, unidad in filas:
        grupo = trabajos.setdefault(
            trabajo.id,
            PlanillaTrabajo(
                id_trabajo=trabajo.id,
                trabajo=trabajo.nombre,
                cliente=cliente,
                unidad=unidad.nombre,
                equivalencia=unidad.equivalencia,
                trabajadores=[],
            ),
        )
        j = jornadas.get(tt.id)
        grupo.trabajadores.append(
            PlanillaTrabajador(
                id_trabajo_trabajador=tt.id,
                id_trabajador=trabajador.id,
                trabajador=_nombre(trabajador),
                precio_trabajador=tt.precio_trabajador,
                jornada=JornadaDelDia(id=j.id, piezas=j.piezas, estado=j.estado) if j else None,
            )
        )
    return PlanillaOut(fecha=fecha, trabajos=list(trabajos.values()))


def guardar_dia(db: Session, body: JornadaDiaUpdate) -> GuardadoDiaOut:
    """Guarda la planilla completa en una sola operación: crea, corrige o anula cada jornada."""
    if body.fecha > hoy():
        raise FechaFuturaException()

    ids_tt = [r.id_trabajo_trabajador for r in body.registros]
    asignaciones = {
        tt.id: (tt, trabajo, trabajador)
        for tt, trabajo, trabajador in db.execute(
            select(TrabajoTrabajador, Trabajo, Trabajador)
            .join(Trabajo, Trabajo.id == TrabajoTrabajador.id_trabajo)
            .join(Trabajador, Trabajador.id == TrabajoTrabajador.id_trabajador)
            .where(TrabajoTrabajador.id.in_(ids_tt))
        ).all()
    }
    existentes = {
        j.id_trabajo_trabajador: j
        for j in db.scalars(
            select(Jornada)
            .where(
                Jornada.id_trabajo_trabajador.in_(ids_tt),
                Jornada.fecha == body.fecha,
                Jornada.estado != "ANULADA",
            )
            .with_for_update()
        )
    }

    conteo = {"creadas": 0, "actualizadas": 0, "anuladas": 0, "sin_cambios": 0}
    for r in body.registros:
        datos = asignaciones.get(r.id_trabajo_trabajador)
        if datos is None:
            raise AsignacionNoDisponibleException(f"la asignación {r.id_trabajo_trabajador} no existe")
        tt, trabajo, trabajador = datos
        piezas = r.piezas or 0
        actual = existentes.get(tt.id)

        if actual is not None and actual.estado == "PAGADA":
            if piezas != actual.piezas:
                raise JornadaPagadaException(f"({_nombre(trabajador)}, {trabajo.nombre})")
            conteo["sin_cambios"] += 1
            continue

        if piezas == 0:
            if actual is not None:
                actual.estado = "ANULADA"
                conteo["anuladas"] += 1
            else:
                conteo["sin_cambios"] += 1
            continue

        if trabajo.estado != "ACTIVO":
            raise AsignacionNoDisponibleException(f"el trabajo {trabajo.nombre} está inactivo")
        if tt.estado != "PENDIENTE":
            raise AsignacionNoDisponibleException(
                f"{_nombre(trabajador)} ya no está en el trabajo {trabajo.nombre}"
            )
        if trabajador.estado != "ACTIVO":
            raise AsignacionNoDisponibleException(f"{_nombre(trabajador)} está desactivado")

        if actual is None:
            db.add(Jornada(id_trabajo_trabajador=tt.id, fecha=body.fecha, piezas=piezas))
            conteo["creadas"] += 1
        elif actual.piezas != piezas:
            actual.piezas = piezas
            conteo["actualizadas"] += 1
        else:
            conteo["sin_cambios"] += 1

    db.commit()
    return GuardadoDiaOut(fecha=body.fecha, **conteo)


# --- Consulta de jornadas ------------------------------------------------------------------


def _consulta():
    return (
        select(Jornada, TrabajoTrabajador, Trabajo, Trabajador, Unidad)
        .join(TrabajoTrabajador, TrabajoTrabajador.id == Jornada.id_trabajo_trabajador)
        .join(Trabajo, Trabajo.id == TrabajoTrabajador.id_trabajo)
        .join(Trabajador, Trabajador.id == TrabajoTrabajador.id_trabajador)
        .join(Unidad, Unidad.id == Trabajo.id_unidad)
    )


def _a_salida(fila) -> JornadaOut:
    j, tt, trabajo, trabajador, unidad = fila
    return JornadaOut(
        id=j.id,
        fecha=j.fecha,
        id_trabajo_trabajador=tt.id,
        id_trabajo=trabajo.id,
        trabajo=trabajo.nombre,
        id_trabajador=trabajador.id,
        trabajador=_nombre(trabajador),
        piezas=j.piezas,
        unidad=unidad.nombre,
        cantidad_en_unidad=en_unidad(j.piezas, unidad.equivalencia),
        precio_trabajador=tt.precio_trabajador,
        monto=monto(j.piezas, tt.precio_trabajador, unidad.equivalencia),
        estado=j.estado,
        id_pago=j.id_pago,
        fecha_registro=j.fecha_registro,
    )


def listar(
    db: Session,
    pagination: PaginationParams,
    fecha_desde: date | None,
    fecha_hasta: date | None,
    id_trabajo: int | None,
    id_trabajador: int | None,
    estado: str | None,
) -> dict:
    q = _consulta().order_by(Jornada.fecha.desc(), Trabajo.nombre, Trabajador.nombre)
    if fecha_desde:
        q = q.where(Jornada.fecha >= fecha_desde)
    if fecha_hasta:
        q = q.where(Jornada.fecha <= fecha_hasta)
    if id_trabajo:
        q = q.where(Trabajo.id == id_trabajo)
    if id_trabajador:
        q = q.where(Trabajador.id == id_trabajador)
    if estado:
        q = q.where(Jornada.estado == estado)
    return paginar(db, q, pagination, _a_salida)


def anular(db: Session, id_jornada: int) -> JornadaOut:
    jornada = db.get(Jornada, id_jornada)
    if jornada is None:
        raise JornadaNotFoundException()
    if jornada.estado == "PAGADA":
        raise JornadaPagadaException()
    jornada.estado = "ANULADA"
    db.commit()
    return _a_salida(db.execute(_consulta().where(Jornada.id == id_jornada)).one())

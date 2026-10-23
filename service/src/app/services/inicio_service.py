from decimal import Decimal

from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from app.models.jornada import Jornada
from app.models.trabajo import Trabajo
from app.models.trabajo_trabajador import TrabajoTrabajador
from app.models.unidad import Unidad
from app.services import trabajo_service
from app.services.calculos import monto
from app.services.comun import hoy

TRABAJOS_EN_INICIO = 10


def resumen(db: Session) -> dict:
    fecha = hoy()

    piezas_hoy, trabajadores_hoy = db.execute(
        select(
            func.coalesce(func.sum(Jornada.piezas), 0),
            func.count(distinct(TrabajoTrabajador.id_trabajador)),
        )
        .join(TrabajoTrabajador, TrabajoTrabajador.id == Jornada.id_trabajo_trabajador)
        .where(Jornada.fecha == fecha, Jornada.estado != "ANULADA")
    ).one()

    # Lo que se debe: piezas pendientes por asignacion, valorizadas al precio actual.
    pendientes = db.execute(
        select(
            func.sum(Jornada.piezas),
            func.count(Jornada.id),
            func.min(Jornada.fecha),
            TrabajoTrabajador.precio_trabajador,
            Unidad.equivalencia,
        )
        .join(TrabajoTrabajador, TrabajoTrabajador.id == Jornada.id_trabajo_trabajador)
        .join(Trabajo, Trabajo.id == TrabajoTrabajador.id_trabajo)
        .join(Unidad, Unidad.id == Trabajo.id_unidad)
        .where(Jornada.estado == "PENDIENTE", TrabajoTrabajador.estado != "ANULADO")
        .group_by(TrabajoTrabajador.id, TrabajoTrabajador.precio_trabajador, Unidad.equivalencia)
    ).all()

    trabajos_activos = db.scalar(select(func.count()).where(Trabajo.estado == "ACTIVO"))
    trabajos = [
        trabajo_service.a_salida(f)
        for f in db.execute(
            trabajo_service.consulta_activos()
            .order_by(Trabajo.fecha_registro.desc(), Trabajo.id.desc())
            .limit(TRABAJOS_EN_INICIO)
        ).all()
    ]

    return {
        "fecha": fecha,
        "trabajos_activos": trabajos_activos,
        "hoy": {"piezas": piezas_hoy, "trabajadores": trabajadores_hoy},
        "por_pagar": {
            "monto": sum((monto(p, precio, eq) for p, _, _, precio, eq in pendientes), Decimal("0")),
            "jornadas": sum(n for _, n, _, _, _ in pendientes),
            "desde": min((f for _, _, f, _, _ in pendientes), default=None),
        },
        "trabajos": trabajos,
    }

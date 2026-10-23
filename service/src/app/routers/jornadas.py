from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.responses import ApiResponse, ok
from app.dependencies.auth import get_usuario_actual
from app.dependencies.database import get_db
from app.schemas.jornada import JornadaDiaUpdate, JornadaEstadoUpdate
from app.services import jornada_service
from app.services.comun import hoy
from app.utils.pagination import PaginationParams

router = APIRouter(
    prefix="/api/jornadas", tags=["Jornadas"], dependencies=[Depends(get_usuario_actual)]
)


@router.get(
    "/dia",
    response_model=ApiResponse,
    summary="Planilla del día",
    description=(
        "Trabajos activos con sus trabajadores asignados y las piezas ya anotadas en esa fecha "
        "(por defecto hoy). Es la pantalla que se llena cada día."
    ),
)
def planilla(
    fecha: date | None = Query(None, description="AAAA-MM-DD; por defecto hoy"),
    id_trabajo: int | None = Query(None),
    db: Session = Depends(get_db),
):
    return ok(jornada_service.planilla(db, fecha or hoy(), id_trabajo))


@router.put(
    "/dia",
    response_model=ApiResponse,
    summary="Guardar la planilla del día",
    description=(
        "Piezas por trabajador en una fecha (no futura). Crea, corrige o anula (0 o vacío) cada "
        "jornada en una sola operación. Las jornadas pagadas no se pueden cambiar."
    ),
)
def guardar_dia(body: JornadaDiaUpdate, db: Session = Depends(get_db)):
    return ok(jornada_service.guardar_dia(db, body), "Jornada guardada correctamente")


@router.get(
    "",
    response_model=ApiResponse,
    summary="Lista paginada de jornadas",
    description="Historial con filtros por fechas, trabajo, trabajador y estado.",
)
def listar(
    pagination: PaginationParams = Depends(),
    fecha_desde: date | None = Query(None),
    fecha_hasta: date | None = Query(None),
    id_trabajo: int | None = Query(None),
    id_trabajador: int | None = Query(None),
    estado: Literal["PENDIENTE", "PAGADA", "ANULADA"] | None = Query(None),
    db: Session = Depends(get_db),
):
    return ok(
        jornada_service.listar(
            db, pagination, fecha_desde, fecha_hasta, id_trabajo, id_trabajador, estado
        )
    )


@router.patch(
    "/{jornada_id}/estado",
    response_model=ApiResponse,
    summary="Anular una jornada",
    description="Solo jornadas pendientes de pago.",
)
def anular(jornada_id: int, body: JornadaEstadoUpdate, db: Session = Depends(get_db)):
    return ok(jornada_service.anular(db, jornada_id), "Jornada anulada correctamente")

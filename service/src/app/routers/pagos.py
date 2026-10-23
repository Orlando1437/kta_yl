from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.responses import ApiResponse, ok
from app.dependencies.auth import get_usuario_actual
from app.dependencies.database import get_db
from app.exceptions.base import ValidationException
from app.schemas.pago import PagoCreate, PagoEstadoUpdate
from app.services import pago_service
from app.utils.pagination import PaginationParams

router = APIRouter(prefix="/api/pagos", tags=["Pagos"], dependencies=[Depends(get_usuario_actual)])


@router.get(
    "/vista-previa",
    response_model=ApiResponse,
    summary="Calcular un pago sin guardarlo",
    description=(
        "Todas las jornadas pendientes del rango, agrupadas por trabajo y el total por trabajador "
        "(piezas / equivalencia x precio). Con excluir_trabajos se quitan trabajos del pago."
    ),
)
def vista_previa(
    fecha_inicio: date = Query(...),
    fecha_fin: date = Query(...),
    excluir_trabajos: list[int] = Query(default_factory=list),
    db: Session = Depends(get_db),
):
    if fecha_fin < fecha_inicio:
        raise ValidationException("La fecha final no puede ser anterior a la inicial.")
    return ok(pago_service.vista_previa(db, fecha_inicio, fecha_fin, set(excluir_trabajos)))


@router.post(
    "",
    status_code=201,
    response_model=ApiResponse,
    summary="Confirmar un pago",
    description=(
        "Hace el mismo calculo que la vista previa y lo guarda: las jornadas incluidas pasan a "
        "PAGADA. Las asignaciones de trabajos inactivos sin nada pendiente pasan a PAGADO."
    ),
)
def confirmar(body: PagoCreate, db: Session = Depends(get_db)):
    return ok(
        pago_service.confirmar(db, body.fecha_inicio, body.fecha_fin, set(body.excluir_trabajos)),
        "Pago registrado correctamente",
    )


@router.get("", response_model=ApiResponse, summary="Lista paginada de pagos")
def listar(
    pagination: PaginationParams = Depends(),
    fecha_desde: date | None = Query(None),
    fecha_hasta: date | None = Query(None),
    estado: Literal["CONFIRMADO", "ANULADO"] | None = Query(None),
    db: Session = Depends(get_db),
):
    return ok(pago_service.listar(db, pagination, fecha_desde, fecha_hasta, estado))


@router.get(
    "/{pago_id}",
    response_model=ApiResponse,
    summary="Detalle de un pago",
    description="Total por trabajador y, dentro, cuanto sale de cada trabajo.",
)
def obtener(pago_id: int, db: Session = Depends(get_db)):
    return ok(pago_service.obtener(db, pago_id))


@router.patch(
    "/{pago_id}/estado",
    response_model=ApiResponse,
    summary="Anular un pago",
    description="Sus jornadas vuelven a PENDIENTE para volver a pagarlas.",
)
def anular(pago_id: int, body: PagoEstadoUpdate, db: Session = Depends(get_db)):
    return ok(pago_service.anular(db, pago_id), "Pago anulado correctamente")

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.responses import ApiResponse, ok
from app.dependencies.auth import get_usuario_actual
from app.dependencies.database import get_db
from app.schemas.asignacion import AsignacionEstadoUpdate, AsignacionUpdate
from app.services import asignacion_service

router = APIRouter(
    prefix="/api/asignaciones",
    tags=["Asignaciones"],
    dependencies=[Depends(get_usuario_actual)],
)


@router.put(
    "/{asignacion_id}",
    response_model=ApiResponse,
    summary="Cambiar el precio de un trabajador en un trabajo",
    description="Vale para lo que falta pagar. Los pagos ya hechos conservan su precio.",
)
def actualizar(asignacion_id: int, body: AsignacionUpdate, db: Session = Depends(get_db)):
    return ok(
        asignacion_service.actualizar_precio(db, asignacion_id, body.precio_trabajador),
        "Precio actualizado correctamente",
    )


@router.patch(
    "/{asignacion_id}/estado",
    response_model=ApiResponse,
    summary="Anular o reactivar una asignación",
    description=(
        "ANULADO: sale de la jornada del día (solo si no tiene jornadas sin pagar). "
        "PENDIENTE: vuelve. PAGADO lo pone el sistema."
    ),
)
def cambiar_estado(
    asignacion_id: int, body: AsignacionEstadoUpdate, db: Session = Depends(get_db)
):
    return ok(
        asignacion_service.cambiar_estado(db, asignacion_id, body.estado),
        "Estado actualizado correctamente",
    )

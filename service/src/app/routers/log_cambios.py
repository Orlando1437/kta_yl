from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.responses import ApiResponse, ok
from app.dependencies.auth import solo_administrador
from app.dependencies.database import get_db
from app.services import log_cambio_service
from app.utils.pagination import PaginationParams

router = APIRouter(
    prefix="/api/log-cambios", tags=["Log de cambios"], dependencies=[Depends(solo_administrador)]
)

Tabla = Literal[
    "usuarios", "unidades", "clientes", "trabajos", "trabajo_fotos", "trabajadores",
    "trabajo_trabajador", "jornadas", "pagos", "pago_detalle",
]


@router.get(
    "",
    response_model=ApiResponse,
    summary="Historial de cambios",
    description=(
        "Solo administrador. Quién creó, editó o cambió el estado de cada registro, con el valor "
        "anterior y el nuevo de cada campo. Las contraseñas no se muestran."
    ),
)
def listar(
    pagination: PaginationParams = Depends(),
    tabla: Tabla | None = Query(None),
    id_registro: int | None = Query(None),
    id_usuario: int | None = Query(None, description="Quién hizo el cambio"),
    accion: Literal["CREACION", "EDICION", "CAMBIO_ESTADO"] | None = Query(None),
    fecha_desde: date | None = Query(None),
    fecha_hasta: date | None = Query(None),
    db: Session = Depends(get_db),
):
    return ok(
        log_cambio_service.listar(
            db, pagination, tabla, id_registro, id_usuario, accion, fecha_desde, fecha_hasta
        )
    )

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.responses import ApiResponse, ok
from app.dependencies.auth import get_usuario_actual
from app.dependencies.database import get_db
from app.schemas.unidad import UnidadCreate, UnidadEstadoUpdate, UnidadUpdate
from app.services import unidad_service
from app.utils.pagination import PaginationParams

router = APIRouter(
    prefix="/api/unidades", tags=["Unidades"], dependencies=[Depends(get_usuario_actual)]
)


@router.get(
    "",
    response_model=ApiResponse,
    summary="Lista de unidades de medida",
    description="UNIDAD = 1 pieza, MILLAR = 1000 piezas, y las que se agreguen.",
)
def listar(
    pagination: PaginationParams = Depends(),
    estado: Literal["ACTIVO", "INACTIVO"] | None = Query(None),
    db: Session = Depends(get_db),
):
    return ok(unidad_service.listar(db, pagination, estado))


@router.get("/{unidad_id}", response_model=ApiResponse, summary="Detalle de una unidad")
def obtener(unidad_id: int, db: Session = Depends(get_db)):
    return ok(unidad_service.obtener(db, unidad_id))


@router.post(
    "",
    status_code=201,
    response_model=ApiResponse,
    summary="Crear una unidad",
    description="El nombre se guarda en mayúsculas.",
)
def crear(body: UnidadCreate, db: Session = Depends(get_db)):
    return ok(unidad_service.crear(db, body), "Unidad creada correctamente")


@router.put(
    "/{unidad_id}",
    response_model=ApiResponse,
    summary="Editar una unidad",
    description="La equivalencia no se puede cambiar si la unidad ya se usa en trabajos.",
)
def actualizar(unidad_id: int, body: UnidadUpdate, db: Session = Depends(get_db)):
    return ok(unidad_service.actualizar(db, unidad_id, body), "Unidad actualizada correctamente")


@router.patch(
    "/{unidad_id}/estado",
    response_model=ApiResponse,
    summary="Activar o desactivar una unidad",
    description="Una unidad inactiva no se ofrece para trabajos nuevos.",
)
def cambiar_estado(unidad_id: int, body: UnidadEstadoUpdate, db: Session = Depends(get_db)):
    return ok(
        unidad_service.cambiar_estado(db, unidad_id, body.estado), "Estado actualizado correctamente"
    )

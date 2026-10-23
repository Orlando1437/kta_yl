from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.responses import ApiResponse, ok
from app.dependencies.auth import get_usuario_actual
from app.dependencies.database import get_db
from app.schemas.trabajador import TrabajadorCreate, TrabajadorEstadoUpdate, TrabajadorUpdate
from app.services import trabajador_service
from app.utils.pagination import PaginationParams

router = APIRouter(
    prefix="/api/trabajadores", tags=["Trabajadores"], dependencies=[Depends(get_usuario_actual)]
)


@router.get(
    "",
    response_model=ApiResponse,
    summary="Lista paginada de trabajadores",
    description="Busca por nombre, apellido o DNI.",
)
def listar(
    pagination: PaginationParams = Depends(),
    search: str | None = Query(None, description="Texto a buscar"),
    estado: Literal["ACTIVO", "INACTIVO"] | None = Query(None),
    db: Session = Depends(get_db),
):
    return ok(trabajador_service.listar(db, pagination, search, estado))


@router.get("/{trabajador_id}", response_model=ApiResponse, summary="Detalle de un trabajador")
def obtener(trabajador_id: int, db: Session = Depends(get_db)):
    return ok(trabajador_service.obtener(db, trabajador_id))


@router.post(
    "",
    status_code=201,
    response_model=ApiResponse,
    summary="Crear un trabajador",
    description="DNI de 8 dígitos, no se puede repetir.",
)
def crear(body: TrabajadorCreate, db: Session = Depends(get_db)):
    return ok(trabajador_service.crear(db, body), "Trabajador creado correctamente")


@router.put("/{trabajador_id}", response_model=ApiResponse, summary="Editar un trabajador")
def actualizar(trabajador_id: int, body: TrabajadorUpdate, db: Session = Depends(get_db)):
    return ok(
        trabajador_service.actualizar(db, trabajador_id, body),
        "Trabajador actualizado correctamente",
    )


@router.patch(
    "/{trabajador_id}/estado",
    response_model=ApiResponse,
    summary="Activar o desactivar un trabajador",
    description="Inactivo: ya no sale en la jornada del día. Lo que se le debe se sigue pagando.",
)
def cambiar_estado(
    trabajador_id: int, body: TrabajadorEstadoUpdate, db: Session = Depends(get_db)
):
    return ok(
        trabajador_service.cambiar_estado(db, trabajador_id, body.estado),
        "Estado actualizado correctamente",
    )

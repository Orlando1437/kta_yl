from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.responses import ApiResponse, ok
from app.dependencies.auth import get_usuario_actual
from app.dependencies.database import get_db
from app.schemas.cliente import ClienteCreate, ClienteEstadoUpdate, ClienteUpdate
from app.services import cliente_service
from app.utils.pagination import PaginationParams

router = APIRouter(
    prefix="/api/clientes", tags=["Clientes"], dependencies=[Depends(get_usuario_actual)]
)


@router.get(
    "",
    response_model=ApiResponse,
    summary="Lista paginada de clientes",
    description="Busca por razón social o número de documento.",
)
def listar(
    pagination: PaginationParams = Depends(),
    search: str | None = Query(None, description="Texto a buscar"),
    estado: Literal["ACTIVO", "INACTIVO"] | None = Query(None),
    db: Session = Depends(get_db),
):
    return ok(cliente_service.listar(db, pagination, search, estado))


@router.get("/{cliente_id}", response_model=ApiResponse, summary="Detalle de un cliente")
def obtener(cliente_id: int, db: Session = Depends(get_db)):
    return ok(cliente_service.obtener(db, cliente_id))


@router.post(
    "",
    status_code=201,
    response_model=ApiResponse,
    summary="Crear un cliente",
    description="RUC de 11 dígitos o DNI de 8. El documento no se puede repetir.",
)
def crear(body: ClienteCreate, db: Session = Depends(get_db)):
    return ok(cliente_service.crear(db, body), "Cliente creado correctamente")


@router.put("/{cliente_id}", response_model=ApiResponse, summary="Editar un cliente")
def actualizar(cliente_id: int, body: ClienteUpdate, db: Session = Depends(get_db)):
    return ok(cliente_service.actualizar(db, cliente_id, body), "Cliente actualizado correctamente")


@router.patch(
    "/{cliente_id}/estado",
    response_model=ApiResponse,
    summary="Activar o desactivar un cliente",
    description="No se puede desactivar un cliente con trabajos activos.",
)
def cambiar_estado(cliente_id: int, body: ClienteEstadoUpdate, db: Session = Depends(get_db)):
    return ok(
        cliente_service.cambiar_estado(db, cliente_id, body.estado),
        "Estado actualizado correctamente",
    )

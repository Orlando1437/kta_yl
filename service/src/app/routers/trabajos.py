from typing import Literal

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.config import FOTOS_MAX_MB
from app.core.responses import ApiResponse, ok
from app.dependencies.auth import get_usuario_actual
from app.dependencies.database import get_db
from app.schemas.asignacion import AsignacionCreate
from app.schemas.trabajo import TrabajoCreate, TrabajoEstadoUpdate, TrabajoUpdate
from app.services import asignacion_service, foto_service, trabajo_service
from app.utils.pagination import PaginationParams

router = APIRouter(
    prefix="/api/trabajos", tags=["Trabajos"], dependencies=[Depends(get_usuario_actual)]
)


@router.get(
    "",
    response_model=ApiResponse,
    summary="Lista paginada de trabajos",
    description="Con cliente, unidad, total y avance. Busca por nombre del trabajo o del cliente.",
)
def listar(
    pagination: PaginationParams = Depends(),
    search: str | None = Query(None, description="Texto a buscar"),
    estado: Literal["ACTIVO", "INACTIVO"] | None = Query(None),
    id_cliente: int | None = Query(None),
    db: Session = Depends(get_db),
):
    return ok(trabajo_service.listar(db, pagination, search, estado, id_cliente))


@router.get("/{trabajo_id}", response_model=ApiResponse, summary="Detalle de un trabajo")
def obtener(trabajo_id: int, db: Session = Depends(get_db)):
    return ok(trabajo_service.obtener(db, trabajo_id))


@router.post(
    "",
    status_code=201,
    response_model=ApiResponse,
    summary="Crear un trabajo",
    description="Cantidad y precio van en la unidad del trabajo (ej. 50 millares a S/ 250 el millar).",
)
def crear(body: TrabajoCreate, db: Session = Depends(get_db)):
    return ok(trabajo_service.crear(db, body), "Trabajo creado correctamente")


@router.put(
    "/{trabajo_id}",
    response_model=ApiResponse,
    summary="Editar un trabajo",
    description="La unidad no se puede cambiar si ya hay jornadas registradas.",
)
def actualizar(trabajo_id: int, body: TrabajoUpdate, db: Session = Depends(get_db)):
    return ok(trabajo_service.actualizar(db, trabajo_id, body), "Trabajo actualizado correctamente")


@router.patch(
    "/{trabajo_id}/estado",
    response_model=ApiResponse,
    summary="Activar o desactivar un trabajo",
    description=(
        "INACTIVO (terminado o cancelado): no se registran más jornadas y las asignaciones sin nada "
        "por pagar pasan a PAGADO. ACTIVO: vuelven a PENDIENTE."
    ),
)
def cambiar_estado(trabajo_id: int, body: TrabajoEstadoUpdate, db: Session = Depends(get_db)):
    return ok(
        trabajo_service.cambiar_estado(db, trabajo_id, body.estado),
        "Estado actualizado correctamente",
    )


@router.get(
    "/{trabajo_id}/trabajadores",
    response_model=ApiResponse,
    summary="Trabajadores asignados al trabajo",
    description="Con su precio, piezas hechas y lo que se les debe en este trabajo.",
)
def listar_asignaciones(trabajo_id: int, db: Session = Depends(get_db)):
    return ok(asignacion_service.listar_por_trabajo(db, trabajo_id))


@router.get(
    "/{trabajo_id}/fotos",
    response_model=ApiResponse,
    summary="Fotos del trabajo",
    description="Las fotos activas, de la mas reciente a la mas antigua.",
)
def listar_fotos(trabajo_id: int, db: Session = Depends(get_db)):
    return ok(foto_service.listar(db, trabajo_id))


@router.post(
    "/{trabajo_id}/fotos",
    status_code=201,
    response_model=ApiResponse,
    summary="Subir una foto al trabajo",
    description=(
        f"Una foto por peticion (JPG, PNG o WEBP, hasta {FOTOS_MAX_MB} MB). Se guarda como WEBP de "
        "hasta 1600 px y sin metadatos (se quita la ubicacion GPS del celular)."
    ),
)
def subir_foto(trabajo_id: int, archivo: UploadFile = File(...), db: Session = Depends(get_db)):
    # Se lee un byte de mas para saber si pasa el limite sin cargar archivos enormes.
    contenido = archivo.file.read(FOTOS_MAX_MB * 1024 * 1024 + 1)
    return ok(
        foto_service.subir(db, trabajo_id, archivo.filename, contenido), "Foto subida correctamente"
    )


@router.post(
    "/{trabajo_id}/trabajadores",
    status_code=201,
    response_model=ApiResponse,
    summary="Asignar un trabajador al trabajo",
    description="Si ya estuvo asignado y se anulo, se reactiva con el precio nuevo.",
)
def asignar(trabajo_id: int, body: AsignacionCreate, db: Session = Depends(get_db)):
    return ok(asignacion_service.asignar(db, trabajo_id, body), "Trabajador asignado correctamente")

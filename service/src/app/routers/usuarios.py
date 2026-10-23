from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.responses import ApiResponse, ok
from app.dependencies.auth import get_sesion_actual, solo_administrador
from app.dependencies.database import get_db
from app.models.usuario import Usuario
from app.models.usuario_token import UsuarioToken
from app.schemas.usuario import (
    UsuarioCreate,
    UsuarioEstadoUpdate,
    UsuarioPasswordReset,
    UsuarioUpdate,
)
from app.services import usuario_service
from app.utils.pagination import PaginationParams

router = APIRouter(
    prefix="/api/usuarios", tags=["Usuarios"], dependencies=[Depends(solo_administrador)]
)


@router.get(
    "",
    response_model=ApiResponse,
    summary="Lista paginada de usuarios",
    description="Solo administrador. Busca por usuario, nombre o apellido.",
)
def listar(
    pagination: PaginationParams = Depends(),
    search: str | None = Query(None, description="Texto a buscar"),
    estado: Literal["ACTIVO", "INACTIVO"] | None = Query(None),
    rol: Literal["ADMINISTRADOR", "ENCARGADO"] | None = Query(None),
    db: Session = Depends(get_db),
):
    return ok(usuario_service.listar(db, pagination, search, estado, rol))


@router.get("/{usuario_id}", response_model=ApiResponse, summary="Detalle de un usuario")
def obtener(usuario_id: int, db: Session = Depends(get_db)):
    return ok(usuario_service.obtener(db, usuario_id))


@router.post(
    "",
    status_code=201,
    response_model=ApiResponse,
    summary="Crear un usuario",
    description="El usuario se guarda en minúsculas; la contraseña, cifrada.",
)
def crear(body: UsuarioCreate, db: Session = Depends(get_db)):
    return ok(usuario_service.crear(db, body), "Usuario creado correctamente")


@router.put(
    "/{usuario_id}",
    response_model=ApiResponse,
    summary="Editar un usuario",
    description="No cambia el nombre de usuario ni la contraseña. Debe quedar un administrador activo.",
)
def actualizar(usuario_id: int, body: UsuarioUpdate, db: Session = Depends(get_db)):
    return ok(usuario_service.actualizar(db, usuario_id, body), "Usuario actualizado correctamente")


@router.patch(
    "/{usuario_id}/estado",
    response_model=ApiResponse,
    summary="Activar o desactivar un usuario",
    description="Al desactivarlo se cierran sus sesiones al instante. No puedes desactivarte a ti mismo.",
)
def cambiar_estado(
    usuario_id: int,
    body: UsuarioEstadoUpdate,
    operador: Usuario = Depends(solo_administrador),
    db: Session = Depends(get_db),
):
    return ok(
        usuario_service.cambiar_estado(db, usuario_id, body.estado, operador.id),
        "Estado actualizado correctamente",
    )


@router.patch(
    "/{usuario_id}/password",
    response_model=ApiResponse,
    summary="Restablecer la contraseña de un usuario",
    description="Para quien la olvidó: pone una nueva, lo desbloquea y cierra sus sesiones.",
)
def restablecer_password(
    usuario_id: int,
    body: UsuarioPasswordReset,
    sesion: UsuarioToken = Depends(get_sesion_actual),
    db: Session = Depends(get_db),
):
    return ok(
        usuario_service.restablecer_password(db, usuario_id, body.password_nueva, sesion.id),
        "Contraseña restablecida correctamente",
    )

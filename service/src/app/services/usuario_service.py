from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.exceptions.negocio import (
    AutoDesactivacionException,
    UltimoAdministradorException,
    UsuarioDuplicadoException,
    UsuarioNotFoundException,
)
from app.models.usuario import Usuario
from app.schemas.usuario import UsuarioCreate, UsuarioOut, UsuarioUpdate
from app.services import auth_service
from app.services.comun import filtro_texto, paginar
from app.utils.pagination import PaginationParams


def _get_usuario_or_raise(db: Session, id_usuario: int) -> Usuario:
    usuario = db.get(Usuario, id_usuario)
    if usuario is None:
        raise UsuarioNotFoundException()
    return usuario


def _es_ultimo_admin_activo(db: Session, usuario: Usuario) -> bool:
    if usuario.rol != "ADMINISTRADOR" or usuario.estado != "ACTIVO":
        return False
    otros = db.scalar(
        select(func.count()).where(
            Usuario.rol == "ADMINISTRADOR", Usuario.estado == "ACTIVO", Usuario.id != usuario.id
        )
    )
    return otros == 0


def listar(
    db: Session,
    pagination: PaginationParams,
    search: str | None,
    estado: str | None,
    rol: str | None,
) -> dict:
    q = select(Usuario).order_by(Usuario.nombre, Usuario.apellido)
    condicion = filtro_texto(search, Usuario.usuario, Usuario.nombre, Usuario.apellido)
    if condicion is not None:
        q = q.where(condicion)
    if estado:
        q = q.where(Usuario.estado == estado)
    if rol:
        q = q.where(Usuario.rol == rol)
    return paginar(db, q, pagination, UsuarioOut.model_validate)


def obtener(db: Session, id_usuario: int) -> UsuarioOut:
    return UsuarioOut.model_validate(_get_usuario_or_raise(db, id_usuario))


def crear(db: Session, body: UsuarioCreate) -> UsuarioOut:
    if db.scalar(select(Usuario).where(func.lower(Usuario.usuario) == body.usuario)):
        raise UsuarioDuplicadoException(body.usuario)
    usuario = Usuario(
        **body.model_dump(exclude={"password"}), password_hash=hash_password(body.password)
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return UsuarioOut.model_validate(usuario)


def actualizar(db: Session, id_usuario: int, body: UsuarioUpdate) -> UsuarioOut:
    usuario = _get_usuario_or_raise(db, id_usuario)
    if body.rol != "ADMINISTRADOR" and _es_ultimo_admin_activo(db, usuario):
        raise UltimoAdministradorException()
    for campo, valor in body.model_dump().items():
        setattr(usuario, campo, valor)
    db.commit()
    db.refresh(usuario)
    return UsuarioOut.model_validate(usuario)


def cambiar_estado(db: Session, id_usuario: int, estado: str, id_operador: int) -> UsuarioOut:
    usuario = _get_usuario_or_raise(db, id_usuario)
    if estado == "INACTIVO":
        if usuario.id == id_operador:
            raise AutoDesactivacionException()
        if _es_ultimo_admin_activo(db, usuario):
            raise UltimoAdministradorException()
        auth_service.revocar_sesiones(db, usuario.id)
    else:
        usuario.intentos_fallidos = 0
        usuario.bloqueado_hasta = None
    usuario.estado = estado
    db.commit()
    db.refresh(usuario)
    return UsuarioOut.model_validate(usuario)


def restablecer_password(
    db: Session, id_usuario: int, password_nueva: str, id_sesion_operador: int
) -> UsuarioOut:
    """El administrador pone una contraseña nueva: cierra las sesiones del usuario y lo desbloquea.

    Si es su propio usuario, su sesión actual sigue abierta.
    """
    usuario = _get_usuario_or_raise(db, id_usuario)
    usuario.password_hash = hash_password(password_nueva)
    usuario.intentos_fallidos = 0
    usuario.bloqueado_hasta = None
    auth_service.revocar_sesiones(db, usuario.id, excepto_id=id_sesion_operador)
    db.commit()
    db.refresh(usuario)
    return UsuarioOut.model_validate(usuario)

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import CLAVE_USUARIO
from app.dependencies.database import get_db
from app.exceptions.auth import SinPermisoException, TokenRequeridoException
from app.models.usuario import Usuario
from app.models.usuario_token import UsuarioToken
from app.services import auth_service

security = HTTPBearer(auto_error=False)


def get_sesion_actual(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
) -> UsuarioToken:
    """Valida el token Bearer y deja al usuario en la sesión de base para la auditoría."""
    if not credentials or not credentials.credentials:
        raise TokenRequeridoException()
    sesion = auth_service.validar_token(db, credentials.credentials)
    db.info[CLAVE_USUARIO] = sesion.id_usuario
    return sesion


def get_usuario_actual(sesion: UsuarioToken = Depends(get_sesion_actual)) -> Usuario:
    return sesion.usuario


def solo_administrador(usuario: Usuario = Depends(get_usuario_actual)) -> Usuario:
    if usuario.rol != "ADMINISTRADOR":
        raise SinPermisoException()
    return usuario

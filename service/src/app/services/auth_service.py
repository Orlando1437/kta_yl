"""Login con token guardado en la base (como api-management de Deltron, pero con la huella SHA-256).

Para pasar a JWT en el futuro solo cambian este archivo y dependencies/auth.py:
el frontend envia "Authorization: Bearer <token>" en ambos casos.
"""

import math
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.config import LOGIN_BLOQUEO_MINUTOS, LOGIN_MAX_INTENTOS, TOKEN_VALIDITY_HOURS
from app.core.security import generar_token, hash_password, hash_token, verificar_password
from app.exceptions.auth import (
    CredencialesInvalidasException,
    PasswordActualIncorrectaException,
    PasswordRepetidaException,
    TokenInvalidoException,
    UsuarioBloqueadoException,
    UsuarioInactivoException,
)
from app.models.usuario import Usuario
from app.models.usuario_token import UsuarioToken

# Si el usuario no existe se verifica contra este hash igual: la respuesta tarda lo mismo
# y no se puede averiguar que usuarios existen midiendo el tiempo.
_HASH_FICTICIO = hash_password("usuario-que-no-existe")


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def _minutos_restantes(hasta: datetime) -> int:
    return max(1, math.ceil((hasta - _ahora()).total_seconds() / 60))


def login(
    db: Session, usuario: str, password: str, ip: str | None, user_agent: str | None
) -> tuple[str, UsuarioToken]:
    """Valida usuario y contraseña. Devuelve el token (solo esta vez) y la sesión creada."""
    ahora = _ahora()
    u = db.scalar(select(Usuario).where(func.lower(Usuario.usuario) == usuario.strip().lower()))

    if u and u.bloqueado_hasta and u.bloqueado_hasta > ahora:
        raise UsuarioBloqueadoException(_minutos_restantes(u.bloqueado_hasta))

    if not verificar_password(password, u.password_hash if u else _HASH_FICTICIO) or not u:
        if u:
            u.intentos_fallidos += 1
            if u.intentos_fallidos >= LOGIN_MAX_INTENTOS:
                u.intentos_fallidos = 0
                u.bloqueado_hasta = ahora + timedelta(minutes=LOGIN_BLOQUEO_MINUTOS)
                db.commit()
                raise UsuarioBloqueadoException(LOGIN_BLOQUEO_MINUTOS)
            db.commit()
        raise CredencialesInvalidasException()

    if u.estado != "ACTIVO":
        raise UsuarioInactivoException()

    u.intentos_fallidos = 0
    u.bloqueado_hasta = None
    u.ultimo_acceso = ahora

    token = generar_token()
    sesion = UsuarioToken(
        id_usuario=u.id,
        token_hash=hash_token(token),
        fecha_expiracion=ahora + timedelta(hours=TOKEN_VALIDITY_HOURS),
        ip=ip[:45] if ip else None,
        user_agent=user_agent[:300] if user_agent else None,
    )
    db.add(sesion)
    db.commit()
    return token, sesion


def validar_token(db: Session, token: str) -> UsuarioToken:
    """Sesión vigente del token, o TokenInvalidoException."""
    sesion = db.scalar(select(UsuarioToken).where(UsuarioToken.token_hash == hash_token(token)))
    if (
        not sesion
        or sesion.fecha_revocacion is not None
        or sesion.fecha_expiracion <= _ahora()
        or sesion.usuario.estado != "ACTIVO"
    ):
        raise TokenInvalidoException()
    return sesion


def logout(db: Session, sesion: UsuarioToken) -> None:
    sesion.fecha_revocacion = _ahora()
    db.commit()


def revocar_sesiones(db: Session, id_usuario: int, excepto_id: int | None = None) -> None:
    """Cierra todas las sesiones vigentes del usuario (menos excepto_id)."""
    condicion = [UsuarioToken.id_usuario == id_usuario, UsuarioToken.fecha_revocacion.is_(None)]
    if excepto_id is not None:
        condicion.append(UsuarioToken.id != excepto_id)
    db.execute(update(UsuarioToken).where(*condicion).values(fecha_revocacion=_ahora()))


def cambiar_password(
    db: Session, sesion: UsuarioToken, password_actual: str, password_nueva: str
) -> None:
    """Cambia la contraseña y cierra las demás sesiones del usuario (esta sigue abierta)."""
    u = sesion.usuario
    if not verificar_password(password_actual, u.password_hash):
        raise PasswordActualIncorrectaException()
    if password_actual == password_nueva:
        raise PasswordRepetidaException()
    u.password_hash = hash_password(password_nueva)
    revocar_sesiones(db, u.id, excepto_id=sesion.id)
    db.commit()

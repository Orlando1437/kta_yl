from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.config import TOKEN_VALIDITY_HOURS
from app.core.responses import ApiResponse, ok
from app.dependencies.auth import get_sesion_actual
from app.dependencies.database import get_db
from app.models.usuario_token import UsuarioToken
from app.schemas.auth import LoginOut, LoginRequest, PasswordUpdate, UsuarioSesionOut
from app.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["Autenticacion"])


def _ip_cliente(request: Request) -> str | None:
    # En Render la app esta detras de un proxy: la IP real viene en X-Forwarded-For.
    reenviada = request.headers.get("x-forwarded-for")
    if reenviada:
        return reenviada.split(",")[0].strip()
    return request.client.host if request.client else None


@router.post(
    "/login",
    response_model=ApiResponse,
    summary="Iniciar sesión",
    description=(
        "Valida usuario y contraseña y devuelve un token Bearer que vence en "
        "TOKEN_VALIDITY_HOURS horas. Tras LOGIN_MAX_INTENTOS fallos seguidos el usuario "
        "queda bloqueado LOGIN_BLOQUEO_MINUTOS minutos."
    ),
)
def login(body: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    token, sesion = auth_service.login(
        db, body.usuario, body.password, _ip_cliente(request), request.headers.get("user-agent")
    )
    response.headers["Cache-Control"] = "no-store"
    data = LoginOut(
        token=token,
        expires_in=TOKEN_VALIDITY_HOURS * 3600,
        expires_at=sesion.fecha_expiracion,
        usuario=UsuarioSesionOut.model_validate(sesion.usuario),
    )
    return ok(data, "Sesión iniciada correctamente")


@router.post(
    "/logout",
    response_model=ApiResponse,
    summary="Cerrar sesión",
    description="Anula el token actual: deja de servir al instante.",
)
def logout(sesion: UsuarioToken = Depends(get_sesion_actual), db: Session = Depends(get_db)):
    auth_service.logout(db, sesion)
    return ok(message="Sesión cerrada correctamente")


@router.get(
    "/me",
    response_model=ApiResponse,
    summary="Usuario de la sesión",
    description="Datos del usuario logueado y cuando vence su sesión.",
)
def me(sesion: UsuarioToken = Depends(get_sesion_actual)):
    return ok(
        {
            "usuario": UsuarioSesionOut.model_validate(sesion.usuario),
            "expires_at": sesion.fecha_expiracion,
        }
    )


@router.patch(
    "/password",
    response_model=ApiResponse,
    summary="Cambiar mi contraseña",
    description=(
        "Pide la contraseña actual. Al cambiarla se cierran las demás sesiones del usuario; "
        "la actual sigue abierta."
    ),
)
def cambiar_password(
    body: PasswordUpdate,
    sesion: UsuarioToken = Depends(get_sesion_actual),
    db: Session = Depends(get_db),
):
    auth_service.cambiar_password(db, sesion, body.password_actual, body.password_nueva)
    return ok(message="Contraseña actualizada correctamente")

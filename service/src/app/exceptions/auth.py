from app.exceptions.base import (
    AppException,
    ForbiddenException,
    UnauthorizedException,
    ValidationException,
)


class CredencialesInvalidasException(UnauthorizedException):
    # Mismo mensaje si el usuario no existe o la contrasena esta mal: no revela que usuarios existen.
    def __init__(self):
        super().__init__("Usuario o contraseña incorrectos.")


class UsuarioBloqueadoException(AppException):
    def __init__(self, minutos: int):
        super().__init__(
            f"Demasiados intentos fallidos. Intenta de nuevo en {minutos} minuto(s).",
            429,
            {"minutos_restantes": minutos},
        )


class UsuarioInactivoException(ForbiddenException):
    def __init__(self):
        super().__init__("Tu usuario está desactivado. Habla con el administrador.")


class TokenRequeridoException(UnauthorizedException):
    def __init__(self):
        super().__init__("Token Bearer requerido.")


class TokenInvalidoException(UnauthorizedException):
    def __init__(self):
        super().__init__("Sesión inválida o vencida. Vuelve a iniciar sesión.")


class SinPermisoException(ForbiddenException):
    def __init__(self):
        super().__init__("Solo el administrador puede hacer esta acción.")


class PasswordActualIncorrectaException(ValidationException):
    def __init__(self):
        super().__init__("La contraseña actual no es correcta.")


class PasswordRepetidaException(ValidationException):
    def __init__(self):
        super().__init__("La nueva contraseña debe ser distinta de la actual.")

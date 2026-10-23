class AppException(Exception):
    """Error de negocio: el manejador global lo convierte en {success: false, message, data}."""

    def __init__(self, message: str, http_status: int = 400, data: dict | None = None):
        super().__init__(message)
        self.message = message
        self.http_status = http_status
        self.data = data


class ValidationException(AppException):
    def __init__(self, message: str = "Los datos enviados no son válidos."):
        super().__init__(message, 400)


class UnauthorizedException(AppException):
    def __init__(self, message: str = "No autorizado."):
        super().__init__(message, 401)


class ForbiddenException(AppException):
    def __init__(self, message: str = "No tienes permiso para esta acción."):
        super().__init__(message, 403)


class NotFoundException(AppException):
    def __init__(self, message: str = "El recurso solicitado no existe."):
        super().__init__(message, 404)


class ConflictException(AppException):
    def __init__(self, message: str = "El registro entra en conflicto con otro existente."):
        super().__init__(message, 409)

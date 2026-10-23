"""Errores de negocio por modulo (como exceptions/user.py y api.py de api-management)."""

from app.exceptions.base import (
    AppException,
    ConflictException,
    NotFoundException,
    ValidationException,
)


# --- Usuarios
class UsuarioNotFoundException(NotFoundException):
    def __init__(self):
        super().__init__("El usuario no existe.")


class UsuarioDuplicadoException(ConflictException):
    def __init__(self, usuario: str):
        super().__init__(f"Ya existe el usuario '{usuario}'.")


class UltimoAdministradorException(ConflictException):
    def __init__(self):
        super().__init__("Debe quedar al menos un administrador activo.")


class AutoDesactivacionException(ConflictException):
    def __init__(self):
        super().__init__("No puedes desactivar tu propio usuario.")


# --- Unidades
class UnidadNotFoundException(NotFoundException):
    def __init__(self):
        super().__init__("La unidad no existe.")


class UnidadDuplicadaException(ConflictException):
    def __init__(self, nombre: str):
        super().__init__(f"Ya existe la unidad '{nombre}'.")


class UnidadEnUsoException(ConflictException):
    def __init__(self):
        super().__init__(
            "No se puede cambiar la equivalencia: la unidad ya se usa en trabajos. Crea una unidad nueva."
        )


# --- Clientes
class ClienteNotFoundException(NotFoundException):
    def __init__(self):
        super().__init__("El cliente no existe.")


class ClienteDuplicadoException(ConflictException):
    def __init__(self, numero_documento: str):
        super().__init__(f"Ya existe un cliente con el documento {numero_documento}.")


class ClienteConTrabajosActivosException(ConflictException):
    def __init__(self):
        super().__init__("El cliente tiene trabajos activos. Desactívalos primero.")


# --- Trabajadores
class TrabajadorNotFoundException(NotFoundException):
    def __init__(self):
        super().__init__("El trabajador no existe.")


class TrabajadorDuplicadoException(ConflictException):
    def __init__(self, dni: str):
        super().__init__(f"Ya existe un trabajador con el DNI {dni}.")


# --- Trabajos y asignaciones
class TrabajoNotFoundException(NotFoundException):
    def __init__(self):
        super().__init__("El trabajo no existe.")


class TrabajoInactivoException(ConflictException):
    def __init__(self):
        super().__init__("El trabajo está inactivo.")


class RegistroInactivoException(ValidationException):
    """Se eligio un cliente, unidad o trabajador desactivado."""

    def __init__(self, que: str):
        super().__init__(f"{que} está desactivado.")


class CambioUnidadConJornadasException(ConflictException):
    def __init__(self):
        super().__init__("No se puede cambiar la unidad: el trabajo ya tiene jornadas registradas.")


class AsignacionNotFoundException(NotFoundException):
    def __init__(self):
        super().__init__("La asignación no existe.")


class AsignacionDuplicadaException(ConflictException):
    def __init__(self):
        super().__init__("El trabajador ya está asignado a este trabajo.")


class AsignacionConJornadasPendientesException(ConflictException):
    def __init__(self):
        super().__init__(
            "La asignación tiene jornadas sin pagar. Págalas o anúlalas antes de anularla."
        )


class AsignacionNoEditableException(ConflictException):
    def __init__(self, estado: str):
        super().__init__(f"La asignación está {estado} y no se puede modificar.")


# --- Fotos
class FotoNotFoundException(NotFoundException):
    def __init__(self):
        super().__init__("La foto no existe.")


class FotoInvalidaException(ValidationException):
    def __init__(self):
        super().__init__("El archivo no es una imagen válida. Sube una foto JPG, PNG o WEBP.")


class FotoMuyGrandeException(AppException):
    def __init__(self, max_mb: int):
        super().__init__(f"La foto pesa más de {max_mb} MB.", 413)


# --- Jornadas
class JornadaNotFoundException(NotFoundException):
    def __init__(self):
        super().__init__("La jornada no existe.")


class FechaFuturaException(ValidationException):
    def __init__(self):
        super().__init__("No se pueden registrar jornadas de fechas futuras.")


class JornadaPagadaException(ConflictException):
    def __init__(self, detalle: str = ""):
        super().__init__(f"La jornada ya está pagada y no se puede cambiar. {detalle}".strip())


class AsignacionNoDisponibleException(ValidationException):
    def __init__(self, detalle: str):
        super().__init__(f"No se puede registrar la jornada: {detalle}.")


# --- Pagos
class PagoNotFoundException(NotFoundException):
    def __init__(self):
        super().__init__("El pago no existe.")


class PagoSinJornadasException(ValidationException):
    def __init__(self):
        super().__init__("No hay jornadas pendientes de pago en ese rango (con los trabajos elegidos).")


class PagoAnuladoException(ConflictException):
    def __init__(self):
        super().__init__("El pago ya está anulado.")

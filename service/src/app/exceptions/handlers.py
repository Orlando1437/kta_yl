import logging

from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.responses import error
from app.exceptions.base import AppException

logger = logging.getLogger(__name__)

# Mensaje segun el tipo de restriccion (los nombres siguen CONVENCION_NOMBRES de core/database.py).
_MENSAJES_RESTRICCION = {
    "uq": "Ya existe un registro con esos datos.",
    "fk": "El registro relacionado no existe o no se puede usar.",
    "ck": "Algún dato no cumple las reglas permitidas.",
}


def app_exception_handler(request: Request, exc: AppException):
    return error(exc.message, exc.http_status, exc.data)


def http_exception_handler(request: Request, exc: StarletteHTTPException):
    mensajes = {404: "La ruta solicitada no existe.", 405: "Método no permitido."}
    return error(mensajes.get(exc.status_code, str(exc.detail)), exc.status_code)


def validation_exception_handler(request: Request, exc: RequestValidationError):
    errores = jsonable_encoder(exc.errors())
    primero = errores[0] if errores else {}
    campo = ".".join(str(p) for p in primero.get("loc", []) if p != "body")
    mensaje = primero.get("msg", "Datos no válidos.")
    # Los validadores propios lanzan ValueError: pydantic antepone "Value error, ".
    mensaje = mensaje.removeprefix("Value error, ")
    if campo:
        mensaje = f"{campo}: {mensaje}"
    return error(mensaje, 422, {"detail": errores})


def integrity_error_handler(request: Request, exc: IntegrityError):
    restriccion = getattr(getattr(exc.orig, "diag", None), "constraint_name", None) or ""
    if restriccion.startswith("pk_") or not restriccion:
        logger.exception("Error de integridad sin restriccion conocida")
        return error("No se pudo guardar el registro.", 409)
    mensaje = _MENSAJES_RESTRICCION.get(restriccion[:2], "No se pudo guardar el registro.")
    return error(mensaje, 409, {"restriccion": restriccion})


def generic_exception_handler(request: Request, exc: Exception):
    logger.exception("Error no controlado en %s %s", request.method, request.url.path)
    return error("Error interno del servidor.", 500)

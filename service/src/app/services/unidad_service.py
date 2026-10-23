from sqlalchemy import select
from sqlalchemy.orm import Session

from app.exceptions.negocio import (
    UnidadDuplicadaException,
    UnidadEnUsoException,
    UnidadNotFoundException,
)
from app.models.trabajo import Trabajo
from app.models.unidad import Unidad
from app.schemas.unidad import UnidadCreate, UnidadOut, UnidadUpdate
from app.services.comun import paginar
from app.utils.pagination import PaginationParams


def _get_unidad_or_raise(db: Session, id_unidad: int) -> Unidad:
    unidad = db.get(Unidad, id_unidad)
    if unidad is None:
        raise UnidadNotFoundException()
    return unidad


def _validar_nombre_libre(db: Session, nombre: str, excepto_id: int | None = None) -> None:
    q = select(Unidad.id).where(Unidad.nombre == nombre)
    if excepto_id is not None:
        q = q.where(Unidad.id != excepto_id)
    if db.scalar(q):
        raise UnidadDuplicadaException(nombre)


def listar(db: Session, pagination: PaginationParams, estado: str | None) -> dict:
    q = select(Unidad).order_by(Unidad.equivalencia, Unidad.nombre)
    if estado:
        q = q.where(Unidad.estado == estado)
    return paginar(db, q, pagination, UnidadOut.model_validate)


def obtener(db: Session, id_unidad: int) -> UnidadOut:
    return UnidadOut.model_validate(_get_unidad_or_raise(db, id_unidad))


def crear(db: Session, body: UnidadCreate) -> UnidadOut:
    _validar_nombre_libre(db, body.nombre)
    unidad = Unidad(**body.model_dump())
    db.add(unidad)
    db.commit()
    db.refresh(unidad)
    return UnidadOut.model_validate(unidad)


def actualizar(db: Session, id_unidad: int, body: UnidadUpdate) -> UnidadOut:
    unidad = _get_unidad_or_raise(db, id_unidad)
    _validar_nombre_libre(db, body.nombre, excepto_id=id_unidad)
    # Cambiar la equivalencia alteraria lo que se debe de jornadas ya registradas.
    if body.equivalencia != unidad.equivalencia and db.scalar(
        select(Trabajo.id).where(Trabajo.id_unidad == id_unidad).limit(1)
    ):
        raise UnidadEnUsoException()
    unidad.nombre = body.nombre
    unidad.equivalencia = body.equivalencia
    db.commit()
    db.refresh(unidad)
    return UnidadOut.model_validate(unidad)


def cambiar_estado(db: Session, id_unidad: int, estado: str) -> UnidadOut:
    unidad = _get_unidad_or_raise(db, id_unidad)
    unidad.estado = estado
    db.commit()
    db.refresh(unidad)
    return UnidadOut.model_validate(unidad)

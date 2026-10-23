from sqlalchemy import select
from sqlalchemy.orm import Session

from app.exceptions.negocio import TrabajadorDuplicadoException, TrabajadorNotFoundException
from app.models.trabajador import Trabajador
from app.schemas.trabajador import TrabajadorCreate, TrabajadorOut, TrabajadorUpdate
from app.services.comun import filtro_texto, paginar
from app.utils.pagination import PaginationParams


def _get_trabajador_or_raise(db: Session, id_trabajador: int) -> Trabajador:
    trabajador = db.get(Trabajador, id_trabajador)
    if trabajador is None:
        raise TrabajadorNotFoundException()
    return trabajador


def _validar_dni_libre(db: Session, dni: str, excepto_id: int | None = None) -> None:
    q = select(Trabajador.id).where(Trabajador.dni == dni)
    if excepto_id is not None:
        q = q.where(Trabajador.id != excepto_id)
    if db.scalar(q):
        raise TrabajadorDuplicadoException(dni)


def listar(db: Session, pagination: PaginationParams, search: str | None, estado: str | None) -> dict:
    q = select(Trabajador).order_by(Trabajador.nombre, Trabajador.apellido)
    condicion = filtro_texto(search, Trabajador.nombre, Trabajador.apellido, Trabajador.dni)
    if condicion is not None:
        q = q.where(condicion)
    if estado:
        q = q.where(Trabajador.estado == estado)
    return paginar(db, q, pagination, TrabajadorOut.model_validate)


def obtener(db: Session, id_trabajador: int) -> TrabajadorOut:
    return TrabajadorOut.model_validate(_get_trabajador_or_raise(db, id_trabajador))


def crear(db: Session, body: TrabajadorCreate) -> TrabajadorOut:
    _validar_dni_libre(db, body.dni)
    trabajador = Trabajador(**body.model_dump())
    db.add(trabajador)
    db.commit()
    db.refresh(trabajador)
    return TrabajadorOut.model_validate(trabajador)


def actualizar(db: Session, id_trabajador: int, body: TrabajadorUpdate) -> TrabajadorOut:
    trabajador = _get_trabajador_or_raise(db, id_trabajador)
    _validar_dni_libre(db, body.dni, excepto_id=id_trabajador)
    for campo, valor in body.model_dump().items():
        setattr(trabajador, campo, valor)
    db.commit()
    db.refresh(trabajador)
    return TrabajadorOut.model_validate(trabajador)


def cambiar_estado(db: Session, id_trabajador: int, estado: str) -> TrabajadorOut:
    """Un trabajador inactivo deja de salir en la jornada del día; lo que se le debe sigue pagándose."""
    trabajador = _get_trabajador_or_raise(db, id_trabajador)
    trabajador.estado = estado
    db.commit()
    db.refresh(trabajador)
    return TrabajadorOut.model_validate(trabajador)

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.exceptions.negocio import (
    ClienteConTrabajosActivosException,
    ClienteDuplicadoException,
    ClienteNotFoundException,
)
from app.models.cliente import Cliente
from app.models.trabajo import Trabajo
from app.schemas.cliente import ClienteCreate, ClienteOut, ClienteUpdate
from app.services.comun import filtro_texto, paginar
from app.utils.pagination import PaginationParams


def _get_cliente_or_raise(db: Session, id_cliente: int) -> Cliente:
    cliente = db.get(Cliente, id_cliente)
    if cliente is None:
        raise ClienteNotFoundException()
    return cliente


def _validar_documento_libre(db: Session, numero: str, excepto_id: int | None = None) -> None:
    q = select(Cliente.id).where(Cliente.numero_documento == numero)
    if excepto_id is not None:
        q = q.where(Cliente.id != excepto_id)
    if db.scalar(q):
        raise ClienteDuplicadoException(numero)


def listar(db: Session, pagination: PaginationParams, search: str | None, estado: str | None) -> dict:
    q = select(Cliente).order_by(Cliente.razon_social)
    condicion = filtro_texto(search, Cliente.razon_social, Cliente.numero_documento)
    if condicion is not None:
        q = q.where(condicion)
    if estado:
        q = q.where(Cliente.estado == estado)
    return paginar(db, q, pagination, ClienteOut.model_validate)


def obtener(db: Session, id_cliente: int) -> ClienteOut:
    return ClienteOut.model_validate(_get_cliente_or_raise(db, id_cliente))


def crear(db: Session, body: ClienteCreate) -> ClienteOut:
    _validar_documento_libre(db, body.numero_documento)
    cliente = Cliente(**body.model_dump())
    db.add(cliente)
    db.commit()
    db.refresh(cliente)
    return ClienteOut.model_validate(cliente)


def actualizar(db: Session, id_cliente: int, body: ClienteUpdate) -> ClienteOut:
    cliente = _get_cliente_or_raise(db, id_cliente)
    _validar_documento_libre(db, body.numero_documento, excepto_id=id_cliente)
    for campo, valor in body.model_dump().items():
        setattr(cliente, campo, valor)
    db.commit()
    db.refresh(cliente)
    return ClienteOut.model_validate(cliente)


def cambiar_estado(db: Session, id_cliente: int, estado: str) -> ClienteOut:
    cliente = _get_cliente_or_raise(db, id_cliente)
    if estado == "INACTIVO" and db.scalar(
        select(Trabajo.id).where(Trabajo.id_cliente == id_cliente, Trabajo.estado == "ACTIVO").limit(1)
    ):
        raise ClienteConTrabajosActivosException()
    cliente.estado = estado
    db.commit()
    db.refresh(cliente)
    return ClienteOut.model_validate(cliente)

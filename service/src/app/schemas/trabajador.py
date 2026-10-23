from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.comun import Dni, Email, Telefono, Texto


class TrabajadorBase(BaseModel):
    nombre: Texto(100)
    apellido: Texto(100)
    dni: Dni
    telefono: Telefono = None
    email: Email = None


class TrabajadorCreate(TrabajadorBase):
    pass


class TrabajadorUpdate(TrabajadorBase):
    pass


class TrabajadorEstadoUpdate(BaseModel):
    estado: Literal["ACTIVO", "INACTIVO"]


class TrabajadorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    apellido: str
    dni: str
    telefono: str | None
    email: str | None
    estado: str
    fecha_registro: datetime

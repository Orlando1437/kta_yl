from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator

from app.schemas.auth import validar_password_nueva
from app.schemas.comun import Email, Telefono, Texto

Rol = Literal["ADMINISTRADOR", "ENCARGADO"]


class UsuarioBase(BaseModel):
    nombre: Texto(100)
    apellido: Texto(100)
    telefono: Telefono = None
    email: Email = None
    rol: Rol


class UsuarioCreate(UsuarioBase):
    usuario: Texto(50)
    password: str

    @field_validator("usuario")
    @classmethod
    def _usuario(cls, valor: str) -> str:
        if " " in valor:
            raise ValueError("El usuario no puede tener espacios.")
        return valor.lower()

    @field_validator("password")
    @classmethod
    def _password(cls, valor: str) -> str:
        return validar_password_nueva(valor)


class UsuarioUpdate(UsuarioBase):
    pass


class UsuarioEstadoUpdate(BaseModel):
    estado: Literal["ACTIVO", "INACTIVO"]


class UsuarioPasswordReset(BaseModel):
    password_nueva: str

    @field_validator("password_nueva")
    @classmethod
    def _password(cls, valor: str) -> str:
        return validar_password_nueva(valor)


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    usuario: str
    nombre: str
    apellido: str
    telefono: str | None
    email: str | None
    rol: str
    estado: str
    ultimo_acceso: datetime | None
    bloqueado_hasta: datetime | None
    fecha_registro: datetime

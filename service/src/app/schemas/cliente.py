from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator

from app.schemas.comun import Email, Telefono, Texto, TextoOpcional


class ClienteBase(BaseModel):
    razon_social: Texto(200)
    tipo_documento: Literal["RUC", "DNI"]
    numero_documento: Texto(11)
    telefono: Telefono = None
    email: Email = None
    descripcion: TextoOpcional = None

    @model_validator(mode="after")
    def _documento(self):
        digitos = {"RUC": 11, "DNI": 8}[self.tipo_documento]
        if not (self.numero_documento.isdigit() and len(self.numero_documento) == digitos):
            raise ValueError(f"El {self.tipo_documento} debe tener {digitos} dígitos.")
        return self


class ClienteCreate(ClienteBase):
    pass


class ClienteUpdate(ClienteBase):
    pass


class ClienteEstadoUpdate(BaseModel):
    estado: Literal["ACTIVO", "INACTIVO"]


class ClienteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    razon_social: str
    tipo_documento: str
    numero_documento: str
    telefono: str | None
    email: str | None
    descripcion: str | None
    estado: str
    fecha_registro: datetime

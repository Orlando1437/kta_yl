from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.comun import Monto, MontoPositivo, Texto, TextoOpcional


class TrabajoBase(BaseModel):
    id_cliente: int
    nombre: Texto(200) = Field(examples=["Armado de cajas"])
    id_unidad: int
    cantidad: MontoPositivo = Field(description="En la unidad del trabajo")
    precio: Monto = Field(description="Lo que paga el cliente por unidad")
    descripcion: TextoOpcional = None


class TrabajoCreate(TrabajoBase):
    pass


class TrabajoUpdate(TrabajoBase):
    pass


class TrabajoEstadoUpdate(BaseModel):
    estado: Literal["ACTIVO", "INACTIVO"]


class TrabajoOut(BaseModel):
    id: int
    id_cliente: int
    cliente: str
    nombre: str
    id_unidad: int
    unidad: str
    equivalencia: int
    cantidad: Decimal
    precio: Decimal
    total: Decimal = Field(description="cantidad x precio")
    piezas_registradas: int = Field(description="Suma de piezas de las jornadas no anuladas")
    avance: Decimal = Field(description="piezas_registradas / equivalencia, en la unidad del trabajo")
    porcentaje_avance: Decimal
    descripcion: str | None
    estado: str
    fecha_registro: datetime

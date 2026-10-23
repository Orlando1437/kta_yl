from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class PagoCreate(BaseModel):
    fecha_inicio: date
    fecha_fin: date
    excluir_trabajos: list[int] = Field(
        default_factory=list, description="Trabajos que se quitan de este pago (quedan pendientes)"
    )

    @model_validator(mode="after")
    def _rango(self):
        if self.fecha_fin < self.fecha_inicio:
            raise ValueError("La fecha final no puede ser anterior a la inicial.")
        return self


class PagoEstadoUpdate(BaseModel):
    estado: Literal["ANULADO"]


class LineaTrabajo(BaseModel):
    """Lo de un trabajador dentro de un trabajo."""

    id_trabajo_trabajador: int
    id_trabajador: int
    trabajador: str
    piezas: int
    cantidad_en_unidad: Decimal
    precio: Decimal
    monto: Decimal
    jornadas: int


class TrabajoPago(BaseModel):
    id_trabajo: int
    trabajo: str
    cliente: str
    unidad: str
    equivalencia: int
    incluido: bool
    piezas: int
    monto: Decimal
    trabajadores: list[LineaTrabajo]


class LineaTrabajador(BaseModel):
    """Lo de un trabajo dentro de lo que se le paga a un trabajador."""

    id_trabajo_trabajador: int
    id_trabajo: int
    trabajo: str
    unidad: str
    piezas: int
    cantidad_en_unidad: Decimal
    precio: Decimal
    monto: Decimal


class TrabajadorPago(BaseModel):
    id_trabajador: int
    trabajador: str
    monto: Decimal
    trabajos: list[LineaTrabajador]


class PagoCalculoOut(BaseModel):
    fecha_inicio: date
    fecha_fin: date
    trabajos: list[TrabajoPago] = Field(description="Todos los trabajos con jornadas pendientes en el rango")
    trabajadores: list[TrabajadorPago] = Field(description="Solo lo incluido, total por trabajador")
    jornadas: int
    monto_total: Decimal


class PagoOut(BaseModel):
    id: int
    fecha_inicio: date
    fecha_fin: date
    monto_total: Decimal
    estado: str
    trabajadores: int
    registrado_por: str | None
    fecha_registro: datetime


class PagoDetalleOut(PagoOut):
    detalle: list[TrabajadorPago]

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator


# --- Planilla del dia ----------------------------------------------------------------------


class JornadaDiaRegistro(BaseModel):
    id_trabajo_trabajador: int
    piezas: int | None = Field(
        None, ge=0, description="Piezas hechas ese día. 0 o vacío: no trabajó (anula si había algo)."
    )


class JornadaDiaUpdate(BaseModel):
    fecha: date
    registros: list[JornadaDiaRegistro] = Field(min_length=1)

    @field_validator("registros")
    @classmethod
    def _sin_repetidos(cls, registros: list[JornadaDiaRegistro]):
        ids = [r.id_trabajo_trabajador for r in registros]
        if len(ids) != len(set(ids)):
            raise ValueError("Hay trabajadores repetidos en la planilla.")
        return registros


class JornadaDelDia(BaseModel):
    id: int
    piezas: int
    estado: str


class PlanillaTrabajador(BaseModel):
    id_trabajo_trabajador: int
    id_trabajador: int
    trabajador: str
    precio_trabajador: Decimal
    jornada: JornadaDelDia | None


class PlanillaTrabajo(BaseModel):
    id_trabajo: int
    trabajo: str
    cliente: str
    unidad: str
    equivalencia: int
    trabajadores: list[PlanillaTrabajador]


class PlanillaOut(BaseModel):
    fecha: date
    trabajos: list[PlanillaTrabajo]


class GuardadoDiaOut(BaseModel):
    fecha: date
    creadas: int
    actualizadas: int
    anuladas: int
    sin_cambios: int


# --- Consulta de jornadas ------------------------------------------------------------------


class JornadaEstadoUpdate(BaseModel):
    estado: Literal["ANULADA"]


class JornadaOut(BaseModel):
    id: int
    fecha: date
    id_trabajo_trabajador: int
    id_trabajo: int
    trabajo: str
    id_trabajador: int
    trabajador: str
    piezas: int
    unidad: str
    cantidad_en_unidad: Decimal = Field(description="piezas / equivalencia")
    precio_trabajador: Decimal
    monto: Decimal = Field(description="Lo que vale la jornada al precio actual (o el pagado)")
    estado: str
    id_pago: int | None
    fecha_registro: datetime

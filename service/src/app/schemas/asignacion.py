from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.comun import Monto


class AsignacionCreate(BaseModel):
    id_trabajador: int
    precio_trabajador: Monto = Field(description="Pago por unidad del trabajo (ej. 200 por millar)")


class AsignacionUpdate(BaseModel):
    precio_trabajador: Monto


class AsignacionEstadoUpdate(BaseModel):
    # PAGADO no se pone a mano: lo marca el sistema.
    estado: Literal["PENDIENTE", "ANULADO"]


class AsignacionOut(BaseModel):
    id: int
    id_trabajo: int
    id_trabajador: int
    trabajador: str
    dni: str
    precio_trabajador: Decimal
    estado: str
    piezas_total: int = Field(description="Piezas de todas sus jornadas no anuladas")
    piezas_pendientes: int = Field(description="Piezas aún no pagadas")
    monto_pendiente: Decimal = Field(description="Lo que se le debe en este trabajo")

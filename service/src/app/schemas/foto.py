from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class FotoEstadoUpdate(BaseModel):
    estado: Literal["ANULADO"]


class FotoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    id_trabajo: int
    url: str
    nombre_archivo: str
    fecha_registro: datetime

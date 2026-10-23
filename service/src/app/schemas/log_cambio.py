from datetime import datetime

from pydantic import BaseModel


class LogCambioOut(BaseModel):
    id: int
    fecha: datetime
    id_usuario: int
    usuario: str
    tabla: str
    id_registro: int
    accion: str
    cambios: dict

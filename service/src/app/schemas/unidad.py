from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.comun import Texto


class UnidadCreate(BaseModel):
    nombre: Texto(30) = Field(examples=["CIENTO"])
    equivalencia: int = Field(gt=0, description="Piezas que representa (MILLAR = 1000)")

    @field_validator("nombre")
    @classmethod
    def _mayusculas(cls, valor: str) -> str:
        return valor.upper()


class UnidadUpdate(UnidadCreate):
    pass


class UnidadEstadoUpdate(BaseModel):
    estado: Literal["ACTIVO", "INACTIVO"]


class UnidadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    equivalencia: int
    estado: str

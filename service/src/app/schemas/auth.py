from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.security import MAX_PASSWORD_BYTES

PASSWORD_MIN = 8


def validar_password_nueva(valor: str) -> str:
    if len(valor) < PASSWORD_MIN:
        raise ValueError(f"La contraseña debe tener al menos {PASSWORD_MIN} caracteres.")
    if len(valor.encode()) > MAX_PASSWORD_BYTES:
        raise ValueError("La contraseña es demasiado larga.")
    if valor.strip() != valor:
        raise ValueError("La contraseña no puede empezar ni terminar con espacios.")
    return valor


class LoginRequest(BaseModel):
    usuario: str = Field(min_length=1, max_length=50, examples=["orlando.solis"])
    password: str = Field(min_length=1, max_length=200)


class UsuarioSesionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    usuario: str
    nombre: str
    apellido: str
    rol: str


class LoginOut(BaseModel):
    token: str
    token_type: str = "Bearer"
    expires_in: int = Field(description="Segundos hasta que vence el token")
    expires_at: datetime
    usuario: UsuarioSesionOut


class PasswordUpdate(BaseModel):
    password_actual: str = Field(min_length=1, max_length=200)
    password_nueva: str

    @field_validator("password_nueva")
    @classmethod
    def _password_nueva(cls, valor: str) -> str:
        return validar_password_nueva(valor)

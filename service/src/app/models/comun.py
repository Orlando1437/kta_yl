"""Piezas comunes de los modelos. La explicación de cada tabla está en docs/modelo-datos.md."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column

Dinero = Numeric(12, 2)

# Valores permitidos de rol y estado
ROLES = ("ADMINISTRADOR", "ENCARGADO")
ESTADOS_ACTIVO = ("ACTIVO", "INACTIVO")
ESTADOS_FOTO = ("ACTIVO", "ANULADO")
ESTADOS_ASIGNACION = ("PENDIENTE", "PAGADO", "ANULADO")
ESTADOS_JORNADA = ("PENDIENTE", "PAGADA", "ANULADA")
ESTADOS_PAGO = ("CONFIRMADO", "ANULADO")
TIPOS_DOCUMENTO = ("RUC", "DNI")


def en(columna: str, valores: tuple[str, ...]) -> str:
    """Texto de un CHECK "columna IN (...)"."""
    lista = ", ".join(f"'{v}'" for v in valores)
    return f"{columna} IN ({lista})"


class Registro:
    """Quién y cuándo creó el registro (lo llena la auditoría de core/database.py)."""

    usuario_registro: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    fecha_registro: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Auditoria(Registro):
    """Quién y cuándo creó y cambió por última vez el registro."""

    usuario_actualizacion: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))
    fecha_actualizacion: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

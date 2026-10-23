from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class LogCambio(Base):
    """Historial de cambios: quien creo, edito o cambio el estado de que registro.

    Lo llena solo el evento after_flush de core/database.py. Solo lo consulta el administrador.
    """

    __tablename__ = "log_cambios"
    __table_args__ = (Index("ix_log_cambios_tabla_registro", "tabla", "id_registro"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    tabla: Mapped[str] = mapped_column(String(50))
    id_registro: Mapped[int] = mapped_column(Integer)
    # CREACION / EDICION / CAMBIO_ESTADO
    accion: Mapped[str] = mapped_column(String(20))
    # {"campo": {"antes": ..., "despues": ...}}
    cambios: Mapped[dict] = mapped_column(JSONB)

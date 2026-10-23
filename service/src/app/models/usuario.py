from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.comun import ESTADOS_ACTIVO, ROLES, Auditoria, en


class Usuario(Auditoria, Base):
    __tablename__ = "usuarios"
    __table_args__ = (
        CheckConstraint(en("rol", ROLES), name="rol"),
        CheckConstraint(en("estado", ESTADOS_ACTIVO), name="estado"),
        CheckConstraint("intentos_fallidos >= 0", name="intentos_fallidos"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario: Mapped[str] = mapped_column(String(50), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    nombre: Mapped[str] = mapped_column(String(100))
    apellido: Mapped[str] = mapped_column(String(100))
    telefono: Mapped[str | None] = mapped_column(String(20))
    email: Mapped[str | None] = mapped_column(String(150))
    rol: Mapped[str] = mapped_column(String(20))
    estado: Mapped[str] = mapped_column(String(20), default="ACTIVO", server_default="ACTIVO")
    ultimo_acceso: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Bloqueo por contrasena equivocada (LOGIN_MAX_INTENTOS / LOGIN_BLOQUEO_MINUTOS)
    intentos_fallidos: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    bloqueado_hasta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Nulo solo para el primer administrador, que lo crea el sistema.
    usuario_registro: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))

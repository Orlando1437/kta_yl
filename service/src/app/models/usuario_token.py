from datetime import datetime

from sqlalchemy import CHAR, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.usuario import Usuario


class UsuarioToken(Base):
    """Sesiones. Se guarda la huella SHA-256 del token, nunca el token."""

    __tablename__ = "usuario_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    token_hash: Mapped[str] = mapped_column(CHAR(64), unique=True)
    fecha_expiracion: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # Se llena al cerrar sesion, cambiar contrasena o desactivar al usuario.
    fecha_revocacion: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ip: Mapped[str | None] = mapped_column(String(45))
    user_agent: Mapped[str | None] = mapped_column(String(300))
    fecha_registro: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    usuario: Mapped[Usuario] = relationship(lazy="joined")

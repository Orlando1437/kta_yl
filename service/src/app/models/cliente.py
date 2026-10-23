from sqlalchemy import CheckConstraint, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.comun import ESTADOS_ACTIVO, TIPOS_DOCUMENTO, Auditoria, en


class Cliente(Auditoria, Base):
    __tablename__ = "clientes"
    __table_args__ = (
        CheckConstraint(en("tipo_documento", TIPOS_DOCUMENTO), name="tipo_documento"),
        CheckConstraint(
            "(tipo_documento = 'RUC' AND numero_documento ~ '^[0-9]{11}$') OR "
            "(tipo_documento = 'DNI' AND numero_documento ~ '^[0-9]{8}$')",
            name="numero_documento",
        ),
        CheckConstraint(en("estado", ESTADOS_ACTIVO), name="estado"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    razon_social: Mapped[str] = mapped_column(String(200))
    tipo_documento: Mapped[str] = mapped_column(String(3))
    numero_documento: Mapped[str] = mapped_column(String(11), unique=True)
    telefono: Mapped[str | None] = mapped_column(String(20))
    email: Mapped[str | None] = mapped_column(String(150))
    descripcion: Mapped[str | None] = mapped_column(Text)
    estado: Mapped[str] = mapped_column(String(20), default="ACTIVO", server_default="ACTIVO")

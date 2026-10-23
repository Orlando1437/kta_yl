from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.comun import ESTADOS_ACTIVO, Auditoria, en


class Trabajador(Auditoria, Base):
    __tablename__ = "trabajadores"
    __table_args__ = (
        CheckConstraint("dni ~ '^[0-9]{8}$'", name="dni"),
        CheckConstraint(en("estado", ESTADOS_ACTIVO), name="estado"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    apellido: Mapped[str] = mapped_column(String(100))
    dni: Mapped[str] = mapped_column(String(8), unique=True)
    telefono: Mapped[str | None] = mapped_column(String(20))
    email: Mapped[str | None] = mapped_column(String(150))
    estado: Mapped[str] = mapped_column(String(20), default="ACTIVO", server_default="ACTIVO")

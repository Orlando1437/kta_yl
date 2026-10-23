from sqlalchemy import CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.comun import ESTADOS_ACTIVO, Auditoria, en


class Unidad(Auditoria, Base):
    """Unidad de medida de los trabajos y cuantas piezas representa (UNIDAD = 1, MILLAR = 1000)."""

    __tablename__ = "unidades"
    __table_args__ = (
        CheckConstraint("equivalencia > 0", name="equivalencia"),
        CheckConstraint(en("estado", ESTADOS_ACTIVO), name="estado"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(30), unique=True)
    equivalencia: Mapped[int] = mapped_column(Integer)
    estado: Mapped[str] = mapped_column(String(20), default="ACTIVO", server_default="ACTIVO")
    # Nulo en las unidades que crea la migracion inicial.
    usuario_registro: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))

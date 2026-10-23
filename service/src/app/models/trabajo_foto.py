from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.comun import ESTADOS_FOTO, Auditoria, en


class TrabajoFoto(Auditoria, Base):
    __tablename__ = "trabajo_fotos"
    __table_args__ = (CheckConstraint(en("estado", ESTADOS_FOTO), name="estado"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    id_trabajo: Mapped[int] = mapped_column(ForeignKey("trabajos.id"), index=True)
    url: Mapped[str] = mapped_column(String(500))
    nombre_archivo: Mapped[str] = mapped_column(String(255))
    estado: Mapped[str] = mapped_column(String(20), default="ACTIVO", server_default="ACTIVO")

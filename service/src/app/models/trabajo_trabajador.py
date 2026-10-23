from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.comun import ESTADOS_ASIGNACION, Auditoria, Dinero, en


class TrabajoTrabajador(Auditoria, Base):
    """Asignación de un trabajador a un trabajo, con lo que se le paga por unidad del trabajo.

    PENDIENTE: sigue en el trabajo (aparece en la jornada del día).
    PAGADO: el trabajo paso a INACTIVO y todas sus jornadas estan pagadas (lo marca el backend).
    """

    __tablename__ = "trabajo_trabajador"
    __table_args__ = (
        UniqueConstraint("id_trabajo", "id_trabajador"),
        CheckConstraint("precio_trabajador >= 0", name="precio_trabajador"),
        CheckConstraint(en("estado", ESTADOS_ASIGNACION), name="estado"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    id_trabajo: Mapped[int] = mapped_column(ForeignKey("trabajos.id"))
    id_trabajador: Mapped[int] = mapped_column(ForeignKey("trabajadores.id"), index=True)
    # Pago por unidad del trabajo (ej. 200 por millar).
    precio_trabajador: Mapped[Decimal] = mapped_column(Dinero)
    estado: Mapped[str] = mapped_column(
        String(20), default="PENDIENTE", server_default="PENDIENTE"
    )

from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.comun import ESTADOS_PAGO, Auditoria, Dinero, en


class Pago(Auditoria, Base):
    __tablename__ = "pagos"
    __table_args__ = (
        CheckConstraint("fecha_fin >= fecha_inicio", name="rango_fechas"),
        CheckConstraint("monto_total >= 0", name="monto_total"),
        CheckConstraint(en("estado", ESTADOS_PAGO), name="estado"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    fecha_inicio: Mapped[date] = mapped_column(Date)
    fecha_fin: Mapped[date] = mapped_column(Date)
    monto_total: Mapped[Decimal] = mapped_column(Dinero)
    estado: Mapped[str] = mapped_column(
        String(20), default="CONFIRMADO", server_default="CONFIRMADO"
    )

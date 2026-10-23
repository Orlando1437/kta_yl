from datetime import date

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.comun import ESTADOS_JORNADA, Auditoria, en


class Jornada(Auditoria, Base):
    __tablename__ = "jornadas"
    __table_args__ = (
        CheckConstraint("piezas > 0", name="piezas"),
        CheckConstraint(en("estado", ESTADOS_JORNADA), name="estado"),
        # PAGADA si y solo si tiene pago.
        CheckConstraint(
            "(estado = 'PAGADA') = (id_pago IS NOT NULL)", name="pagada_con_pago"
        ),
        # Una sola jornada por asignacion y dia (sin contar las anuladas).
        Index(
            "uq_jornadas_asignacion_fecha",
            "id_trabajo_trabajador",
            "fecha",
            unique=True,
            postgresql_where=text("estado <> 'ANULADA'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    id_trabajo_trabajador: Mapped[int] = mapped_column(ForeignKey("trabajo_trabajador.id"))
    fecha: Mapped[date] = mapped_column(Date, index=True)
    # Lo que hizo ese dia, en piezas contadas (ej. 1500 cajas).
    piezas: Mapped[int] = mapped_column(Integer)
    estado: Mapped[str] = mapped_column(
        String(20), default="PENDIENTE", server_default="PENDIENTE"
    )
    id_pago: Mapped[int | None] = mapped_column(ForeignKey("pagos.id"), index=True)

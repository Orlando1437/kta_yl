from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.comun import Dinero, Registro


class PagoDetalle(Registro, Base):
    """Lo que le toco a cada trabajador por cada trabajo dentro de un pago. No se edita."""

    __tablename__ = "pago_detalle"
    __table_args__ = (
        UniqueConstraint("id_pago", "id_trabajo_trabajador"),
        CheckConstraint("piezas_total > 0", name="piezas_total"),
        CheckConstraint("equivalencia > 0", name="equivalencia"),
        CheckConstraint("precio >= 0", name="precio"),
        CheckConstraint(
            "monto = ROUND(piezas_total::numeric * precio / equivalencia, 2)", name="monto"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    id_pago: Mapped[int] = mapped_column(ForeignKey("pagos.id"))
    id_trabajo_trabajador: Mapped[int] = mapped_column(
        ForeignKey("trabajo_trabajador.id"), index=True
    )
    # Suma de las piezas de sus jornadas en el pago.
    piezas_total: Mapped[int] = mapped_column(Integer)
    # Al momento de pagar: piezas por unidad del trabajo y precio_trabajador.
    equivalencia: Mapped[int] = mapped_column(Integer)
    precio: Mapped[Decimal] = mapped_column(Dinero)
    # piezas_total / equivalencia x precio
    monto: Mapped[Decimal] = mapped_column(Dinero)

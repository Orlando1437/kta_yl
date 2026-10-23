from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.comun import ESTADOS_ACTIVO, Auditoria, Dinero, en


class Trabajo(Auditoria, Base):
    __tablename__ = "trabajos"
    __table_args__ = (
        CheckConstraint("cantidad > 0", name="cantidad"),
        CheckConstraint("precio >= 0", name="precio"),
        CheckConstraint(en("estado", ESTADOS_ACTIVO), name="estado"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    id_cliente: Mapped[int] = mapped_column(ForeignKey("clientes.id"), index=True)
    nombre: Mapped[str] = mapped_column(String(200))
    id_unidad: Mapped[int] = mapped_column(ForeignKey("unidades.id"))
    # Cantidad pedida, en la unidad del trabajo (ej. 50 millares).
    cantidad: Mapped[Decimal] = mapped_column(Dinero)
    # Precio por unidad que paga el cliente (ej. 250 por millar).
    precio: Mapped[Decimal] = mapped_column(Dinero)
    descripcion: Mapped[str | None] = mapped_column(Text)
    estado: Mapped[str] = mapped_column(String(20), default="ACTIVO", server_default="ACTIVO")

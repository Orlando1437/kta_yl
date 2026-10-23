from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated

from pydantic import AfterValidator, Field, StringConstraints


def _dos_decimales(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# Montos y cantidades con 2 decimales (asi se guardan en la base: numeric(12,2)).
Monto = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2), AfterValidator(_dos_decimales)]
MontoPositivo = Annotated[
    Decimal, Field(gt=0, max_digits=12, decimal_places=2), AfterValidator(_dos_decimales)
]


def Texto(max_length: int):
    """Texto obligatorio, sin espacios sobrantes."""
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=max_length)]


TextoOpcional = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] | None
Telefono = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[0-9+ ]{6,20}$")] | None
Email = (
    Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, max_length=150, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
        ),
    ]
    | None
)
Dni = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[0-9]{8}$")]

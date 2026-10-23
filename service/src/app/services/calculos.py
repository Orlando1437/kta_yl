"""Calculos de dinero. Deben coincidir con el CHECK ck_pago_detalle_monto de la base."""

from decimal import ROUND_HALF_UP, Decimal

CENTIMO = Decimal("0.01")


def redondear(valor: Decimal) -> Decimal:
    # Igual que ROUND(x, 2) de PostgreSQL para numeric: la mitad se aleja del cero.
    return valor.quantize(CENTIMO, rounding=ROUND_HALF_UP)


def monto(piezas: int, precio: Decimal, equivalencia: int) -> Decimal:
    """Ej.: 1500 piezas a S/ 200 el millar (1000) = 300.00."""
    return redondear(Decimal(piezas) * Decimal(precio) / Decimal(equivalencia))


def en_unidad(piezas: int, equivalencia: int) -> Decimal:
    """Piezas expresadas en la unidad del trabajo (1500 piezas = 1.50 millares)."""
    return redondear(Decimal(piezas) / Decimal(equivalencia))

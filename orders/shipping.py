
from decimal import Decimal


FREE_SHIPPING_THRESHOLD = Decimal("2000.00")

STANDARD_SHIPPING_CHARGE = Decimal("80.00")


def calculate_shipping_charge(subtotal):

    subtotal = Decimal(str(subtotal))

    if subtotal >= FREE_SHIPPING_THRESHOLD:
        return Decimal("0.00")

    return STANDARD_SHIPPING_CHARGE

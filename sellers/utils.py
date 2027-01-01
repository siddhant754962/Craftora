
from decimal import Decimal, ROUND_HALF_UP


def calculate_seller_commission(seller, sale_amount):

    sale_amount = Decimal(str(sale_amount))

    commission_rate = Decimal(
        str(seller.commission_rate)
    )

    commission_amount = (
        sale_amount * commission_rate / Decimal("100")
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    seller_earning = (
        sale_amount - commission_amount
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    return {
        "sale_amount": sale_amount,
        "commission_rate": commission_rate,
        "commission_amount": commission_amount,
        "seller_earning": seller_earning,
    }

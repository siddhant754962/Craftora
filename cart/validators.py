from rest_framework.exceptions import ValidationError


def validate_product_availability(product):
    seller = getattr(product.artist, "seller_profile", None)

    if product.status != "PUBLISHED":
        raise ValidationError("Product is not available.")

    if not seller or seller.status != "APPROVED" or not seller.is_active:
        raise ValidationError("Seller is not currently active.")

    if product.stock < 1:
        raise ValidationError("Product is out of stock.")

    return True


def validate_cart_quantity(product, quantity):
    validate_product_availability(product)

    if quantity < 1:
        raise ValidationError("Quantity must be at least 1.")

    if quantity > product.stock:
        raise ValidationError("Requested quantity exceeds available stock.")

    return True
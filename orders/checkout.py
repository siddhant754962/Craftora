
from decimal import Decimal

from django.db import transaction

from rest_framework.exceptions import ValidationError

from accounts.models import Address
from cart.models import Cart, CartItem
from products.models import Product

from .models import Order, OrderItem
from .services import create_seller_fulfillments
from .shipping import calculate_shipping_charge

from notifications.services import create_notification


@transaction.atomic
def create_order_from_cart(
    user,
    address,
    notes="",
    payment_method=Order.PaymentMethod.RAZORPAY
):
    """
    Convert customer's cart into an order.

    Supports:
    - Razorpay Online Payment
    - Cash on Delivery (COD)

    Creates:
    - Parent Order
    - Order Items
    - Seller-wise Fulfillments
    - Customer order notification

    Payment status remains PENDING until verified payment
    or confirmed COD cash collection.
    """

    # =========================================
    # 1. VALIDATE DELIVERY ADDRESS
    # =========================================

    if not isinstance(address, Address):
        raise ValidationError("Invalid delivery address.")

    if address.user_id != user.id:
        raise ValidationError(
            "This delivery address does not belong to you."
        )

    # =========================================
    # 2. VALIDATE PAYMENT METHOD
    # =========================================

    valid_payment_methods = [
        Order.PaymentMethod.RAZORPAY,
        Order.PaymentMethod.COD,
    ]

    if payment_method not in valid_payment_methods:
        raise ValidationError("Invalid payment method.")

    # =========================================
    # 3. LOCK CUSTOMER CART
    # =========================================

    try:
        cart = (
            Cart.objects
            .select_for_update()
            .get(user=user)
        )

    except Cart.DoesNotExist:
        raise ValidationError("Your cart is empty.")

    # =========================================
    # 4. GET CART ITEMS
    # =========================================

    cart_items = list(
        CartItem.objects
        .filter(cart=cart)
        .order_by("product_id")
    )

    if not cart_items:
        raise ValidationError("Your cart is empty.")

    subtotal = Decimal("0.00")

    order_items_data = []

    # =========================================
    # 5. VALIDATE PRODUCTS AND STOCK
    # =========================================

    for cart_item in cart_items:

        try:
            product = (
                Product.objects
                .select_related("artist__seller_profile")
                .select_for_update(of=("self",))
                .get(id=cart_item.product_id)
            )

        except Product.DoesNotExist:
            raise ValidationError(
                "A product in your cart no longer exists."
            )

        seller = getattr(
            product.artist,
            "seller_profile",
            None
        )

        if product.status != "PUBLISHED":
            raise ValidationError(
                f"{product.name} is no longer available."
            )

        if (
            not seller
            or seller.status != "APPROVED"
            or not seller.is_active
        ):
            raise ValidationError(
                f"Seller for {product.name} is not active."
            )

        if cart_item.quantity < 1:
            raise ValidationError(
                f"Invalid quantity for {product.name}."
            )

        if product.stock < cart_item.quantity:
            raise ValidationError(
                f"Insufficient stock for {product.name}."
            )

        # =====================================
        # 6. CALCULATE PRODUCT PRICE
        # =====================================

        unit_price = Decimal(str(product.price))

        quantity = cart_item.quantity

        line_total = unit_price * quantity

        subtotal += line_total

        image_url = (
            product.main_image.url
            if product.main_image
            else ""
        )

        order_items_data.append({
            "product": product,
            "artist": product.artist,
            "product_name": product.name,
            "product_image": image_url,
            "quantity": quantity,
            "unit_price": unit_price,
            "total_price": line_total,
        })

        # =====================================
        # 7. DEDUCT PRODUCT STOCK
        # =====================================

        product.stock -= quantity

        if product.stock == 0:
            product.status = "OUT_OF_STOCK"

        product.save(
            update_fields=[
                "stock",
                "status",
                "updated_at"
            ]
        )

    # =========================================
    # 8. VALIDATE SUBTOTAL
    # =========================================

    if subtotal <= Decimal("0.00"):
        raise ValidationError(
            "Order subtotal must be greater than zero."
        )

    # =========================================
    # 9. CALCULATE SHIPPING
    # =========================================

    shipping_charge = calculate_shipping_charge(subtotal)

    if shipping_charge < Decimal("0.00"):
        raise ValidationError("Invalid shipping charge.")

    total_amount = subtotal + shipping_charge

    # =========================================
    # 10. CREATE PARENT ORDER
    # =========================================

    order = Order.objects.create(

        customer=user,

        full_name=address.full_name,
        email=user.email,
        phone=address.phone,

        address=", ".join(
            part for part in [
                address.address_line_1,
                address.address_line_2,
                address.landmark,
            ]
            if part
        ),

        city=address.city,
        state=address.state,
        postal_code=address.postal_code,
        country=address.country,

        subtotal=subtotal,
        shipping_charge=shipping_charge,
        total_amount=total_amount,

        notes=notes,

        # Selected payment method
        payment_method=payment_method,

        # Never mark an order paid during checkout
        payment_status=Order.PaymentStatus.PENDING,
    )

    # =========================================
    # 11. CREATE ORDER ITEMS
    # =========================================

    OrderItem.objects.bulk_create([
        OrderItem(
            order=order,
            **item_data
        )
        for item_data in order_items_data
    ])

    # =========================================
    # 12. CREATE SELLER FULFILLMENTS
    # =========================================

    create_seller_fulfillments(order)

    # =========================================
    # 13. CLEAR CUSTOMER CART
    # =========================================

    cart.items.all().delete()

    # =========================================
    # 14. SEND CUSTOMER NOTIFICATION
    # =========================================

    transaction.on_commit(
        lambda: create_notification(
            recipient=user,
            notification_type="ORDER_PLACED",
            title="Order Placed Successfully!",
            message=(
                f"Your order {order.order_number} "
                "has been placed successfully."
            ),
            link=f"/orders/detail/{order.order_number}/"
        )
    )

    return order

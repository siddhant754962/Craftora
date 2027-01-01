
from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from products.models import Product

from .models import (
    Order,
    OrderItem,
    SellerOrder,
    OrderStatusHistory,
    SellerFulfillmentHistory,
)
from django.db import transaction
from .models import Order, OrderItem
from products.models import Product
from notifications.services import (
    notify_customer_fulfillment_update,
    notify_customer_order_cancelled,
)
# =====================================================
# 1. STATUS TRANSITIONS
# =====================================================

ORDER_STATUS_TRANSITIONS = {
    "PENDING": ["CONFIRMED", "CANCELLED"],
    "CONFIRMED": ["PROCESSING", "CANCELLED"],
    "PROCESSING": [
        "SHIPPED",
        "PARTIALLY_FULFILLED",
        "CANCELLED",
    ],
    "SHIPPED": [
        "DELIVERED",
        "PARTIALLY_FULFILLED",
    ],
    "PARTIALLY_FULFILLED": [
        "SHIPPED",
        "DELIVERED",
    ],
    "DELIVERED": [],
    "CANCELLED": [],
}


PAYMENT_STATUS_TRANSITIONS = {
    "PENDING": ["PAID", "FAILED"],
    "FAILED": ["PENDING"],
    "PAID": ["REFUNDED"],
    "REFUNDED": [],
}


SELLER_FULFILLMENT_TRANSITIONS = {
    "PENDING": ["CONFIRMED", "CANCELLED"],
    "CONFIRMED": ["PROCESSING", "CANCELLED"],
    "PROCESSING": ["SHIPPED", "CANCELLED"],
    "SHIPPED": ["DELIVERED"],
    "DELIVERED": [],
    "CANCELLED": [],
}


# =====================================================
# 2. ORDER HISTORY HELPERS
# =====================================================

def record_order_status_change(
    order,
    old_status,
    new_status,
    changed_by=None,
    note="",
):
    """
    Record parent order status changes.
    """

    if old_status == new_status:
        return None

    return OrderStatusHistory.objects.create(
        order=order,
        old_status=old_status,
        new_status=new_status,
        changed_by=changed_by,
        note=note,
    )


def record_fulfillment_status_change(
    fulfillment,
    old_status,
    new_status,
    changed_by=None,
    note="",
):
    """
    Record seller fulfillment status changes.
    """

    if old_status == new_status:
        return None

    return SellerFulfillmentHistory.objects.create(
        seller_order=fulfillment,
        old_status=old_status,
        new_status=new_status,
        changed_by=changed_by,
        note=note,
    )


# =====================================================
# 3. RECALCULATE ORDER TOTALS
# =====================================================

@transaction.atomic
def recalculate_order_totals(order):
    """
    Recalculate subtotal and final order amount.
    """

    order = Order.objects.select_for_update().get(
        pk=order.pk
    )

    subtotal = (
        OrderItem.objects
        .filter(order=order)
        .aggregate(total=Sum("total_price"))["total"]
        or Decimal("0.00")
    )

    order.subtotal = subtotal

    order.total_amount = (
        subtotal + order.shipping_charge
    )

    order.save(
        update_fields=[
            "subtotal",
            "total_amount",
            "updated_at",
        ]
    )

    return order


# =====================================================
# 4. ADD ORDER ITEM
# =====================================================

@transaction.atomic
def add_order_item(order, product, quantity):
    """
    Add a product to a pending order.
    """

    if quantity < 1:
        raise ValueError(
            "Quantity must be at least 1."
        )

    order = Order.objects.select_for_update().get(
        pk=order.pk
    )

    if order.status != "PENDING":
        raise ValueError(
            "Products can only be added to pending orders."
        )

    if order.payment_status != "PENDING":
        raise ValueError(
            "Cannot modify an order with completed payment."
        )

    if order.seller_orders.exists():
        raise ValueError(
            "Cannot modify an order after seller fulfillments are created."
        )

    product = Product.objects.select_for_update().get(
        pk=product.pk
    )

    if product.status != "PUBLISHED":
        raise ValueError(
            "This product is not available."
        )

    seller = getattr(
        product.artist,
        "seller_profile",
        None
    )

    if (
        seller is None
        or seller.status != "APPROVED"
        or not seller.is_active
    ):
        raise ValueError(
            "This seller is not currently approved."
        )

    existing_item = (
        OrderItem.objects
        .filter(
            order=order,
            product=product
        )
        .first()
    )

    new_quantity = quantity

    if existing_item:
        new_quantity += existing_item.quantity

    if product.stock < new_quantity:
        raise ValueError(
            "Insufficient product stock."
        )

    if existing_item:

        existing_item.quantity = new_quantity

        existing_item.total_price = (
            existing_item.unit_price * new_quantity
        )

        existing_item.save(
            update_fields=[
                "quantity",
                "total_price",
            ]
        )

        item = existing_item

    else:

        image_name = (
            product.main_image.name
            if product.main_image
            else ""
        )

        item = OrderItem.objects.create(
            order=order,
            product=product,
            artist=product.artist,
            product_name=product.name,
            product_image=image_name,
            quantity=quantity,
            unit_price=product.price,
            total_price=product.price * quantity,
        )

    recalculate_order_totals(order)

    return item


# =====================================================
# 5. CHANGE ORDER STATUS
# =====================================================

@transaction.atomic
def change_order_status(
    order,
    new_status,
    changed_by=None,
):
    """
    Change parent order status with validation and history.
    """

    order = Order.objects.select_for_update().get(
        pk=order.pk
    )

    if new_status not in ORDER_STATUS_TRANSITIONS:
        raise ValueError(
            "Invalid order status."
        )

    allowed_statuses = ORDER_STATUS_TRANSITIONS[
        order.status
    ]

    if new_status not in allowed_statuses:
        raise ValueError(
            f"Cannot change order from "
            f"{order.status} to {new_status}."
        )

    if (
        new_status == "CANCELLED"
        and order.payment_status == "PAID"
    ):
        raise ValueError(
            "Refund the payment before cancelling a paid order."
        )

    old_status = order.status

    order.status = new_status

    order.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    record_order_status_change(
        order,
        old_status,
        new_status,
        changed_by=changed_by,
        note="Order status updated.",
    )

    return order


# =====================================================
# 6. CHANGE PAYMENT STATUS
# =====================================================

@transaction.atomic
def change_payment_status(order, new_status):
    """
    Change payment status with transition validation.
    """

    order = Order.objects.select_for_update().get(
        pk=order.pk
    )

    if new_status not in PAYMENT_STATUS_TRANSITIONS:
        raise ValueError(
            "Invalid payment status."
        )

    allowed_statuses = PAYMENT_STATUS_TRANSITIONS[
        order.payment_status
    ]

    if new_status not in allowed_statuses:
        raise ValueError(
            f"Cannot change payment from "
            f"{order.payment_status} to {new_status}."
        )

    order.payment_status = new_status

    order.save(
        update_fields=[
            "payment_status",
            "updated_at",
        ]
    )

    return order


# =====================================================
# 7. CREATE SELLER FULFILLMENTS
# =====================================================

@transaction.atomic
def create_seller_fulfillments(order):
    """
    Group order items by artist and create one SellerOrder
    fulfillment record for each artist.

    Existing fulfillment records are reused.
    """

    order = Order.objects.select_for_update().get(
        pk=order.pk
    )

    order_items = list(
        OrderItem.objects
        .select_for_update()
        .filter(order=order)
        .select_related("artist")
        .order_by("artist_id")
    )

    if not order_items:
        raise ValueError(
            "Cannot create seller fulfillments for an empty order."
        )

    seller_ids = set()

    for item in order_items:

        if item.seller_order_id:

            if (
                item.seller_order.order_id != order.id
                or item.seller_order.seller_id != item.artist_id
            ):
                raise ValueError(
                    "Order item has an inconsistent seller fulfillment."
                )

        seller_ids.add(item.artist_id)

    fulfillments = []

    for seller_id in seller_ids:

        seller_order, created = (
            SellerOrder.objects.get_or_create(
                order=order,
                seller_id=seller_id,
            )
        )

        seller_items = [
            item
            for item in order_items
            if item.artist_id == seller_id
        ]

        for item in seller_items:

            if (
                item.seller_order_id
                and item.seller_order_id != seller_order.id
            ):
                raise ValueError(
                    "Order item is already assigned to another fulfillment."
                )

            if not item.seller_order_id:

                item.seller_order = seller_order

                item.save(
                    update_fields=["seller_order"]
                )

        if created:

            record_fulfillment_status_change(
                seller_order,
                "",
                "PENDING",
                note="Seller fulfillment created.",
            )

        fulfillments.append(seller_order)

    return fulfillments


# =====================================================
# 8. UPDATE SELLER FULFILLMENT
# =====================================================

@transaction.atomic
def update_seller_fulfillment(
    seller_order,
    seller,
    validated_data,
):
    """
    Securely update a seller's individual fulfillment.

    COD:
    - The seller must explicitly confirm cash receipt before delivery.
    - The parent order is marked PAID only after every seller fulfillment
      for that order has been delivered.

    RAZORPAY:
    - Delivery is allowed only after the payment has been verified as PAID.
    """

    # Lock seller fulfillment.
    fulfillment = (
        SellerOrder.objects
        .select_for_update()
        .select_related("seller")
        .get(pk=seller_order.pk)
    )

    if fulfillment.seller_id != seller.id:
        raise ValueError(
            "You cannot update another seller's fulfillment."
        )

    # Lock parent order and read its latest payment details.
    order = (
        Order.objects
        .select_for_update()
        .get(pk=fulfillment.order_id)
    )

    new_status = validated_data.get("status")
    old_status = fulfillment.status
    cash_received = validated_data.get("cash_received", False)

    if new_status:
        allowed_statuses = SELLER_FULFILLMENT_TRANSITIONS.get(
            fulfillment.status,
            [],
        )

        if new_status not in allowed_statuses:
            raise ValueError(
                f"Cannot change fulfillment from "
                f"{fulfillment.status} to {new_status}."
            )

        # Validate payment before marking the fulfillment delivered.
        if new_status == "DELIVERED":
            if order.payment_method == "COD":
                if not cash_received:
                    raise ValueError(
                        "Please confirm that you have received the full "
                        "cash payment before marking this order as delivered."
                    )

            elif order.payment_method == "RAZORPAY":
                if order.payment_status != "PAID":
                    raise ValueError(
                        "Razorpay payment is not verified yet. "
                        "This order cannot be marked as delivered."
                    )

                if cash_received:
                    raise ValueError(
                        "Cash confirmation is not applicable to Razorpay orders."
                    )

            else:
                raise ValueError("Unsupported payment method.")

        # Tracking number is compulsory before shipping.
        if new_status == "SHIPPED":
            tracking = validated_data.get(
                "tracking_number",
                fulfillment.tracking_number,
            )

            if not tracking:
                raise ValueError(
                    "Tracking number is required before shipping."
                )

            fulfillment.shipped_at = timezone.now()

        elif new_status == "DELIVERED":
            fulfillment.delivered_at = timezone.now()

        fulfillment.status = new_status

    # Update optional tracking fields.
    if "tracking_number" in validated_data:
        fulfillment.tracking_number = validated_data["tracking_number"]

    if "shipping_provider" in validated_data:
        fulfillment.shipping_provider = validated_data["shipping_provider"]

    fulfillment.save()

    # For COD orders, mark the parent order PAID only when all seller
    # fulfillments have been delivered and each seller has confirmed cash.
    # This avoids marking a multi-seller order fully paid after only one
    # seller has collected their portion.
    if (
        new_status == "DELIVERED"
        and order.payment_method == "COD"
    ):
        all_fulfillments_delivered = not (
            order.seller_orders
            .exclude(status="DELIVERED")
            .exists()
        )

        if all_fulfillments_delivered and order.payment_status != "PAID":
            order.payment_status = "PAID"
            order.save(
                update_fields=["payment_status", "updated_at"]
            )

    # Record fulfillment history.
    record_fulfillment_status_change(
        fulfillment,
        old_status,
        fulfillment.status,
        changed_by=seller,
        note=(
            "Seller confirmed COD cash receipt and delivery."
            if (
                new_status == "DELIVERED"
                and order.payment_method == "COD"
            )
            else "Seller updated fulfillment status."
        ),
    )

    # Synchronize the parent order status.
    synchronize_order_status(
        order,
        changed_by=seller,
    )

    # Notify customer after successful shipment/delivery update.
    if new_status in ("SHIPPED", "DELIVERED"):
        transaction.on_commit(
            lambda order_id=fulfillment.order_id,
                   fulfillment_id=fulfillment.pk,
                   status=new_status: notify_customer_fulfillment_update(
                Order.objects.get(pk=order_id),
                fulfillment_id,
                status,
            ),
            robust=True,
        )

    return fulfillment


# =====================================================
# 9. CUSTOMER ORDER CANCELLATION
# =====================================================

@transaction.atomic
def cancel_customer_order(order, customer):
    """
    Allow customer to cancel their own pending unpaid order.
    """

    order = Order.objects.select_for_update().get(
        pk=order.pk
    )

    if order.customer_id != customer.id:
        raise ValueError(
            "You cannot cancel another customer's order."
        )

    if order.status != "PENDING":
        raise ValueError(
            "Only pending orders can be cancelled by customers."
        )

    if order.payment_status != "PENDING":
        raise ValueError(
            "Paid or processed payments require a refund process."
        )

    old_status = order.status

    # Cancel any pending seller fulfillments too.
    fulfillments = (
        SellerOrder.objects
        .select_for_update()
        .filter(order=order)
    )

    for fulfillment in fulfillments:

        if fulfillment.status != "PENDING":
            raise ValueError(
                "Order has an active seller fulfillment and needs review."
            )

        old_fulfillment_status = fulfillment.status

        fulfillment.status = "CANCELLED"

        fulfillment.save(
            update_fields=[
                "status",
                "updated_at",
            ]
        )

        record_fulfillment_status_change(
            fulfillment,
            old_fulfillment_status,
            "CANCELLED",
            changed_by=customer,
            note="Cancelled by customer.",
        )
    restore_order_inventory(order)
    order.status = "CANCELLED"

    order.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    record_order_status_change(
        order,
        old_status,
        "CANCELLED",
        changed_by=customer,
        note="Cancelled by customer.",
    )

    # Notify the customer only after the cancellation transaction commits.
    transaction.on_commit(
        lambda order_id=order.pk: notify_customer_order_cancelled(
            Order.objects.get(pk=order_id)
        ),
        robust=True,
    )

    return order


# =====================================================
# 10. SELLER FULFILLMENT CANCELLATION
# =====================================================

@transaction.atomic
def cancel_seller_fulfillment(
    seller_order,
    seller,
):
    """
    Allow seller to cancel their own unshipped fulfillment.
    """

    fulfillment = (
        SellerOrder.objects
        .select_for_update()
        .select_related("order")
        .get(pk=seller_order.pk)
    )

    if fulfillment.seller_id != seller.id:
        raise ValueError(
            "You cannot cancel another seller's fulfillment."
        )

    if fulfillment.status not in [
        "PENDING",
        "CONFIRMED",
        "PROCESSING",
    ]:
        raise ValueError(
            "Only unshipped fulfillments can be cancelled."
        )

    if fulfillment.order.payment_status == "PAID":
        raise ValueError(
            "Paid orders require admin review and refund handling."
        )

    old_status = fulfillment.status

    fulfillment.status = "CANCELLED"

    fulfillment.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    record_fulfillment_status_change(
        fulfillment,
        old_status,
        "CANCELLED",
        changed_by=seller,
        note="Cancelled by seller.",
    )

    synchronize_order_status(
        fulfillment.order,
        changed_by=seller,
    )

    return fulfillment


# =====================================================
# 11. ORDER STATUS SYNCHRONIZATION
# =====================================================

@transaction.atomic
def synchronize_order_status(
    order,
    changed_by=None,
):
    """
    Synchronize parent order status using seller fulfillments.
    """

    order = Order.objects.select_for_update().get(
        pk=order.pk
    )

    fulfillments = list(
        SellerOrder.objects
        .select_for_update()
        .filter(order=order)
        .values_list("status", flat=True)
    )

    if not fulfillments:
        return order

    all_terminal = all(
        status in ["DELIVERED", "CANCELLED"]
        for status in fulfillments
    )

    all_cancelled = all(
        status == "CANCELLED"
        for status in fulfillments
    )

    all_delivered = all(
        status == "DELIVERED"
        for status in fulfillments
    )

    # All cancelled: do not cancel a paid order automatically.
    if all_cancelled:

        if order.payment_status in [
            "PENDING",
            "FAILED",
        ]:
            new_status = "CANCELLED"

        else:
            return order

    elif all_delivered:

        new_status = "DELIVERED"

    elif all_terminal:

        new_status = "PARTIALLY_FULFILLED"

    elif any(
        status in [
            "SHIPPED",
            "DELIVERED",
            "CANCELLED",
        ]
        for status in fulfillments
    ):

        new_status = "PARTIALLY_FULFILLED"

    elif any(
        status == "PROCESSING"
        for status in fulfillments
    ):

        new_status = "PROCESSING"

    elif any(
        status == "CONFIRMED"
        for status in fulfillments
    ):

        new_status = "CONFIRMED"

    else:

        new_status = "PENDING"

    if order.status != new_status:

        old_status = order.status

        order.status = new_status

        order.save(
            update_fields=[
                "status",
                "updated_at",
            ]
        )

        record_order_status_change(
            order,
            old_status,
            new_status,
            changed_by=changed_by,
            note=(
                "Automatically synchronized "
                "from seller fulfillments."
            ),
        )

    return order

@transaction.atomic
def restore_order_inventory(order):
    """
    Restore stock for an unpaid order exactly once.
    The caller should cancel the order only after this succeeds.
    """

    locked_order = Order.objects.select_for_update().get(
        pk=order.pk
    )

    # Prevent duplicate restoration
    if locked_order.inventory_restored:
        return False

    # Never restore stock for a paid order
    if locked_order.payment_status == "PAID":
        raise ValueError(
            "Cannot restore inventory for a paid order."
        )

    order_items = (
        OrderItem.objects
        .filter(order=locked_order)
        .order_by("product_id")
    )

    for item in order_items:

        product = Product.objects.select_for_update().get(
            pk=item.product_id
        )

        product.stock += item.quantity

        # Restore availability if checkout made it out of stock
        if product.status == "OUT_OF_STOCK":
            product.status = "PUBLISHED"

        product.save(
            update_fields=["stock", "status"]
        )

    locked_order.inventory_restored = True
    locked_order.save(
        update_fields=["inventory_restored"]
    )

    return True

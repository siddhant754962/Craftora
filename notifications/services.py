
from django.db import transaction

from .models import Notification


# =====================================================
# CREATE SINGLE NOTIFICATION
# =====================================================

def create_notification(
    recipient,
    notification_type,
    title,
    message,
    link="",
    actor=None
):
    """
    Create a notification for one user.
    """

    if recipient is None:
        return None

    return Notification.objects.create(
        recipient=recipient,
        actor=actor,
        notification_type=notification_type,
        title=title,
        message=message,
        link=link
    )


# =====================================================
# CREATE BULK NOTIFICATIONS
# =====================================================

def create_bulk_notifications(
    recipients,
    notification_type,
    title,
    message,
    link="",
    actor=None
):
    """
    Create the same notification for multiple users.
    """

    notifications = []

    for recipient in recipients:

        if recipient is None:
            continue

        notifications.append(
            Notification(
                recipient=recipient,
                actor=actor,
                notification_type=notification_type,
                title=title,
                message=message,
                link=link
            )
        )

    if notifications:
        Notification.objects.bulk_create(notifications)

    return notifications


# =====================================================
# NOTIFY SELLERS ABOUT NEW PAID ORDER
# =====================================================

def notify_sellers_new_paid_order(order):
    """
    Notify all sellers associated with an order
    after successful payment.

    Uses get_or_create to avoid duplicate notifications
    for the same seller and order.
    """

    seller_orders = order.seller_orders.select_related(
        "seller"
    ).all()

    for seller_order in seller_orders:

        seller = seller_order.seller

        if seller is None:
            continue

        title = f"New Order Received: {order.order_number}"

        message = (
            f"You have received a new paid order "
            f"{order.order_number}. "
            "Please check your seller dashboard."
        )

        Notification.objects.get_or_create(
            recipient=seller,
            notification_type="NEW_ORDER",
            title=title,
            defaults={
                "message": message,
                "link": "/sellers/dashboard/",
            }
        )


# =====================================================
# NOTIFY CUSTOMER ABOUT PAYMENT SUCCESS
# =====================================================

def notify_customer_payment_success(order):
    """
    Notify customer after successful payment.
    """

    if order.customer is None:
        return None

    title = "Payment Successful!"

    message = (
        f"Your payment for order "
        f"{order.order_number} was successful."
    )

    notification, created = Notification.objects.get_or_create(
        recipient=order.customer,
        notification_type="PAYMENT_SUCCESS",
        title=title,
        defaults={
            "message": message,
            "link": f"/orders/detail/{order.order_number}/",
        }
    )

    return notification


# =====================================================
# NOTIFY CUSTOMER ABOUT ORDER STATUS
# =====================================================

def notify_customer_order_status(
    order,
    notification_type,
    title,
    message
):
    """
    Notify customer when order status changes.
    """

    if order.customer is None:
        return None

    return create_notification(
        recipient=order.customer,
        notification_type=notification_type,
        title=title,
        message=message,
        link=f"/orders/detail/{order.order_number}/"
    )
def notify_customer_fulfillment_update(order, fulfillment_id, status):
    """
    Notify customer when a seller ships or delivers an order.
    """

    if order.customer is None:
        return None

    if status == "SHIPPED":
        notification_type = "ORDER_SHIPPED"
        title = f"Order Shipped: {order.order_number}"
        message = (
            f"Your order {order.order_number} has been shipped. "
            "Check your order tracking for details."
        )

    elif status == "DELIVERED":
        notification_type = "ORDER_DELIVERED"
        title = f"Order Delivered: {order.order_number}"
        message = (
            f"Your order {order.order_number} has been delivered."
        )

    else:
        return None

    # Include fulfillment ID so multiple sellers can
    # independently notify the customer.
    title = f"{title} - Shipment {fulfillment_id}"

    notification, created = Notification.objects.get_or_create(
        recipient=order.customer,
        notification_type=notification_type,
        title=title,
        defaults={
            "message": message,
            "link": f"/orders/detail/{order.order_number}/",
        }
    )

    return notification

def notify_customer_order_cancelled(order):
    """
    Notify customer when an order is cancelled.
    """

    if order.customer is None:
        return None

    title = f"Order Cancelled: {order.order_number}"

    message = (
        f"Your order {order.order_number} has been cancelled. "
        "Please contact support if you need assistance."
    )

    notification, created = Notification.objects.get_or_create(
        recipient=order.customer,
        notification_type="ORDER_CANCELLED",
        title=title,
        defaults={
            "message": message,
            "link": f"/orders/detail/{order.order_number}/",
        }
    )

    return notification


from django.contrib.auth import get_user_model
from django.db.models import Q


def notify_admins_new_seller(seller):
    """
    Notify all administrators when a new seller registers.
    """

    User = get_user_model()

    admins = User.objects.filter(
        Q(role="ADMIN") | Q(is_superuser=True)
    ).distinct()

    return create_bulk_notifications(
        recipients=admins,
        notification_type="SELLER_REGISTERED",
        title=f"New Seller Registration: {seller.shop_name}",
        message=(
            f"{seller.user.email} has registered a new shop "
            f"named '{seller.shop_name}'. "
            "Please review the seller application."
        ),
        actor=seller.user,
    )


def notify_seller_status_update(seller, old_status):
    """
    Notify seller when admin approves or rejects the application.
    """

    if old_status == seller.status:
        return None

    if seller.status == "APPROVED":

        notification_type = "SELLER_APPROVED"
        title = "Your Seller Application Has Been Approved!"
        message = (
            f"Congratulations! Your shop '{seller.shop_name}' "
            "has been approved. You can now manage your seller shop."
        )

    elif seller.status == "REJECTED":

        notification_type = "SELLER_REJECTED"
        title = "Your Seller Application Has Been Rejected"
        message = (
            f"Your seller application for '{seller.shop_name}' "
            "has been rejected. "
            f"Admin note: {seller.verification_note or 'Please contact support.'}"
        )

    else:
        return None

    return Notification.objects.get_or_create(
        recipient=seller.user,
        notification_type=notification_type,
        title=title,
        defaults={
            "message": message,
            "link": "/sellers/dashboard/",
        }
    )[0]
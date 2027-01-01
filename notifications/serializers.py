from rest_framework import serializers
from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Notification

        fields = [
            "id",
            "notification_type",
            "title",
            "message",
            "link",
            "is_read",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "notification_type",
            "title",
            "message",
            "link",
            "created_at",
        ]
        

def notify_sellers_new_paid_order(order):
    """
    Notify each seller once when their order is successfully paid.
    """

    from .models import Notification

    seller_orders = (
        order.seller_orders
        .select_related("seller")
        .all()
    )

    for seller_order in seller_orders:

        seller = seller_order.seller

        title = f"New Order Received: {order.order_number}"

        message = (
            f"You have received a new paid order "
            f"{order.order_number}. "
            "Please check your seller dashboard."
        )

        # Prevent duplicate notifications for the same order.
        Notification.objects.get_or_create(
            recipient=seller,
            notification_type="NEW_ORDER",
            title=title,
            defaults={
                "message": message,
                "link": "/sellers/dashboard/",
            }
        )
        
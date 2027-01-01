
from django.db import models
from django.conf import settings


class Notification(models.Model):

    NOTIFICATION_TYPES = [
        ("ORDER_PLACED", "Order Placed"),
        ("PAYMENT_SUCCESS", "Payment Successful"),
        ("ORDER_SHIPPED", "Order Shipped"),
        ("ORDER_DELIVERED", "Order Delivered"),
        ("ORDER_CANCELLED", "Order Cancelled"),

        ("NEW_ORDER", "New Order Received"),
        ("CUSTOM_ORDER", "Custom Order Request"),

        ("SELLER_REGISTERED", "Seller Registered"),
        ("SELLER_APPROVED", "Seller Approved"),
        ("SELLER_REJECTED", "Seller Rejected"),

        ("GENERAL", "General Notification"),
    ]

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications"
    )

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sent_notifications"
    )

    notification_type = models.CharField(
        max_length=30,
        choices=NOTIFICATION_TYPES,
        default="GENERAL"
    )

    title = models.CharField(max_length=200)

    message = models.TextField()

    link = models.CharField(
        max_length=500,
        blank=True,
        default=""
    )

    is_read = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

        indexes = [
            models.Index(
                fields=["recipient", "is_read"]
            ),
            models.Index(
                fields=["recipient", "-created_at"]
            ),
        ]

    def __str__(self):
        return f"{self.title} - {self.recipient}"

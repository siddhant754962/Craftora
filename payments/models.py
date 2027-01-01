
from django.db import models
from django.core.validators import MinValueValidator


class Payment(models.Model):

    class Status(models.TextChoices):
        CREATED = "CREATED", "Created"
        AUTHORIZED = "AUTHORIZED", "Authorized"
        CAPTURED = "CAPTURED", "Captured"
        FAILED = "FAILED", "Failed"
        REFUNDED = "REFUNDED", "Refunded"

    class Provider(models.TextChoices):
        RAZORPAY = "RAZORPAY", "Razorpay"

    order = models.ForeignKey(
        "orders.Order",
        on_delete=models.PROTECT,
        related_name="payments"
    )

    provider = models.CharField(
        max_length=20,
        choices=Provider.choices,
        default=Provider.RAZORPAY
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)]
    )

    currency = models.CharField(
        max_length=10,
        default="INR"
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CREATED
    )

    # Razorpay identifiers
    provider_order_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True
    )

    provider_payment_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True
    )

    provider_signature = models.CharField(
        max_length=255,
        blank=True
    )

    failure_reason = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["order", "status"]),
            models.Index(fields=["provider", "status"]),
        ]

    def __str__(self):
        return f"Payment {self.id} - {self.order.order_number} - {self.status}"

    @property
    def is_successful(self):
        return self.status == self.Status.CAPTURED



class Refund(models.Model):

    class Status(models.TextChoices):
        CREATED = "CREATED", "Created"
        PROCESSED = "PROCESSED", "Processed"
        FAILED = "FAILED", "Failed"

    payment = models.ForeignKey(
        Payment,
        on_delete=models.PROTECT,
        related_name="refunds"
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)]
    )
    
    request_key = models.UUIDField(
    unique=True,
    null=True,
    blank=True,
    help_text="Unique key to prevent duplicate refund requests."
)
    
    provider_refund_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CREATED
    )

    notes = models.TextField(
        blank=True
    )

    failure_reason = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Refund {self.id} - Payment {self.payment_id} - {self.status}"

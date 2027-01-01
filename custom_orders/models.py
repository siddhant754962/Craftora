
from django.db import models
from django.conf import settings


class CustomOrder(models.Model):

    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("IN_REVIEW", "In Review"),
        ("ACCEPTED", "Accepted"),
        ("REJECTED", "Rejected"),
        ("IN_PROGRESS", "In Progress"),
        ("COMPLETED", "Completed"),
        ("CANCELLED", "Cancelled"),
    ]

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="custom_orders"
    )
    
    
    artist = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="assigned_custom_orders",
        null=True,
        blank=True,
        limit_choices_to={"role": "ARTIST"}
    )


    title = models.CharField(
        max_length=200
    )

    description = models.TextField()

    product_type = models.CharField(
        max_length=150
    )

    budget = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )

    required_date = models.DateField(
        null=True,
        blank=True
    )

    reference_image = models.ImageField(
        upload_to="custom_orders/references/",
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING"
    )

    artist_notes = models.TextField(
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
        verbose_name = "Custom Order"
        verbose_name_plural = "Custom Orders"

    def __str__(self):
        return f"{self.title} - {self.customer}"


from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.text import slugify


class SellerProfile(models.Model):

    class SellerStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        SUSPENDED = "SUSPENDED", "Suspended"

    # Seller account
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="seller_profile"
    )

    # Shop information
    shop_name = models.CharField(
        max_length=150,
        unique=True
    )

    slug = models.SlugField(
        max_length=180,
        unique=True,
        blank=True
    )

    description = models.TextField(
        max_length=2000,
        blank=True
    )

    # Shop branding
    logo = models.ImageField(
        upload_to="sellers/logos/",
        blank=True,
        null=True
    )

    banner = models.ImageField(
        upload_to="sellers/banners/",
        blank=True,
        null=True
    )

    # Contact and location
    phone = models.CharField(
        max_length=15,
        blank=True
    )

    location = models.CharField(
        max_length=200,
        blank=True
    )

    website = models.URLField(
        blank=True
    )

    instagram = models.URLField(
        blank=True
    )

    # Verification
    status = models.CharField(
        max_length=20,
        choices=SellerStatus.choices,
        default=SellerStatus.PENDING
    )

    verification_note = models.TextField(
        blank=True
    )

    # Marketplace commission percentage
    commission_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=10.00,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100)
        ]
    )

    # Shop availability
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Seller Profile"
        verbose_name_plural = "Seller Profiles"

    def save(self, *args, **kwargs):

        if not self.slug:
            base_slug = slugify(self.shop_name)
            slug = base_slug
            counter = 1

            while SellerProfile.objects.filter(
                slug=slug
            ).exclude(pk=self.pk).exists():

                slug = f"{base_slug}-{counter}"
                counter += 1

            self.slug = slug

        super().save(*args, **kwargs)

    def __str__(self):
        return self.shop_name

    @property
    def is_verified(self):
        return self.status == self.SellerStatus.APPROVED

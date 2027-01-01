
from django.contrib import admin
from .models import Payment
from .models import Payment, Refund

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "order",
        "provider",
        "amount",
        "status",
        "provider_order_id",
        "created_at",
    )

    list_filter = (
        "provider",
        "status",
        "currency",
        "created_at",
    )

    search_fields = (
        "provider_order_id",
        "provider_payment_id",
        "order__order_number",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "payment",
        "amount",
        "status",
        "provider_refund_id",
        "created_at",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "provider_refund_id",
        "payment__provider_payment_id",
        "payment__order__order_number",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

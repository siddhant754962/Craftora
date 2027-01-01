
from django.contrib import admin
from .models import Order, OrderItem
from .models import Order, OrderItem, SellerOrder
from .models import (
    Order,
    OrderItem,
    SellerOrder,
    OrderStatusHistory,
    SellerFulfillmentHistory,
)

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = (
        "product",
        "artist",
        "seller_order",
        "product_name",
        "quantity",
        "unit_price",
        "total_price",
    )


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number",
        "customer",
        "total_amount",
        "status",
        "payment_status",
        "created_at",
    )

    list_filter = (
        "status",
        "payment_status",
        "created_at",
    )

    search_fields = (
        "customer__email",
        "full_name",
        "phone",
        "order_number",
    )

    readonly_fields = (
        "order_number",
        "created_at",
        "updated_at",
    )

    inlines = [OrderItemInline]


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = (
        "product_name",
        "order",
        "artist",
        "quantity",
        "unit_price",
        "total_price",
    )

    list_filter = ("created_at",)
    search_fields = ("product_name",)

@admin.register(SellerOrder)
class SellerOrderAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "order",
        "seller",
        "status",
        "tracking_number",
        "created_at",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "seller__email",
        "tracking_number",
        "order__order_number",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

@admin.register(OrderStatusHistory)
class OrderStatusHistoryAdmin(admin.ModelAdmin):

    list_display = (
        "order",
        "old_status",
        "new_status",
        "changed_by",
        "created_at",
    )

    list_filter = ("new_status", "created_at")
    search_fields = (
        "order__order_number",
        "changed_by__email",
    )

    readonly_fields = (
        "order",
        "old_status",
        "new_status",
        "changed_by",
        "note",
        "created_at",
    )


@admin.register(SellerFulfillmentHistory)
class SellerFulfillmentHistoryAdmin(admin.ModelAdmin):

    list_display = (
        "seller_order",
        "old_status",
        "new_status",
        "changed_by",
        "created_at",
    )

    list_filter = ("new_status", "created_at")
    search_fields = (
        "seller_order__seller__email",
        "seller_order__order__order_number",
    )

    readonly_fields = (
        "seller_order",
        "old_status",
        "new_status",
        "changed_by",
        "note",
        "created_at",
    )

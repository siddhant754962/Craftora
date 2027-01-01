
from django.contrib import admin, messages
from .models import SellerProfile


@admin.action(description="Approve selected sellers")
def approve_sellers(modeladmin, request, queryset):

    updated = queryset.update(
        status=SellerProfile.SellerStatus.APPROVED,
        verification_note=""
    )

    modeladmin.message_user(
        request,
        f"{updated} seller(s) approved successfully.",
        messages.SUCCESS
    )


@admin.action(description="Reject selected sellers")
def reject_sellers(modeladmin, request, queryset):

    updated = queryset.update(
        status=SellerProfile.SellerStatus.REJECTED
    )

    modeladmin.message_user(
        request,
        f"{updated} seller(s) rejected.",
        messages.WARNING
    )


@admin.action(description="Suspend selected sellers")
def suspend_sellers(modeladmin, request, queryset):

    updated = queryset.update(
        status=SellerProfile.SellerStatus.SUSPENDED
    )

    modeladmin.message_user(
        request,
        f"{updated} seller(s) suspended.",
        messages.WARNING
    )


@admin.register(SellerProfile)
class SellerProfileAdmin(admin.ModelAdmin):

    list_display = (
        "shop_name",
        "user",
        "status",
        "commission_rate",
        "is_active",
        "created_at",
    )

    list_filter = (
        "status",
        "is_active",
        "created_at",
    )

    search_fields = (
        "shop_name",
        "user__email",
        "location",
    )

    readonly_fields = (
        "slug",
        "created_at",
        "updated_at",
    )

    list_editable = (
        "status",
        "commission_rate",
        "is_active",
    )

    actions = [
        approve_sellers,
        reject_sellers,
        suspend_sellers,
    ]

    ordering = ("-created_at",)

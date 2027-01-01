from rest_framework import serializers

from .models import Order, OrderItem
from .services import (
    ORDER_STATUS_TRANSITIONS,
    PAYMENT_STATUS_TRANSITIONS,
)

from .models import (
    SellerOrder,
    OrderStatusHistory,
    SellerFulfillmentHistory,
)

from accounts.models import Address
from cart.models import Cart


# =====================================================
# 1. ORDER ITEM SERIALIZER
# =====================================================

class OrderItemSerializer(serializers.ModelSerializer):

    artist_email = serializers.EmailField(
        source="artist.email",
        read_only=True
    )

    class Meta:
        model = OrderItem

        fields = [
            "id",
            "product",
            "artist",
            "artist_email",
            "product_name",
            "product_image",
            "quantity",
            "unit_price",
            "total_price",
            "created_at",
        ]

        read_only_fields = fields


# =====================================================
# 2. ORDER SERIALIZER
# =====================================================

class OrderSerializer(serializers.ModelSerializer):

    customer_email = serializers.EmailField(
        source="customer.email",
        read_only=True
    )

    items = OrderItemSerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = Order

        fields = [
            "id",
            "order_number",
            "customer",
            "customer_email",
            "full_name",
            "email",
            "phone",
            "address",
            "city",
            "state",
            "postal_code",
            "country",
            "subtotal",
            "shipping_charge",
            "total_amount",
            "status",
            "payment_status",
            "notes",
            "items",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields


# =====================================================
# 3. ORDER CREATE SERIALIZER
# =====================================================

class OrderCreateSerializer(serializers.ModelSerializer):
    """
    Validates customer delivery information.
    Customer and order totals are assigned server-side.
    """

    class Meta:
        model = Order

        fields = [
            "full_name",
            "email",
            "phone",
            "address",
            "city",
            "state",
            "postal_code",
            "country",
            "notes",
        ]

    def validate_phone(self, value):

        value = value.strip()

        if not value.isdigit():
            raise serializers.ValidationError(
                "Phone number must contain digits only."
            )

        if not 10 <= len(value) <= 15:
            raise serializers.ValidationError(
                "Phone number must contain 10 to 15 digits."
            )

        return value

    def validate_postal_code(self, value):

        value = value.strip()

        if not value.isdigit():
            raise serializers.ValidationError(
                "Postal code must contain digits only."
            )

        if len(value) != 6:
            raise serializers.ValidationError(
                "Please enter a valid 6-digit Indian PIN code."
            )

        return value

    def validate_full_name(self, value):

        value = value.strip()

        if len(value) < 2:
            raise serializers.ValidationError(
                "Please enter a valid full name."
            )

        return value

    def validate_address(self, value):

        value = value.strip()

        if len(value) < 10:
            raise serializers.ValidationError(
                "Please enter a complete delivery address."
            )

        return value


# =====================================================
# 4. ORDER STATUS SERIALIZER
# =====================================================

class OrderStatusSerializer(serializers.ModelSerializer):
    """
    Validates allowed order status transitions.
    """

    class Meta:
        model = Order
        fields = ["status"]

    def validate_status(self, value):

        if not self.instance:
            raise serializers.ValidationError(
                "An existing order is required."
            )

        current_status = self.instance.status

        allowed_statuses = ORDER_STATUS_TRANSITIONS.get(
            current_status,
            []
        )

        if value not in allowed_statuses:
            raise serializers.ValidationError(
                f"Cannot change order status from "
                f"{current_status} to {value}."
            )

        if (
            value == "CANCELLED"
            and self.instance.payment_status == "PAID"
        ):
            raise serializers.ValidationError(
                "Refund the payment before cancelling a paid order."
            )

        return value


# =====================================================
# 5. PAYMENT STATUS SERIALIZER
# =====================================================

class PaymentStatusSerializer(serializers.ModelSerializer):
    """
    Validates allowed payment status transitions.
    """

    class Meta:
        model = Order
        fields = ["payment_status"]

    def validate_payment_status(self, value):

        if not self.instance:
            raise serializers.ValidationError(
                "An existing order is required."
            )

        current_status = self.instance.payment_status

        allowed_statuses = PAYMENT_STATUS_TRANSITIONS.get(
            current_status,
            []
        )

        if value not in allowed_statuses:
            raise serializers.ValidationError(
                f"Cannot change payment status from "
                f"{current_status} to {value}."
            )

        return value


# =====================================================
# 6. SELLER ORDER SERIALIZER
# =====================================================

class SellerOrderSerializer(serializers.ModelSerializer):

    items = serializers.SerializerMethodField()

    customer_email = serializers.EmailField(
        source="customer.email",
        read_only=True
    )

    class Meta:
        model = Order

        fields = [
            "id",
            "order_number",
            "customer_email",
            "full_name",
            "phone",
            "address",
            "city",
            "state",
            "postal_code",
            "country",
            "status",
            "payment_status",
            "items",
            "created_at",
        ]

        read_only_fields = fields

    def get_items(self, obj):

        request = self.context.get("request")

        if not request or not request.user.is_authenticated:
            return []

        seller_items = obj.items.filter(
            artist=request.user
        ).select_related(
            "product",
            "artist"
        )

        return OrderItemSerializer(
            seller_items,
            many=True,
            context=self.context
        ).data


# =====================================================
# 7. SELLER FULFILLMENT SERIALIZER
# =====================================================

class SellerFulfillmentSerializer(serializers.ModelSerializer):

    order_number = serializers.UUIDField(
        source="order.order_number",
        read_only=True
    )

    payment_method = serializers.CharField(
        source="order.payment_method",
        read_only=True
    )

    payment_status = serializers.CharField(
        source="order.payment_status",
        read_only=True
    )

    items = OrderItemSerializer(
        many=True,
        read_only=True
    )

    # Seller must explicitly confirm COD cash collection.
    # This field is accepted in PATCH but not returned in response.
    cash_received = serializers.BooleanField(
        required=False,
        default=False,
        write_only=True
    )

    class Meta:
        model = SellerOrder

        fields = [
            "id",
            "order",
            "order_number",
            "seller",
            "items",
            "status",
            "payment_method",
            "payment_status",
            "cash_received",
            "tracking_number",
            "shipping_provider",
            "shipped_at",
            "delivered_at",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "order",
            "order_number",
            "seller",
            "items",
            "payment_method",
            "payment_status",
            "shipped_at",
            "delivered_at",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):

        new_status = attrs.get("status")

        # Tracking number compulsory before shipping.
        if (
            new_status == "SHIPPED"
            and not attrs.get(
                "tracking_number",
                getattr(self.instance, "tracking_number", "")
            )
        ):

            raise serializers.ValidationError({
                "tracking_number": (
                    "Tracking number is required before shipping."
                )
            })

        return attrs

    def update(self, instance, validated_data):

        from .services import update_seller_fulfillment

        request = self.context.get("request")

        try:

            return update_seller_fulfillment(
                instance,
                request.user,
                validated_data
            )

        except ValueError as exc:

            raise serializers.ValidationError({
                "detail": str(exc)
            })


# =====================================================
# 8. ORDER STATUS HISTORY SERIALIZER
# =====================================================

class OrderStatusHistorySerializer(serializers.ModelSerializer):

    class Meta:
        model = OrderStatusHistory

        fields = [
            "old_status",
            "new_status",
            "note",
            "created_at",
        ]

        read_only_fields = fields


# =====================================================
# 9. SELLER FULFILLMENT HISTORY SERIALIZER
# =====================================================

class SellerFulfillmentHistorySerializer(serializers.ModelSerializer):

    class Meta:
        model = SellerFulfillmentHistory

        fields = [
            "old_status",
            "new_status",
            "note",
            "created_at",
        ]

        read_only_fields = fields


# =====================================================
# 10. CUSTOMER SELLER TRACKING SERIALIZER
# =====================================================

class CustomerSellerTrackingSerializer(serializers.ModelSerializer):

    shop_name = serializers.SerializerMethodField()

    status_history = SellerFulfillmentHistorySerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = SellerOrder

        fields = [
            "id",
            "shop_name",
            "status",
            "tracking_number",
            "shipping_provider",
            "shipped_at",
            "delivered_at",
            "status_history",
        ]

        read_only_fields = fields

    def get_shop_name(self, obj):

        seller_profile = getattr(
            obj.seller,
            "seller_profile",
            None
        )

        if seller_profile:
            return seller_profile.shop_name

        return "Seller"


# =====================================================
# 11. ORDER TRACKING SERIALIZER
# =====================================================
# =====================================================
# 11. ORDER TRACKING SERIALIZER
# =====================================================

class OrderTrackingSerializer(serializers.ModelSerializer):

    items = OrderItemSerializer(
        many=True,
        read_only=True
    )

    status_history = OrderStatusHistorySerializer(
        many=True,
        read_only=True
    )

    seller_fulfillments = CustomerSellerTrackingSerializer(
        many=True,
        read_only=True
    )

    # Latest Razorpay payment attempt status
    latest_payment_status = serializers.SerializerMethodField()

    class Meta:
        model = Order

        fields = [
            "id",
            "order_number",
            "full_name",
            "email",
            "phone",
            "address",
            "city",
            "state",
            "postal_code",
            "country",
            "subtotal",
            "shipping_charge",
            "total_amount",
            "status",
            "payment_method",
            "payment_status",
            "latest_payment_status",
            "items",
            "status_history",
            "seller_fulfillments",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields

    def get_latest_payment_status(self, obj):

        latest_payment = obj.payments.order_by(
            "-created_at",
            "-id"
        ).first()

        if latest_payment:
            return latest_payment.status

        return None


# =====================================================
# 12. CHECKOUT SERIALIZER
# =====================================================

class CheckoutSerializer(serializers.Serializer):

    address_id = serializers.IntegerField()

    notes = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=1000
    )

    payment_method = serializers.ChoiceField(
        choices=Order.PaymentMethod.choices,
        required=False,
        default=Order.PaymentMethod.RAZORPAY
    )

    def validate_address_id(self, value):

        user = self.context["request"].user

        address = Address.objects.filter(
            id=value,
            user=user
        ).first()

        if not address:
            raise serializers.ValidationError(
                "Invalid address or address does not belong to you."
            )

        return address

    def validate(self, attrs):

        user = self.context["request"].user

        cart = Cart.objects.filter(
            user=user
        ).first()

        if not cart or not cart.items.exists():

            raise serializers.ValidationError(
                "Your shopping cart is empty."
            )

        attrs["cart"] = cart

        return attrs
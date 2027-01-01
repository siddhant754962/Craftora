
from decimal import Decimal

from django.db.models import Sum
from rest_framework import serializers

from orders.models import Order
from .models import Payment, Refund


# ==========================================
# PAYMENT SERIALIZER
# ==========================================

class PaymentSerializer(serializers.ModelSerializer):

    order_number = serializers.CharField(
        source="order.order_number",
        read_only=True
    )

    is_successful = serializers.BooleanField(
        read_only=True
    )

    class Meta:
        model = Payment

        fields = [
            "id",
            "order",
            "order_number",
            "provider",
            "amount",
            "currency",
            "status",
            "provider_order_id",
            "provider_payment_id",
            "failure_reason",
            "is_successful",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields


# ==========================================
# CREATE PAYMENT SERIALIZER
# ==========================================

class CreatePaymentSerializer(serializers.Serializer):

    order_id = serializers.IntegerField()

    def validate_order_id(self, value):

        user = self.context["request"].user

        try:
            order = Order.objects.get(
                id=value,
                customer=user
            )
        except Order.DoesNotExist:
            raise serializers.ValidationError(
                "Order not found or does not belong to you."
            )

        if order.status == "CANCELLED":
            raise serializers.ValidationError(
                "Payment cannot be created for a cancelled order."
            )

        if order.payment_status == "PAID":
            raise serializers.ValidationError(
                "This order has already been paid."
            )

        if order.payment_status == "REFUNDED":
            raise serializers.ValidationError(
                "This order has already been refunded."
            )

        if order.total_amount <= Decimal("0.00"):
            raise serializers.ValidationError(
                "Order amount must be greater than zero."
            )

        # Check previous payment attempts
        latest_payment = Payment.objects.filter(
            order=order
        ).order_by("-created_at", "-id").first()

        if latest_payment:

            if latest_payment.status == Payment.Status.FAILED:
                raise serializers.ValidationError(
                    "Previous payment failed. "
                    "Please use the Retry Payment option."
                )

            raise serializers.ValidationError(
                "A payment attempt already exists. "
                "Please verify its current payment status "
                "before creating another payment."
            )

        return value



# ==========================================
# VERIFY PAYMENT SERIALIZER
# ==========================================

class VerifyPaymentSerializer(serializers.Serializer):

    razorpay_order_id = serializers.CharField(
        max_length=100
    )

    razorpay_payment_id = serializers.CharField(
        max_length=100
    )

    razorpay_signature = serializers.CharField(
        max_length=255
    )


# ==========================================
# CREATE REFUND SERIALIZER
# ==========================================

class CreateRefundSerializer(serializers.Serializer):

    payment_id = serializers.IntegerField()

    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01")
    )

    request_key = serializers.UUIDField()

    notes = serializers.CharField(
        required=False,
        allow_blank=True
    )

    def validate(self, attrs):

        payment_id = attrs["payment_id"]
        refund_amount = attrs["amount"]
        request_key = attrs["request_key"]

        # Get payment
        try:
            payment = Payment.objects.get(
                id=payment_id
            )
        except Payment.DoesNotExist:
            raise serializers.ValidationError({
                "payment_id": "Payment not found."
            })

        # Only captured payments can be refunded
        if payment.status != Payment.Status.CAPTURED:
            raise serializers.ValidationError({
                "payment_id": (
                    "Only captured payments can be refunded."
                )
            })

        # Check duplicate request key
        if Refund.objects.filter(
            request_key=request_key
        ).exists():
            raise serializers.ValidationError({
                "request_key": (
                    "This refund request has already been submitted."
                )
            })

        # Calculate previous refunds
        previous_refunds = (
            Refund.objects.filter(
                payment=payment,
                status__in=[
                    Refund.Status.CREATED,
                    Refund.Status.PROCESSED,
                ]
            ).aggregate(
                total=Sum("amount")
            )["total"]
            or Decimal("0.00")
        )

        remaining_amount = (
            payment.amount - previous_refunds
        )

        if refund_amount > remaining_amount:
            raise serializers.ValidationError({
                "amount": (
                    f"Maximum refundable amount is "
                    f"₹{remaining_amount}."
                )
            })

        attrs["payment"] = payment

        return attrs


# ==========================================
# REFUND HISTORY SERIALIZER
# ==========================================

class RefundSerializer(serializers.ModelSerializer):

    payment_id = serializers.IntegerField(
        source="payment.id",
        read_only=True
    )

    order_number = serializers.CharField(
        source="payment.order.order_number",
        read_only=True
    )

    class Meta:
        model = Refund

        fields = [
            "id",
            "payment_id",
            "order_number",
            "amount",
            "request_key",
            "provider_refund_id",
            "status",
            "notes",
            "failure_reason",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields
# ==========================================
# RETRY PAYMENT SERIALIZER
# ==========================================

class RetryPaymentSerializer(serializers.Serializer):

    order_id = serializers.IntegerField()

    def validate_order_id(self, value):

        user = self.context["request"].user

        try:
            order = Order.objects.get(
                id=value,
                customer=user
            )
        except Order.DoesNotExist:
            raise serializers.ValidationError(
                "Order not found or does not belong to you."
            )

        if order.status == "CANCELLED":
            raise serializers.ValidationError(
                "Payment retry is not allowed for cancelled orders."
            )

        if order.payment_status == "PAID":
            raise serializers.ValidationError(
                "This order has already been paid."
            )

        if order.payment_status == "REFUNDED":
            raise serializers.ValidationError(
                "This order has already been refunded."
            )

        if order.total_amount <= Decimal("0.00"):
            raise serializers.ValidationError(
                "Order amount must be greater than zero."
            )

        latest_payment = Payment.objects.filter(
            order=order
        ).order_by("-created_at", "-id").first()

        if not latest_payment:
            raise serializers.ValidationError(
                "No previous payment attempt was found."
            )

        if latest_payment.status != Payment.Status.FAILED:
            raise serializers.ValidationError(
                "Payment can only be retried after the previous attempt has failed."
            )

        return value
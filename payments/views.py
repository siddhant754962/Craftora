import hashlib
import hmac
import json
from decimal import Decimal

import razorpay

from django.conf import settings
from django.db import transaction, IntegrityError
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt

from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.parsers import BaseParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from orders.models import Order
from sellers.permissions import IsAdminUserRole

from notifications.services import (
    notify_sellers_new_paid_order,
    notify_customer_payment_success,
)

from .models import Payment, Refund
from .serializers import (
    CreatePaymentSerializer,
    VerifyPaymentSerializer,
    RetryPaymentSerializer,
    PaymentSerializer,
    CreateRefundSerializer,
    RefundSerializer,
)
from .services import process_razorpay_refund_event


# =========================================================
# RAZORPAY CLIENT
# =========================================================

def get_razorpay_client():

    if (
        not settings.RAZORPAY_KEY_ID
        or not settings.RAZORPAY_KEY_SECRET
    ):
        return None

    return razorpay.Client(
        auth=(
            settings.RAZORPAY_KEY_ID,
            settings.RAZORPAY_KEY_SECRET,
        )
    )


def get_order_amount(order):

    amount_rupees = Decimal(str(order.total_amount))
    amount_paise = int(amount_rupees * 100)

    return amount_rupees, amount_paise


def razorpay_checkout_response(order, payment, razorpay_order, message):

    amount_rupees, amount_paise = get_order_amount(order)

    return {
        "message": message,
        "payment_id": payment.id,
        "order_id": order.id,
        "order_number": str(order.order_number),
        "razorpay_order_id": razorpay_order["id"],
        "razorpay_key_id": settings.RAZORPAY_KEY_ID,
        "amount": amount_paise,
        "amount_rupees": str(amount_rupees),
        "currency": "INR",
        "payment": PaymentSerializer(payment).data,
    }


# =========================================================
# CREATE RAZORPAY ORDER - FIRST PAYMENT
# =========================================================

class CreateRazorpayOrderView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = CreatePaymentSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        order_id = serializer.validated_data["order_id"]

        client = get_razorpay_client()

        if client is None:
            return Response(
                {"error": "Razorpay credentials are not configured."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        try:

            with transaction.atomic():

                order = get_object_or_404(
                    Order.objects.select_for_update(),
                    id=order_id,
                    customer=request.user,
                )

                if order.status == "CANCELLED":
                    return Response(
                        {"error": "Cancelled order cannot be paid."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if order.payment_status == "PAID":
                    return Response(
                        {"error": "This order has already been paid."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if order.payment_method != "RAZORPAY":
                    return Response(
                        {
                            "error": (
                                "Razorpay payment is not enabled "
                                "for this order."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                existing_payment = Payment.objects.filter(
                    order=order,
                ).order_by("-created_at").first()

                if existing_payment:

                    if existing_payment.status == Payment.Status.FAILED:
                        return Response(
                            {
                                "error": (
                                    "Previous payment failed. "
                                    "Please use the retry payment option."
                                )
                            },
                            status=status.HTTP_400_BAD_REQUEST,
                        )

                    if existing_payment.status == Payment.Status.CAPTURED:
                        return Response(
                            {"error": "Order payment is already completed."},
                            status=status.HTTP_400_BAD_REQUEST,
                        )

                    return Response(
                        {
                            "error": (
                                "A payment attempt already exists. "
                                "Please complete or check that payment "
                                "before creating another one."
                            )
                        },
                        status=status.HTTP_409_CONFLICT,
                    )

                amount_rupees, amount_paise = get_order_amount(order)

                if amount_paise <= 0:
                    return Response(
                        {"error": "Invalid payment amount."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                try:

                    razorpay_order = client.order.create(
                        data={
                            "amount": amount_paise,
                            "currency": "INR",
                            "receipt": str(order.order_number)[:40],
                            "notes": {
                                "craftora_order_id": str(order.id),
                                "customer_id": str(request.user.id),
                            },
                        }
                    )

                except Exception:
                    return Response(
                        {
                            "error": (
                                "Unable to create Razorpay order. "
                                "Please try again."
                            )
                        },
                        status=status.HTTP_502_BAD_GATEWAY,
                    )

                payment = Payment.objects.create(
                    order=order,
                    provider=Payment.Provider.RAZORPAY,
                    amount=amount_rupees,
                    currency="INR",
                    status=Payment.Status.CREATED,
                    provider_order_id=razorpay_order["id"],
                )

            return Response(
                razorpay_checkout_response(
                    order,
                    payment,
                    razorpay_order,
                    "Razorpay order created successfully.",
                ),
                status=status.HTTP_201_CREATED,
            )

        except Exception:
            return Response(
                {"error": "Unable to create payment order."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


# =========================================================
# RETRY RAZORPAY PAYMENT
# =========================================================

class RetryRazorpayPaymentView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = RetryPaymentSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        order_id = serializer.validated_data["order_id"]

        client = get_razorpay_client()

        if client is None:
            return Response(
                {"error": "Razorpay credentials are not configured."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        try:

            with transaction.atomic():

                order = get_object_or_404(
                    Order.objects.select_for_update(),
                    id=order_id,
                    customer=request.user,
                )

                if order.status == "CANCELLED":
                    return Response(
                        {"error": "Cancelled order cannot be paid."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if order.payment_status == "PAID":
                    return Response(
                        {"error": "Order is already paid."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if order.payment_method != "RAZORPAY":
                    return Response(
                        {"error": "This order is not a Razorpay order."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                latest_payment = Payment.objects.filter(
                    order=order,
                ).order_by("-created_at").first()

                if not latest_payment:
                    return Response(
                        {
                            "error": (
                                "No previous payment attempt found. "
                                "Please create a new payment instead."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if latest_payment.status != Payment.Status.FAILED:
                    return Response(
                        {
                            "error": (
                                "Only failed payments can be retried. "
                                "Please check the existing payment status."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                amount_rupees, amount_paise = get_order_amount(order)

                if amount_paise <= 0:
                    return Response(
                        {"error": "Invalid payment amount."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                try:

                    razorpay_order = client.order.create(
                        data={
                            "amount": amount_paise,
                            "currency": "INR",
                            "receipt": str(order.order_number)[:40],
                            "notes": {
                                "craftora_order_id": str(order.id),
                                "customer_id": str(request.user.id),
                                "payment_retry": "true",
                            },
                        }
                    )

                except Exception:
                    return Response(
                        {
                            "error": (
                                "Unable to retry payment. "
                                "Please try again later."
                            )
                        },
                        status=status.HTTP_502_BAD_GATEWAY,
                    )

                payment = Payment.objects.create(
                    order=order,
                    provider=Payment.Provider.RAZORPAY,
                    amount=amount_rupees,
                    currency="INR",
                    status=Payment.Status.CREATED,
                    provider_order_id=razorpay_order["id"],
                )

            return Response(
                razorpay_checkout_response(
                    order,
                    payment,
                    razorpay_order,
                    "New payment retry order created successfully.",
                ),
                status=status.HTTP_201_CREATED,
            )

        except Exception:
            return Response(
                {"error": "Unable to process payment retry."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )



# =========================================================
# RECONCILE RAZORPAY PAYMENT AFTER CHECKOUT DISMISS
# =========================================================


# =========================================================
# RECONCILE RAZORPAY PAYMENT AFTER CHECKOUT DISMISS
# =========================================================

class ReconcileRazorpayPaymentView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        order_id = request.data.get("order_id")

        if not order_id:
            return Response(
                {"error": "Order ID is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        order = get_object_or_404(
            Order,
            id=order_id,
            customer=request.user,
        )

        if order.payment_status == "PAID":
            return Response({
                "status": "CAPTURED",
                "message": "Order is already paid.",
                "retry_allowed": False,
            })

        if order.status == "CANCELLED":
            return Response(
                {"error": "Cancelled order cannot be paid."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        payment = Payment.objects.filter(
            order=order,
            provider=Payment.Provider.RAZORPAY,
        ).order_by("-created_at", "-id").first()

        if not payment:
            return Response({
                "status": "NO_PAYMENT",
                "message": "No payment attempt found.",
                "retry_allowed": True,
            })

        if payment.status == Payment.Status.REFUNDED:
            return Response({
                "status": "REFUNDED",
                "message": "Payment has been refunded.",
                "retry_allowed": False,
            })

        client = get_razorpay_client()

        if client is None:
            return Response(
                {"error": "Razorpay credentials are not configured."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        if not payment.provider_order_id:
            return Response(
                {"error": "Razorpay order ID is missing."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:

            razorpay_order = client.order.fetch(
                payment.provider_order_id
            )

            razorpay_payments = client.order.payments(
                payment.provider_order_id
            )

            payment_items = razorpay_payments.get("items", [])

            attempts = int(
                razorpay_order.get("attempts", len(payment_items))
            )

        except Exception:
            return Response(
                {
                    "error": (
                        "Unable to verify payment status with Razorpay. "
                        "Please refresh and try again."
                    )
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        # -------------------------------------------------
        # NO PAYMENT ATTEMPT
        # -------------------------------------------------

        if attempts == 0 and not payment_items:

            with transaction.atomic():

                locked_payment = Payment.objects.select_for_update().get(
                    pk=payment.pk
                )

                if locked_payment.status == Payment.Status.CREATED:

                    locked_payment.status = Payment.Status.FAILED
                    locked_payment.failure_reason = (
                        "Checkout closed without a payment attempt."
                    )

                    locked_payment.save(
                        update_fields=[
                            "status",
                            "failure_reason",
                            "updated_at",
                        ]
                    )

            return Response({
                "status": "FAILED",
                "message": "No payment attempt was made.",
                "retry_allowed": True,
            })

        # -------------------------------------------------
        # FIND ACTUAL PROVIDER PAYMENT
        # -------------------------------------------------

        captured_item = next(
            (
                item for item in payment_items
                if item.get("status") == "captured"
            ),
            None,
        )

        authorized_item = next(
            (
                item for item in payment_items
                if item.get("status") == "authorized"
            ),
            None,
        )

        pending_item = next(
            (
                item for item in payment_items
                if item.get("status") in ("created", "pending")
            ),
            None,
        )

        # -------------------------------------------------
        # CAPTURED PAYMENT
        # -------------------------------------------------

        if captured_item:

            razorpay_payment_id = captured_item.get("id")

            if not razorpay_payment_id:
                return Response(
                    {"error": "Razorpay payment ID is missing."},
                    status=status.HTTP_502_BAD_GATEWAY,
                )

            try:
                provider_payment = client.payment.fetch(
                    razorpay_payment_id
                )
            except Exception:
                return Response(
                    {"error": "Unable to verify captured payment."},
                    status=status.HTTP_502_BAD_GATEWAY,
                )

            expected_amount = int(
                Decimal(str(order.total_amount)) * 100
            )

            if (
                provider_payment.get("order_id")
                != payment.provider_order_id
                or provider_payment.get("amount") != expected_amount
                or provider_payment.get("currency") != "INR"
                or provider_payment.get("status") != "captured"
            ):
                return Response(
                    {"error": "Captured payment validation failed."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            try:

                with transaction.atomic():

                    locked_order = Order.objects.select_for_update().get(
                        pk=order.pk
                    )

                    locked_payment = Payment.objects.select_for_update().get(
                        pk=payment.pk
                    )

                    if locked_payment.status == Payment.Status.REFUNDED:
                        return Response({
                            "status": "REFUNDED",
                            "retry_allowed": False,
                        })

                    if (
                        locked_payment.provider_payment_id
                        and locked_payment.provider_payment_id
                        != razorpay_payment_id
                    ):
                        return Response(
                            {"error": "Payment ID mismatch."},
                            status=status.HTTP_400_BAD_REQUEST,
                        )

                    already_paid = (
                        locked_order.payment_status == "PAID"
                    )

                    locked_payment.provider_payment_id = (
                        razorpay_payment_id
                    )

                    locked_payment.status = Payment.Status.CAPTURED
                    locked_payment.failure_reason = ""

                    locked_payment.save(
                        update_fields=[
                            "provider_payment_id",
                            "status",
                            "failure_reason",
                            "updated_at",
                        ]
                    )

                    if not already_paid:

                        locked_order.payment_status = "PAID"

                        locked_order.save(
                            update_fields=["payment_status"]
                        )

                        transaction.on_commit(
                            lambda order_id=locked_order.pk:
                                notify_sellers_new_paid_order(
                                    Order.objects.get(pk=order_id)
                                ),
                            robust=True,
                        )

                        transaction.on_commit(
                            lambda order_id=locked_order.pk:
                                notify_customer_payment_success(
                                    Order.objects.get(pk=order_id)
                                ),
                            robust=True,
                        )

            except Exception:
                return Response(
                    {"error": "Unable to synchronize captured payment."},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

            return Response({
                "status": "CAPTURED",
                "message": "Payment successfully confirmed.",
                "retry_allowed": False,
            })

        # -------------------------------------------------
        # AUTHORIZED PAYMENT
        # -------------------------------------------------

        if authorized_item:

            razorpay_payment_id = authorized_item.get("id")

            with transaction.atomic():

                locked_payment = Payment.objects.select_for_update().get(
                    pk=payment.pk
                )

                if locked_payment.status not in (
                    Payment.Status.CAPTURED,
                    Payment.Status.REFUNDED,
                ):

                    locked_payment.provider_payment_id = (
                        razorpay_payment_id
                    )

                    locked_payment.status = Payment.Status.AUTHORIZED

                    locked_payment.save(
                        update_fields=[
                            "provider_payment_id",
                            "status",
                            "updated_at",
                        ]
                    )

            return Response({
                "status": "AUTHORIZED",
                "message": "Payment is authorized and awaiting capture.",
                "retry_allowed": False,
            })

        # -------------------------------------------------
        # PENDING PAYMENT
        # -------------------------------------------------

        if pending_item:

            return Response({
                "status": payment.status,
                "message": "Payment is still being processed.",
                "retry_allowed": False,
            })

        # -------------------------------------------------
        # ALL ATTEMPTS FAILED
        # -------------------------------------------------

        provider_statuses = [
            str(item.get("status", "")).lower()
            for item in payment_items
        ]

        if provider_statuses and all(
            item == "failed" for item in provider_statuses
        ):

            with transaction.atomic():

                locked_payment = Payment.objects.select_for_update().get(
                    pk=payment.pk
                )

                if locked_payment.status not in (
                    Payment.Status.CAPTURED,
                    Payment.Status.REFUNDED,
                ):

                    locked_payment.status = Payment.Status.FAILED

                    locked_payment.failure_reason = (
                        "All Razorpay payment attempts failed."
                    )

                    locked_payment.save(
                        update_fields=[
                            "status",
                            "failure_reason",
                            "updated_at",
                        ]
                    )

            return Response({
                "status": "FAILED",
                "message": "Payment failed. You can retry.",
                "retry_allowed": True,
            })

        # -------------------------------------------------
        # UNKNOWN STATUS - NEVER ALLOW UNSAFE RETRY
        # -------------------------------------------------

        return Response({
            "status": payment.status,
            "message": "Payment status could not be confirmed.",
            "retry_allowed": False,
        })



# =========================================================
# VERIFY RAZORPAY PAYMENT
# =========================================================

class VerifyRazorpayPaymentView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = VerifyPaymentSerializer(
            data=request.data,
        )

        serializer.is_valid(raise_exception=True)

        razorpay_order_id = serializer.validated_data[
            "razorpay_order_id"
        ]

        razorpay_payment_id = serializer.validated_data[
            "razorpay_payment_id"
        ]

        razorpay_signature = serializer.validated_data[
            "razorpay_signature"
        ]

        payment = get_object_or_404(
            Payment.objects.select_related("order"),
            provider_order_id=razorpay_order_id,
            order__customer=request.user,
        )

        if payment.status == Payment.Status.CAPTURED:

            if payment.provider_payment_id == razorpay_payment_id:
                return Response(
                    {
                        "message": "Payment already verified.",
                        "payment": PaymentSerializer(payment).data,
                    },
                    status=status.HTTP_200_OK,
                )

            return Response(
                {"error": "This payment has already been captured."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if payment.status not in (
            Payment.Status.CREATED,
            Payment.Status.AUTHORIZED,
        ):
            return Response(
                {"error": "This payment attempt cannot be verified."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        client = get_razorpay_client()

        if client is None:
            return Response(
                {"error": "Razorpay credentials are not configured."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        try:

            client.utility.verify_payment_signature(
                {
                    "razorpay_order_id": razorpay_order_id,
                    "razorpay_payment_id": razorpay_payment_id,
                    "razorpay_signature": razorpay_signature,
                }
            )

        except razorpay.errors.SignatureVerificationError:
            return Response(
                {"error": "Invalid Razorpay payment signature."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except Exception:
            return Response(
                {"error": "Unable to verify payment at this time."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        with transaction.atomic():

            payment = Payment.objects.select_for_update().get(
                id=payment.id,
            )

            if payment.status == Payment.Status.CAPTURED:

                if payment.provider_payment_id == razorpay_payment_id:
                    return Response(
                        {
                            "message": "Payment already verified.",
                            "payment": PaymentSerializer(payment).data,
                        },
                        status=status.HTTP_200_OK,
                    )

                return Response(
                    {"error": "Payment already captured."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if payment.status not in (
                Payment.Status.CREATED,
                Payment.Status.AUTHORIZED,
            ):
                return Response(
                    {"error": "Payment attempt is no longer valid."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if (
                payment.provider_payment_id
                and payment.provider_payment_id != razorpay_payment_id
            ):
                return Response(
                    {"error": "Payment ID mismatch."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            payment.provider_payment_id = razorpay_payment_id
            payment.provider_signature = razorpay_signature
            payment.status = Payment.Status.AUTHORIZED

            payment.save(
                update_fields=[
                    "provider_payment_id",
                    "provider_signature",
                    "status",
                    "updated_at",
                ]
            )

        return Response(
            {
                "message": "Payment signature verified successfully.",
                "payment": PaymentSerializer(payment).data,
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
# CAPTURE RAZORPAY PAYMENT
# =========================================================

class CaptureRazorpayPaymentView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        razorpay_order_id = request.data.get("razorpay_order_id")
        razorpay_payment_id = request.data.get("razorpay_payment_id")

        if not razorpay_order_id or not razorpay_payment_id:
            return Response(
                {
                    "error": (
                        "Razorpay order ID and payment ID are required."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        client = get_razorpay_client()

        if client is None:
            return Response(
                {"error": "Razorpay credentials are not configured."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        try:

            with transaction.atomic():

                payment = get_object_or_404(
                    Payment.objects.select_for_update(),
                    provider_order_id=razorpay_order_id,
                    order__customer=request.user,
                )

                order = Order.objects.select_for_update().get(
                    id=payment.order_id,
                )

                if payment.provider_payment_id != razorpay_payment_id:
                    return Response(
                        {"error": "Payment ID does not match verified payment."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if payment.status == Payment.Status.CAPTURED:
                    return Response(
                        {
                            "message": "Payment is already captured.",
                            "payment": PaymentSerializer(payment).data,
                            "order_payment_status": order.payment_status,
                        },
                        status=status.HTTP_200_OK,
                    )

                if payment.status != Payment.Status.AUTHORIZED:
                    return Response(
                        {
                            "error": (
                                "Payment must be authorized before capture."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if order.payment_status == "PAID":
                    return Response(
                        {"error": "This order has already been paid."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if order.status == "CANCELLED":
                    return Response(
                        {
                            "error": (
                                "Cannot capture payment for a cancelled order."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                razorpay_payment = client.payment.fetch(
                    razorpay_payment_id,
                )

                if razorpay_payment.get("order_id") != razorpay_order_id:
                    return Response(
                        {"error": "Razorpay order ID mismatch."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                expected_amount = int(
                    Decimal(str(order.total_amount)) * 100
                )

                if razorpay_payment.get("amount") != expected_amount:
                    return Response(
                        {"error": "Payment amount mismatch."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if razorpay_payment.get("currency") != "INR":
                    return Response(
                        {"error": "Payment currency mismatch."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if razorpay_payment.get("status") == "authorized":

                    razorpay_payment = client.payment.capture(
                        razorpay_payment_id,
                        expected_amount,
                    )

                if razorpay_payment.get("status") != "captured":
                    return Response(
                        {
                            "error": (
                                "Razorpay has not confirmed payment capture."
                            ),
                            "razorpay_status": razorpay_payment.get("status"),
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                payment.status = Payment.Status.CAPTURED

                payment.save(
                    update_fields=[
                        "status",
                        "updated_at",
                    ]
                )

                order.payment_status = "PAID"

                order.save(
                    update_fields=["payment_status"],
                )

                transaction.on_commit(
                    lambda order_id=order.pk: notify_sellers_new_paid_order(
                        Order.objects.get(pk=order_id)
                    ),
                    robust=True,
                )

                transaction.on_commit(
                    lambda order_id=order.pk: notify_customer_payment_success(
                        Order.objects.get(pk=order_id)
                    ),
                    robust=True,
                )

            return Response(
                {
                    "message": "Payment captured successfully.",
                    "payment": PaymentSerializer(payment).data,
                    "order_payment_status": order.payment_status,
                },
                status=status.HTTP_200_OK,
            )

        except Exception:
            return Response(
                {
                    "error": (
                        "Unable to confirm or capture payment. "
                        "Please check Razorpay payment status."
                    )
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )


# =========================================================
# RAZORPAY WEBHOOK
# =========================================================

@method_decorator(csrf_exempt, name="dispatch")
class RazorpayWebhookView(APIView):

    authentication_classes = []
    permission_classes = []
    parser_classes = [BaseParser]

    def post(self, request):

        raw_body = request.body

        received_signature = request.headers.get(
            "X-Razorpay-Signature"
        )

        webhook_secret = settings.RAZORPAY_WEBHOOK_SECRET

        if not webhook_secret or not received_signature:
            return Response(
                {"error": "Webhook configuration or signature missing."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        expected_signature = hmac.new(
            webhook_secret.encode("utf-8"),
            raw_body,
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(
            expected_signature,
            received_signature,
        ):
            return Response(
                {"error": "Invalid webhook signature."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:

            payload = json.loads(
                raw_body.decode("utf-8")
            )

        except (json.JSONDecodeError, UnicodeDecodeError):
            return Response(
                {"error": "Invalid webhook payload."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        event = payload.get("event")

        # -------------------------------------------------
        # REFUND EVENTS
        # -------------------------------------------------

        if event in (
            "refund.processed",
            "refund.failed",
        ):

            refund_entity = (
                payload.get("payload", {})
                .get("refund", {})
                .get("entity", {})
            )

            if not refund_entity:
                return Response(
                    {"error": "Refund entity missing."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            try:

                processed = process_razorpay_refund_event(
                    event,
                    refund_entity,
                )

            except Exception:
                return Response(
                    {"error": "Unable to process refund webhook."},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

            if not processed:
                return Response(
                    {"message": "Refund event could not be matched."},
                    status=status.HTTP_200_OK,
                )

            return Response(
                {"message": "Refund webhook processed successfully."},
                status=status.HTTP_200_OK,
            )

        # -------------------------------------------------
        # PAYMENT EVENTS
        # -------------------------------------------------

        payment_entity = (
            payload.get("payload", {})
            .get("payment", {})
            .get("entity", {})
        )

        if not payment_entity:
            return Response(
                {"message": "No payment entity found."},
                status=status.HTTP_200_OK,
            )

        razorpay_order_id = payment_entity.get("order_id")
        razorpay_payment_id = payment_entity.get("id")

        if not razorpay_order_id or not razorpay_payment_id:
            return Response(
                {"message": "Payment identifiers missing."},
                status=status.HTTP_200_OK,
            )

        try:

            with transaction.atomic():

                payment = Payment.objects.select_for_update().get(
                    provider_order_id=razorpay_order_id,
                )

                order = Order.objects.select_for_update().get(
                    id=payment.order_id,
                )

                # -----------------------------------------
                # PAYMENT CAPTURED
                # -----------------------------------------

                if event == "payment.captured":

                    if payment.provider_payment_id not in (
                        None,
                        razorpay_payment_id,
                    ):
                        return Response(
                            {"error": "Payment ID mismatch."},
                            status=status.HTTP_400_BAD_REQUEST,
                        )

                    expected_amount = int(
                        Decimal(str(payment.amount)) * 100
                    )

                    if payment_entity.get("amount") != expected_amount:
                        return Response(
                            {"error": "Payment amount mismatch."},
                            status=status.HTTP_400_BAD_REQUEST,
                        )

                    if payment_entity.get("currency") != payment.currency:
                        return Response(
                            {"error": "Payment currency mismatch."},
                            status=status.HTTP_400_BAD_REQUEST,
                        )

                    if order.payment_status != "PAID":

                        payment.status = Payment.Status.CAPTURED
                        payment.provider_payment_id = razorpay_payment_id

                        payment.save(
                            update_fields=[
                                "status",
                                "provider_payment_id",
                                "updated_at",
                            ]
                        )

                        order.payment_status = "PAID"

                        order.save(
                            update_fields=["payment_status"],
                        )

                        transaction.on_commit(
                            lambda order_id=order.pk: notify_sellers_new_paid_order(
                                Order.objects.get(pk=order_id)
                            ),
                            robust=True,
                        )

                        transaction.on_commit(
                            lambda order_id=order.pk: notify_customer_payment_success(
                                Order.objects.get(pk=order_id)
                            ),
                            robust=True,
                        )

                # -----------------------------------------
                # PAYMENT FAILED
                # -----------------------------------------

                elif event == "payment.failed":

                    if payment.status not in (
                        Payment.Status.CAPTURED,
                        Payment.Status.REFUNDED,
                    ):

                        if payment.provider_payment_id in (
                            None,
                            razorpay_payment_id,
                        ):

                            payment.status = Payment.Status.FAILED

                            payment.provider_payment_id = (
                                razorpay_payment_id
                            )

                            payment.failure_reason = (
                                payment_entity.get(
                                    "error_description",
                                    "",
                                )
                            )

                            payment.save(
                                update_fields=[
                                    "status",
                                    "provider_payment_id",
                                    "failure_reason",
                                    "updated_at",
                                ]
                            )

                # -----------------------------------------
                # PAYMENT AUTHORIZED
                # -----------------------------------------

                elif event == "payment.authorized":

                    if payment.status in (
                        Payment.Status.CREATED,
                        Payment.Status.AUTHORIZED,
                    ):

                        if payment.provider_payment_id not in (
                            None,
                            razorpay_payment_id,
                        ):
                            return Response(
                                {"error": "Payment ID mismatch."},
                                status=status.HTTP_400_BAD_REQUEST,
                            )

                        payment.status = Payment.Status.AUTHORIZED

                        payment.provider_payment_id = (
                            razorpay_payment_id
                        )

                        payment.save(
                            update_fields=[
                                "status",
                                "provider_payment_id",
                                "updated_at",
                            ]
                        )

                else:
                    return Response(
                        {"message": "Event ignored."},
                        status=status.HTTP_200_OK,
                    )

        except Payment.DoesNotExist:
            return Response(
                {"message": "Payment record not found."},
                status=status.HTTP_200_OK,
            )

        return Response(
            {"message": "Webhook processed successfully."},
            status=status.HTTP_200_OK,
        )


# =========================================================
# CREATE RAZORPAY REFUND
# =========================================================

class CreateRazorpayRefundView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsAdminUserRole,
    ]

    def post(self, request):

        serializer = CreateRefundSerializer(
            data=request.data,
        )

        serializer.is_valid(raise_exception=True)

        payment = serializer.validated_data["payment"]
        amount = serializer.validated_data["amount"]
        request_key = serializer.validated_data["request_key"]
        notes = serializer.validated_data.get("notes", "")

        try:

            with transaction.atomic():

                locked_payment = Payment.objects.select_for_update().get(
                    pk=payment.pk,
                )

                existing_refund = Refund.objects.filter(
                    request_key=request_key,
                ).first()

                if existing_refund:
                    return Response(
                        {
                            "message": "Duplicate refund request.",
                            "refund": RefundSerializer(
                                existing_refund
                            ).data,
                        },
                        status=status.HTTP_409_CONFLICT,
                    )

                previous_refunds = sum(
                    Refund.objects.filter(
                        payment=locked_payment,
                        status__in=[
                            Refund.Status.CREATED,
                            Refund.Status.PROCESSED,
                        ],
                    ).values_list("amount", flat=True),
                    start=Decimal("0.00"),
                )

                remaining_amount = (
                    locked_payment.amount - previous_refunds
                )

                if amount > remaining_amount:
                    return Response(
                        {
                            "error": (
                                f"Maximum refundable amount is "
                                f"₹{remaining_amount}."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if locked_payment.status != Payment.Status.CAPTURED:
                    return Response(
                        {
                            "error": (
                                "Only captured payments can be refunded."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                refund = Refund.objects.create(
                    payment=locked_payment,
                    amount=amount,
                    request_key=request_key,
                    notes=notes,
                    status=Refund.Status.CREATED,
                )

        except IntegrityError:

            existing_refund = Refund.objects.filter(
                request_key=request_key,
            ).first()

            if existing_refund:
                return Response(
                    {
                        "message": "Duplicate refund request.",
                        "refund": RefundSerializer(existing_refund).data,
                    },
                    status=status.HTTP_409_CONFLICT,
                )

            raise

        try:

            client = get_razorpay_client()

            if client is None:
                raise Exception(
                    "Razorpay credentials are not configured."
                )

            refund_data = {
                "amount": int(amount * 100),
                "notes": {
                    "request_key": str(request_key),
                    "admin_notes": notes,
                },
            }

            razorpay_refund = client.payment.refund(
                locked_payment.provider_payment_id,
                refund_data,
            )

            provider_status = (
                razorpay_refund.get("status", "").lower()
            )

            refund.provider_refund_id = razorpay_refund.get("id")

            if provider_status == "processed":
                refund.status = Refund.Status.PROCESSED

            elif provider_status == "failed":
                refund.status = Refund.Status.FAILED
                refund.failure_reason = razorpay_refund.get(
                    "error_description",
                    "Refund failed.",
                )

            else:
                refund.status = Refund.Status.CREATED

            refund.save(
                update_fields=[
                    "provider_refund_id",
                    "status",
                    "failure_reason",
                    "updated_at",
                ]
            )

            return Response(
                {
                    "message": "Refund request submitted.",
                    "refund": RefundSerializer(refund).data,
                },
                status=status.HTTP_201_CREATED,
            )

        except Exception as exc:

            refund.failure_reason = str(exc)

            refund.save(
                update_fields=[
                    "failure_reason",
                    "updated_at",
                ]
            )

            return Response(
                {
                    "error": "Refund provider processing failed.",
                    "refund": RefundSerializer(refund).data,
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )


# =========================================================
# REFUND HISTORY
# =========================================================

class RefundHistoryView(ListAPIView):

    permission_classes = [IsAuthenticated]
    serializer_class = RefundSerializer

    def get_queryset(self):

        user = self.request.user

        queryset = Refund.objects.select_related(
            "payment",
            "payment__order",
            "payment__order__customer",
        )

        if user.is_superuser or user.role == "ADMIN":
            pass

        else:
            queryset = queryset.filter(
                payment__order__customer=user,
            )

        payment_id = self.request.query_params.get("payment_id")
        order_id = self.request.query_params.get("order_id")
        refund_status = self.request.query_params.get("status")

        if payment_id:
            queryset = queryset.filter(
                payment_id=payment_id,
            )

        if order_id:
            queryset = queryset.filter(
                payment__order_id=order_id,
            )

        if refund_status:
            queryset = queryset.filter(
                status=refund_status.upper(),
            )

        return queryset.order_by("-created_at")
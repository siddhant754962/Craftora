
from decimal import Decimal

from django.db import transaction
from django.db.models import Sum

from orders.models import Order
from .models import Payment, Refund


@transaction.atomic
def process_razorpay_refund_event(event, refund_entity):
    """
    Process Razorpay refund.processed and refund.failed webhook events.

    Validates refund ID, payment ID and amount before updating records.
    Supports partial and full refunds.
    """

    # Only handle supported refund events
    if event not in ("refund.processed", "refund.failed"):
        return False

    razorpay_refund_id = refund_entity.get("id")
    razorpay_payment_id = refund_entity.get("payment_id")

    if not razorpay_refund_id or not razorpay_payment_id:
        return False

    # Lock refund record
    try:
        refund = Refund.objects.select_for_update().get(
            provider_refund_id=razorpay_refund_id
        )
    except Refund.DoesNotExist:
        return False

    # Lock related payment
    payment = Payment.objects.select_for_update().get(
        id=refund.payment_id
    )

    # Verify refund belongs to the correct payment
    if payment.provider_payment_id != razorpay_payment_id:
        return False

    # Verify refund amount
    expected_amount = int(refund.amount * 100)

    if refund_entity.get("amount") != expected_amount:
        return False

    # --------------------------------------------------
    # SUCCESSFUL REFUND
    # --------------------------------------------------
    if event == "refund.processed":

        # Update refund only if not already processed
        if refund.status != Refund.Status.PROCESSED:

            refund.status = Refund.Status.PROCESSED
            refund.failure_reason = ""

            refund.save(
                update_fields=[
                    "status",
                    "failure_reason",
                    "updated_at",
                ]
            )

        # Calculate total successfully processed refunds
        processed_total = payment.refunds.filter(
            status=Refund.Status.PROCESSED
        ).aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")

        # Mark payment refunded only after full refund
        if processed_total >= payment.amount:

            payment.status = Payment.Status.REFUNDED

            payment.save(
                update_fields=[
                    "status",
                    "updated_at",
                ]
            )

            # Lock related order
            order = Order.objects.select_for_update().get(
                id=payment.order_id
            )

            # Check whether another captured payment exists
            other_captured_payment = Payment.objects.filter(
                order=order,
                status=Payment.Status.CAPTURED
            ).exclude(
                id=payment.id
            ).exists()

            # Mark order refunded only when no other
            # captured payment exists
            if not other_captured_payment:

                order.payment_status = "REFUNDED"

                order.save(
                    update_fields=[
                        "payment_status",
                    ]
                )

    # --------------------------------------------------
    # FAILED REFUND
    # --------------------------------------------------
    elif event == "refund.failed":

        # Do not overwrite an already processed refund
        if refund.status != Refund.Status.PROCESSED:

            refund.status = Refund.Status.FAILED

            refund.failure_reason = (
                refund_entity.get("error_description", "")
            )

            refund.save(
                update_fields=[
                    "status",
                    "failure_reason",
                    "updated_at",
                ]
            )

    return True

from django.urls import path

from .views import (
    CreateRazorpayOrderView,
    RetryRazorpayPaymentView,
    VerifyRazorpayPaymentView,
    CaptureRazorpayPaymentView,
    RazorpayWebhookView,
    CreateRazorpayRefundView,
    RefundHistoryView,
)
from .views import (
    ReconcileRazorpayPaymentView,
)

urlpatterns = [

    path(
        "create-order/",
        CreateRazorpayOrderView.as_view(),
        name="create-razorpay-order"
    ),

    path(
        "retry/",
        RetryRazorpayPaymentView.as_view(),
        name="retry-razorpay-payment"
    ),

    path(
        "verify/",
        VerifyRazorpayPaymentView.as_view(),
        name="verify-razorpay-payment"
    ),

    path(
        "capture/",
        CaptureRazorpayPaymentView.as_view(),
        name="capture-razorpay-payment"
    ),

    path(
        "webhook/",
        RazorpayWebhookView.as_view(),
        name="razorpay-webhook"
    ),

    path(
        "refunds/create/",
        CreateRazorpayRefundView.as_view(),
        name="create-razorpay-refund"
    ),

    path(
        "refunds/",
        RefundHistoryView.as_view(),
        name="refund-history"
    ),
    path(
    "reconcile/",
    ReconcileRazorpayPaymentView.as_view(),
    name="reconcile-razorpay-payment",
),
]
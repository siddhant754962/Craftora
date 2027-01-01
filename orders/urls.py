
from django.urls import path
from . import views

from .views import (
    CustomerOrderListView,
    CustomerOrderDetailView,
    CustomerOrderNumberDetailView,
    CustomerOrderCancelView,
    CustomerOrderTrackingView,
    AdminOrderListView,
    AdminOrderDetailView,
    AdminOrderAnalyticsView,
    SellerOrderListView,
    SellerOrderDetailView,
    SellerFulfillmentListView,
    SellerFulfillmentDetailView,
    SellerFulfillmentCancelView,
    CheckoutView,
    checkout_page,
)

urlpatterns = [
    # Customer APIs
    path("", CustomerOrderListView.as_view(), name="customer-order-list"),
    path("<int:pk>/", CustomerOrderDetailView.as_view(), name="customer-order-detail"),
    path("<int:pk>/cancel/", CustomerOrderCancelView.as_view(), name="customer-order-cancel"),
    path("<int:pk>/tracking/", CustomerOrderTrackingView.as_view(), name="customer-order-tracking"),

    # Admin APIs
    path("admin/", AdminOrderListView.as_view(), name="admin-order-list"),
    path("admin/<int:pk>/", AdminOrderDetailView.as_view(), name="admin-order-detail"),
    path("admin/analytics/", AdminOrderAnalyticsView.as_view(), name="admin-order-analytics"),

    # Seller order APIs
    path("seller/", SellerOrderListView.as_view(), name="seller-order-list"),
    path("seller/<int:pk>/", SellerOrderDetailView.as_view(), name="seller-order-detail"),

    # Seller fulfillment APIs
    path("seller/fulfillments/", SellerFulfillmentListView.as_view(), name="seller-fulfillment-list"),
    path("seller/fulfillments/<int:pk>/", SellerFulfillmentDetailView.as_view(), name="seller-fulfillment-detail"),
    path("seller/fulfillments/<int:pk>/cancel/", SellerFulfillmentCancelView.as_view(), name="seller-fulfillment-cancel"),

    # Checkout
    path("checkout/", CheckoutView.as_view(), name="checkout"),
    path("checkout-page/", checkout_page, name="checkout-page"),

    # Customer frontend pages
    path("my-orders/", views.my_orders_page, name="my-orders-page"),
    path("detail/<uuid:order_id>/", views.order_detail_page, name="order-detail-page"),
    path("detail-api/<uuid:order_id>/", CustomerOrderNumberDetailView.as_view(), name="customer-order-number-detail"),
    path("tracking-page/<uuid:order_id>/", views.order_tracking_page, name="order-tracking-page"),
    path(
    "seller/orders-page/",
    views.seller_orders_page,
    name="seller-orders-page"
),
]

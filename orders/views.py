from django.shortcuts import render
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError
from .models import Order
from .serializers import OrderSerializer
from sellers.permissions import IsAdminUserRole
from .serializers import SellerOrderSerializer
from .permissions import IsApprovedArtist
from .models import SellerOrder
from .serializers import SellerFulfillmentSerializer
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.db.models import Q

from django.db.models import Count, Sum, Avg, Q
from django.db.models.functions import TruncMonth
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from sellers.permissions import IsAdminUserRole

from .services import (
    cancel_customer_order,
    cancel_seller_fulfillment,
)
from .serializers import OrderTrackingSerializer
from django.db import transaction

from rest_framework import status
from rest_framework.response import Response

from .services import (
    change_order_status,
    change_payment_status,
)
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from .serializers import CheckoutSerializer, OrderSerializer
from .checkout import create_order_from_cart

from .serializers import OrderTrackingSerializer


def get_optimized_orders():
    return (
        Order.objects
        .select_related("customer")
        .prefetch_related(
            "items",
            "items__product",
            "items__artist",
        )
        .order_by("-created_at")
    )


# ==========================================
# CUSTOMER ORDER VIEWS
# ==========================================

class CustomerOrderListView(generics.ListAPIView):
    """
    List orders belonging to the logged-in customer.
    """

    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return get_optimized_orders().filter(
            customer=self.request.user
        )


class CustomerOrderDetailView(generics.RetrieveAPIView):
    """
    Retrieve a specific order belonging to the customer.
    """

    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return get_optimized_orders().filter(
            customer=self.request.user
        )

class CustomerOrderNumberDetailView(generics.RetrieveAPIView):
    """
    Customer can view complete details of their own order
    using the UUID order_number.
    """

    serializer_class = OrderTrackingSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "order_number"
    lookup_url_kwarg = "order_id"

    def get_queryset(self):
        return (
            Order.objects
            .filter(customer=self.request.user)
            .select_related("customer")
            .prefetch_related(
                "items",
                "items__product",
                "items__artist",
                "status_history",
                "seller_orders",
                "seller_orders__seller",
                "seller_orders__seller__seller_profile",
                "seller_orders__status_history",
                "seller_orders__items",
            )
        )


# ==========================================
# ADMIN ORDER VIEWS
# ==========================================

class AdminOrderListView(generics.ListAPIView):
    """
    Admin can search, filter and sort all customer orders.
    """

    serializer_class = OrderSerializer
    permission_classes = [IsAdminUserRole]

    def get_queryset(self):
        queryset = get_optimized_orders()

        params = self.request.query_params

        # 1. Order status filter
        status = params.get("status")

        if status:
            queryset = queryset.filter(
                status=status.upper()
            )

        # 2. Payment status filter
        payment_status = params.get("payment_status")

        if payment_status:
            queryset = queryset.filter(
                payment_status=payment_status.upper()
            )

        # 3. Search by order number or customer email
        search = params.get("search")

        if search:
            queryset = queryset.filter(
                Q(order_number__icontains=search)
                | Q(customer__email__icontains=search)
                | Q(full_name__icontains=search)
            )

        # 4. Date range filter
        start_date = params.get("start_date")
        end_date = params.get("end_date")

        if start_date:
            queryset = queryset.filter(
                created_at__date__gte=start_date
            )

        if end_date:
            queryset = queryset.filter(
                created_at__date__lte=end_date
            )

        # 5. Sorting
        ordering = params.get("ordering", "-created_at")

        allowed_ordering = [
            "created_at",
            "-created_at",
            "total_amount",
            "-total_amount",
        ]

        if ordering in allowed_ordering:
            queryset = queryset.order_by(ordering)

        return queryset



class AdminOrderDetailView(generics.RetrieveAPIView):
    """
    Admin can retrieve and update any order.
    Supports order status and payment status updates.
    """

    serializer_class = OrderSerializer
    permission_classes = [IsAdminUserRole]

    queryset = get_optimized_orders()

    def patch(self, request, *args, **kwargs):

        order = self.get_object()

        new_status = request.data.get("status")
        new_payment_status = request.data.get("payment_status")

        if not new_status and not new_payment_status:
            return Response(
                {
                    "error": "Provide status or payment_status."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            with transaction.atomic():

                # Update order status
                if new_status:
                    change_order_status(
                        order,
                        new_status.upper(),
                        changed_by=request.user
                    )

                # Update payment status
                if new_payment_status:
                    change_payment_status(
                        order,
                        new_payment_status.upper()
                    )

        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

        order.refresh_from_db()

        return Response({
            "success": True,
            "message": "Order updated successfully.",
            "order": self.get_serializer(order).data
        })


# ==========================================
# SELLER ORDER VIEWS
# ==========================================

class SellerOrderListView(generics.ListAPIView):
    """
    Show orders containing products of the logged-in artist.
    """

    serializer_class = SellerOrderSerializer
    permission_classes = [IsApprovedArtist]

    def get_queryset(self):
        return (
            get_optimized_orders()
            .filter(items__artist=self.request.user)
            .distinct()
        )


class SellerOrderDetailView(generics.RetrieveAPIView):
    """
    Seller can only access orders containing their products.
    """

    serializer_class = SellerOrderSerializer
    permission_classes = [IsApprovedArtist]

    def get_queryset(self):
        return (
            get_optimized_orders()
            .filter(items__artist=self.request.user)
            .distinct()
        )



class SellerFulfillmentListView(generics.ListAPIView):
    """
    List individual shipment records for the logged-in seller.
    """

    serializer_class = SellerFulfillmentSerializer
    permission_classes = [IsApprovedArtist]

    def get_queryset(self):
        return (
            SellerOrder.objects
            .filter(seller=self.request.user)
            .select_related("order", "seller")
            .prefetch_related("items")
            .order_by("-created_at")
        )


class SellerFulfillmentDetailView(
    generics.RetrieveUpdateAPIView
):
    """
    Retrieve or update only the logged-in seller's fulfillment.
    """

    serializer_class = SellerFulfillmentSerializer
    permission_classes = [IsApprovedArtist]
    http_method_names = ["get", "patch", "head", "options"]

    def get_queryset(self):
        return (
            SellerOrder.objects
            .filter(seller=self.request.user)
            .select_related("order", "seller")
            .prefetch_related("items")
        )


class CustomerOrderCancelView(APIView):
    """
    Customer can cancel only their own pending unpaid order.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        order = get_object_or_404(
            Order,
            pk=pk,
            customer=request.user
        )

        try:
            order = cancel_customer_order(
                order,
                request.user
            )

            return Response(
                {
                    "message": "Order cancelled successfully.",
                    "order_number": str(order.order_number),
                    "status": order.status,
                },
                status=status.HTTP_200_OK
            )

        except ValueError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST
            )


class SellerFulfillmentCancelView(APIView):
    """
    Seller can cancel only their own eligible fulfillment.
    """

    permission_classes = [IsApprovedArtist]

    def post(self, request, pk):

        fulfillment = get_object_or_404(
            SellerOrder,
            pk=pk,
            seller=request.user
        )

        try:
            fulfillment = cancel_seller_fulfillment(
                fulfillment,
                request.user
            )

            return Response(
                {
                    "message": "Seller fulfillment cancelled.",
                    "fulfillment_id": fulfillment.id,
                    "status": fulfillment.status,
                },
                status=status.HTTP_200_OK
            )

        except ValueError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST
            )

class CustomerOrderTrackingView(generics.RetrieveAPIView):
    """
    Customer can view complete tracking history
    of their own order only.
    """

    serializer_class = OrderTrackingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Order.objects
            .filter(customer=self.request.user)
            .select_related("customer")
            .prefetch_related(
                "items",
                "items__product",
                "items__artist",
                "status_history",
                "seller_orders",
                "seller_orders__seller",
                "seller_orders__seller__seller_profile",
                "seller_orders__status_history",
                "seller_orders__items",
            )
        )
from datetime import timedelta
from django.utils import timezone

class AdminOrderAnalyticsView(APIView):
    """
    Admin dashboard analytics for Craftora orders.
    """

    permission_classes = [IsAdminUserRole]

    def get(self, request):

        orders = Order.objects.all()

        # Order statistics
        stats = orders.aggregate(
            total_orders=Count("id"),

            pending_orders=Count(
                "id",
                filter=Q(status="PENDING")
            ),

            confirmed_orders=Count(
                "id",
                filter=Q(status="CONFIRMED")
            ),

            processing_orders=Count(
                "id",
                filter=Q(status="PROCESSING")
            ),

            shipped_orders=Count(
                "id",
                filter=Q(status="SHIPPED")
            ),

            delivered_orders=Count(
                "id",
                filter=Q(status="DELIVERED")
            ),

            cancelled_orders=Count(
                "id",
                filter=Q(status="CANCELLED")
            ),

            partially_fulfilled_orders=Count(
                "id",
                filter=Q(status="PARTIALLY_FULFILLED")
            ),

            paid_orders=Count(
                "id",
                filter=Q(payment_status="PAID")
            ),

            unpaid_orders=Count(
                "id",
                filter=Q(payment_status="PENDING")
            ),

            failed_payments=Count(
                "id",
                filter=Q(payment_status="FAILED")
            ),

            refunded_payments=Count(
                "id",
                filter=Q(payment_status="REFUNDED")
            ),

            total_revenue=Sum(
                "total_amount",
                filter=Q(payment_status="PAID")
            ),

            average_paid_order_value=Avg(
                "total_amount",
                filter=Q(payment_status="PAID")
            ),
        )

        # Replace None with zero for financial values
        stats["total_revenue"] = stats["total_revenue"] or 0
        stats["average_paid_order_value"] = (
            stats["average_paid_order_value"] or 0
        )

        # Last six months revenue
        six_months_ago = timezone.now() - timedelta(days=180)

        monthly_revenue = (
            orders
            .filter(
                payment_status="PAID",
                created_at__gte=six_months_ago
            )
            .annotate(month=TruncMonth("created_at"))
            .values("month")
            .annotate(
                revenue=Sum("total_amount"),
                orders_count=Count("id")
            )
            .order_by("month")
        )

        monthly_data = [
            {
                "month": item["month"].strftime("%Y-%m"),
                "revenue": item["revenue"],
                "orders_count": item["orders_count"],
            }
            for item in monthly_revenue
        ]

        return Response({
            "success": True,
            "overview": stats,
            "monthly_revenue": monthly_data,
        })




class CheckoutView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = CheckoutSerializer(
            data=request.data,
            context={"request": request}
        )

        serializer.is_valid(raise_exception=True)

        address = serializer.validated_data["address_id"]

        notes = serializer.validated_data.get("notes", "")

        payment_method = serializer.validated_data.get(
            "payment_method",
            Order.PaymentMethod.RAZORPAY
        )

        try:

            order = create_order_from_cart(
                user=request.user,
                address=address,
                notes=notes,
                payment_method=payment_method
            )

        except ValidationError as e:

            return Response(
                {
                    "success": False,
                    "errors": e.detail
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            {
                "success": True,
                "message": "Order created successfully.",
                "order": OrderTrackingSerializer(order).data
            },
            status=status.HTTP_201_CREATED
        )


def checkout_page(request):
    return render(request, "orders/checkout.html")



from django.shortcuts import render


def my_orders_page(request):
    return render(
        request,
        "orders/my_orders.html"
    )



from django.shortcuts import render


def order_detail_page(request, order_id):

    return render(
        request,
        "orders/order_detail.html",
        {
            "order_id": order_id
        }
    )
    
    
def order_tracking_page(request, order_id):
    return render(
        request,
        "orders/order_tracking.html",
        {"order_id": order_id}
    )    
    
def seller_orders_page(request):
    return render(
        request,
        "orders/seller_orders.html"
    )    
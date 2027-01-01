
from django.shortcuts import render, get_object_or_404
from django.db import transaction
from django.db.models import Q

from rest_framework import generics, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import BasePermission

from .models import CustomOrder
from .serializers import CustomOrderSerializer


# ==========================================
# ARTIST PERMISSION
# ==========================================

class IsArtistUser(BasePermission):

    message = "Only approved artist accounts can access this endpoint."

    def has_permission(self, request, view):

        return (
            request.user.is_authenticated
            and getattr(request.user, "role", None) == "ARTIST"
        )


# ==========================================
# CUSTOMER CUSTOM ORDERS HTML PAGE
# ==========================================

def custom_orders_page(request):

    return render(
        request,
        "custom_orders/custom_orders.html"
    )


# ==========================================
# CUSTOMER: LIST + CREATE CUSTOM ORDERS
# ==========================================

class CustomOrderListCreateView(generics.ListCreateAPIView):

    serializer_class = CustomOrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):

        return CustomOrder.objects.filter(
            customer=self.request.user
        ).select_related(
            "customer",
            "artist"
        ).order_by("-created_at")

    def perform_create(self, serializer):

        serializer.save(
            customer=self.request.user
        )


# ==========================================
# CUSTOMER: VIEW OWN CUSTOM ORDER
# ==========================================

class CustomOrderDetailView(generics.RetrieveAPIView):

    serializer_class = CustomOrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):

        return CustomOrder.objects.filter(
            customer=self.request.user
        ).select_related(
            "customer",
            "artist"
        )


# ==========================================
# ARTIST: AVAILABLE + ASSIGNED REQUESTS
# ==========================================

class ArtistCustomOrderListView(generics.ListAPIView):

    serializer_class = CustomOrderSerializer
    permission_classes = [IsArtistUser]

    def get_queryset(self):

        artist = self.request.user

        return CustomOrder.objects.filter(
            Q(artist=artist)
            |
            Q(
                artist__isnull=True,
                status="PENDING"
            )
        ).select_related(
            "customer",
            "artist"
        ).order_by("-created_at")


# ==========================================
# ARTIST: ACCEPT CUSTOM ORDER
# ==========================================

class ArtistAcceptCustomOrderView(APIView):

    permission_classes = [IsArtistUser]

    def post(self, request, pk):

        with transaction.atomic():

            order = get_object_or_404(
                CustomOrder.objects.select_for_update(),
                pk=pk
            )

            # Only pending unassigned requests can be claimed
            if order.status != "PENDING" or order.artist_id is not None:

                return Response(
                    {
                        "success": False,
                        "message": "This request is no longer available."
                    },
                    status=status.HTTP_409_CONFLICT
                )

            order.artist = request.user
            order.status = "ACCEPTED"

            order.save(
                update_fields=[
                    "artist",
                    "status",
                    "updated_at"
                ]
            )

        return Response(
            {
                "success": True,
                "message": "Custom order accepted successfully.",
                "order": CustomOrderSerializer(order).data
            },
            status=status.HTTP_200_OK
        )


# ==========================================
# ARTIST: REJECT ASSIGNED CUSTOM ORDER
# ==========================================

class ArtistRejectCustomOrderView(APIView):

    permission_classes = [IsArtistUser]

    def post(self, request, pk):

        with transaction.atomic():

            order = get_object_or_404(
                CustomOrder.objects.select_for_update(),
                pk=pk,
                artist=request.user
            )

            if order.status != "ACCEPTED":

                return Response(
                    {
                        "success": False,
                        "message": "Only accepted orders can be rejected."
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            order.status = "REJECTED"

            order.save(
                update_fields=[
                    "status",
                    "updated_at"
                ]
            )

        return Response(
            {
                "success": True,
                "message": "Custom order rejected.",
                "order": CustomOrderSerializer(order).data
            },
            status=status.HTTP_200_OK
        )


# ==========================================
# ARTIST: UPDATE ORDER PROGRESS
# ==========================================

class ArtistUpdateCustomOrderStatusView(APIView):

    permission_classes = [IsArtistUser]

    def patch(self, request, pk):

        new_status = request.data.get("status")

        allowed_transitions = {
            "ACCEPTED": ["IN_PROGRESS"],
            "IN_PROGRESS": ["COMPLETED"],
        }

        with transaction.atomic():

            order = get_object_or_404(
                CustomOrder.objects.select_for_update(),
                pk=pk,
                artist=request.user
            )

            current_status = order.status

            if new_status not in allowed_transitions.get(
                current_status, []
            ):

                return Response(
                    {
                        "success": False,
                        "message": (
                            f"Cannot change status from "
                            f"{current_status} to {new_status}."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            order.status = new_status

            order.save(
                update_fields=[
                    "status",
                    "updated_at"
                ]
            )

        return Response(
            {
                "success": True,
                "message": "Order status updated successfully.",
                "order": CustomOrderSerializer(order).data
            },
            status=status.HTTP_200_OK
        )


# ==========================================
# ARTIST CUSTOM ORDERS HTML PAGE
# ==========================================

def artist_custom_orders_page(request):

    return render(
        request,
        "custom_orders/artist_dashboard.html"
    )
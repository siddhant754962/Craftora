
from django.db.models import Q
from django.shortcuts import get_object_or_404

from rest_framework import generics, permissions, serializers
from rest_framework.exceptions import ValidationError

from .models import Review
from .serializers import ReviewSerializer

from products.models import Product
from orders.models import Order


# ==========================================
# REVIEW OWNER PERMISSION
# ==========================================

class IsReviewOwnerOrReadOnly(permissions.BasePermission):

    def has_object_permission(self, request, view, obj):

        if request.method in permissions.SAFE_METHODS:
            return True

        return obj.user == request.user


# ==========================================
# PRODUCT REVIEW LIST + CREATE
# ==========================================

class ProductReviewListCreateView(generics.ListCreateAPIView):

    serializer_class = ReviewSerializer
    permission_classes = [
        permissions.IsAuthenticatedOrReadOnly
    ]

    def get_queryset(self):

        queryset = Review.objects.filter(
            is_approved=True
        ).select_related("user", "product")

        product_id = self.request.query_params.get("product")

        if product_id:
            queryset = queryset.filter(product_id=product_id)

        return queryset

    def perform_create(self, serializer):

        product = serializer.validated_data.get("product")

        if not product:
            raise ValidationError({
                "product": "Product is required."
            })

        # Check whether customer has purchased
        # and paid for this product.
        has_purchased = Order.objects.filter(
            customer=self.request.user,
            payment_status="PAID",
            status__in=[
                "CONFIRMED",
                "PROCESSING",
                "SHIPPED",
                "PARTIALLY_FULFILLED",
                "DELIVERED",
            ],
            items__product=product
        ).exists()

        if not has_purchased:
            raise ValidationError({
                "detail": "You can review only products you have purchased and paid for."
            })

        # Prevent duplicate reviews
        if Review.objects.filter(
            user=self.request.user,
            product=product
        ).exists():

            raise ValidationError({
                "detail": "You have already reviewed this product."
            })

        serializer.save(user=self.request.user)


# ==========================================
# REVIEW DETAIL + UPDATE + DELETE
# ==========================================

class ReviewDetailView(generics.RetrieveUpdateDestroyAPIView):

    serializer_class = ReviewSerializer

    permission_classes = [
        permissions.IsAuthenticatedOrReadOnly,
        IsReviewOwnerOrReadOnly,
    ]

    def get_queryset(self):

        return Review.objects.filter(
            Q(is_approved=True) |
            Q(user=self.request.user)
        ).select_related("user", "product")

    def perform_update(self, serializer):

        review = self.get_object()

        # Prevent changing the product of an existing review.
        if (
            "product" in serializer.validated_data
            and serializer.validated_data["product"].id != review.product_id
        ):
            raise ValidationError({
                "product": "You cannot change the product of an existing review."
            })

        serializer.save(user=self.request.user)

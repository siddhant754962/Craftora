
from django.shortcuts import render
from django.db import transaction
from django.db.models.deletion import ProtectedError
from rest_framework.exceptions import ValidationError
from rest_framework import generics, filters
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.generics import RetrieveAPIView
from rest_framework.parsers import (
    MultiPartParser,
    FormParser,
    JSONParser,
)
from rest_framework.exceptions import (
    PermissionDenied,
    NotFound,
)

from django_filters.rest_framework import DjangoFilterBackend

from .models import SellerProfile

from .serializers import (
    SellerRegistrationSerializer,
    SellerProfileSerializer,
    PublicSellerShopSerializer,
    SellerDashboardSerializer,
    SellerProductSerializer,
    SellerAnalyticsSerializer,
    AdminSellerSerializer,
)

from .permissions import (
    IsArtist,
    IsAdminUserRole,
)

from products.models import Product

from notifications.services import (
    notify_admins_new_seller,
)


# ==================================================
# SELLER REGISTRATION API
# ==================================================

class SellerRegistrationView(generics.CreateAPIView):

    queryset = SellerProfile.objects.all()

    serializer_class = SellerRegistrationSerializer

    permission_classes = [IsArtist]

    def perform_create(self, serializer):

        seller = serializer.save()

        transaction.on_commit(
            lambda: notify_admins_new_seller(seller),
            robust=True,
        )


# ==================================================
# SELLER PROFILE API
# ==================================================

class SellerProfileView(generics.RetrieveUpdateAPIView):

    serializer_class = SellerProfileSerializer

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get_object(self):

        try:
            return SellerProfile.objects.get(
                user=self.request.user
            )

        except SellerProfile.DoesNotExist:
            raise NotFound(
                "Seller profile not found. Please register your shop first."
            )


# ==================================================
# PUBLIC SELLER SHOP API
# ==================================================

class PublicSellerShopView(RetrieveAPIView):

    serializer_class = PublicSellerShopSerializer

    permission_classes = [AllowAny]

    lookup_field = "slug"

    def get_queryset(self):

        return SellerProfile.objects.filter(
            status=SellerProfile.SellerStatus.APPROVED,
            is_active=True
        )


# ==================================================
# SELLER DASHBOARD API
# ==================================================

class SellerDashboardView(RetrieveAPIView):

    serializer_class = SellerDashboardSerializer

    permission_classes = [IsAuthenticated]

    def get_object(self):

        user = self.request.user

        if user.role != "ARTIST":

            raise PermissionDenied(
                "Only artists can access the seller dashboard."
            )

        try:

            return user.seller_profile

        except SellerProfile.DoesNotExist:

            raise NotFound(
                "Please register your seller shop first."
            )


# ==================================================
# SELLER PRODUCT LIST + CREATE API
# ==================================================

class SellerProductListView(generics.ListCreateAPIView):

    serializer_class = SellerProductSerializer

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    filterset_fields = [
        "status",
        "category",
        "is_featured",
    ]

    search_fields = [
        "name",
        "description",
    ]

    ordering_fields = [
        "price",
        "created_at",
        "name",
    ]

    ordering = ["-created_at"]

    def get_queryset(self):

        user = self.request.user

        if user.role != "ARTIST":

            raise PermissionDenied(
                "Only artists can access seller products."
            )

        return Product.objects.filter(
            artist=user
        ).select_related(
            "category"
        ).prefetch_related(
            "images"
        )

    def perform_create(self, serializer):

        user = self.request.user

        if user.role != "ARTIST":

            raise PermissionDenied(
                "Only artists can create products."
            )

        seller = SellerProfile.objects.filter(
            user=user
        ).first()

        if not seller:

            raise NotFound(
                "Please register your seller shop first."
            )

        if (
            seller.status != SellerProfile.SellerStatus.APPROVED
            or not seller.is_active
        ):

            raise PermissionDenied(
                "Your seller shop must be approved and active to add products."
            )

        serializer.save(
            artist=user
        )


# ==================================================
# SELLER PRODUCT DETAIL / UPDATE / DELETE API
# ==================================================


class SellerProductDetailView(
    generics.RetrieveUpdateDestroyAPIView
):

    serializer_class = SellerProductSerializer

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get_queryset(self):

        user = self.request.user

        if user.role != "ARTIST":

            raise PermissionDenied(
                "Only artists can manage seller products."
            )

        return Product.objects.filter(
            artist=user
        ).select_related(
            "category"
        ).prefetch_related(
            "images"
        )

    def perform_destroy(self, instance):

        try:

            instance.delete()

        except ProtectedError:

            raise ValidationError({
                "detail": (
                    "This product cannot be permanently deleted "
                    "because it is linked to existing customer orders. "
                    "You can mark it as OUT_OF_STOCK instead."
                )
            })


# ==================================================
# SELLER ANALYTICS API
# ==================================================

class SellerAnalyticsView(RetrieveAPIView):

    serializer_class = SellerAnalyticsSerializer

    permission_classes = [IsAuthenticated]

    def get_object(self):

        user = self.request.user

        if user.role != "ARTIST":

            raise PermissionDenied(
                "Only artists can access seller analytics."
            )

        try:

            return user.seller_profile

        except SellerProfile.DoesNotExist:

            raise NotFound(
                "Seller profile not found."
            )


# ==================================================
# ADMIN SELLER LIST API
# ==================================================

class AdminSellerListView(generics.ListAPIView):

    queryset = SellerProfile.objects.select_related(
        "user"
    ).all()

    serializer_class = AdminSellerSerializer

    permission_classes = [IsAdminUserRole]

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    filterset_fields = [
        "status",
        "is_active",
    ]

    search_fields = [
        "shop_name",
        "user__email",
        "location",
    ]

    ordering_fields = [
        "created_at",
        "commission_rate",
        "shop_name",
    ]

    ordering = ["-created_at"]


# ==================================================
# ADMIN SELLER DETAIL / APPROVAL API
# ==================================================

class AdminSellerDetailView(generics.RetrieveUpdateAPIView):

    queryset = SellerProfile.objects.select_related(
        "user"
    ).all()

    serializer_class = AdminSellerSerializer

    permission_classes = [IsAdminUserRole]

    def perform_update(self, serializer):

        seller = self.get_object()

        old_status = seller.status

        updated_seller = serializer.save()

        # Update shop availability

        if updated_seller.status == "APPROVED":

            updated_seller.is_active = True

        elif updated_seller.status in [
            "REJECTED",
            "SUSPENDED"
        ]:

            updated_seller.is_active = False

        updated_seller.save(
            update_fields=["is_active"]
        )

        # Send notification when status changes

        if old_status != updated_seller.status:

            from notifications.services import (
                notify_seller_status_update
            )

            transaction.on_commit(
                lambda: notify_seller_status_update(
                    updated_seller,
                    old_status
                ),
                robust=True,
            )


# ==================================================
# SELLER FRONTEND PAGES
# ==================================================

def seller_home_page(request):

    return render(
        request,
        "sellers/index.html"
    )


def seller_register_page(request):

    return render(
        request,
        "sellers/register.html"
    )


def seller_dashboard_page(request):

    return render(
        request,
        "sellers/dashboard.html"
    )


def seller_products_page(request):

    return render(
        request,
        "sellers/products.html"
    )

# ==================================================
# SELLER ANALYTICS PAGE
# ==================================================

def seller_analytics_page(request):
    return render(
        request,
        "sellers/analytics.html"
    )
def seller_profile_page(request):
    return render(
        request,
        "sellers/profile.html"
    )
    
    
# ==========================================
# PUBLIC SELLER SHOP FRONTEND
# ==========================================

def public_seller_shop_page(request, slug):

    return render(
        request,
        "sellers/public_shop.html",
        {
            "shop_slug": slug
        }
    )    
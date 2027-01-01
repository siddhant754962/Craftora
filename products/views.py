
from django.db.models import Q
from django.shortcuts import render, get_object_or_404

from rest_framework import generics, permissions, filters
from rest_framework.pagination import PageNumberPagination

from django_filters.rest_framework import DjangoFilterBackend

from .models import Product, Category
from .serializers import ProductSerializer, CategorySerializer
from .permissions import IsArtistOrReadOnly


# ==========================================
# SHOP HTML PAGE
# ==========================================

def shop_page(request):
    return render(request, "products/shop.html")


# ==========================================
# CATEGORY API
# ==========================================

class CategoryListView(generics.ListAPIView):

    queryset = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    permission_classes = [permissions.AllowAny]


# ==========================================
# PRODUCT PAGINATION
# ==========================================

class ProductPagination(PageNumberPagination):

    page_size = 12
    page_size_query_param = "page_size"
    max_page_size = 48


# ==========================================
# PRODUCT QUERY OPTIMIZATION
# ==========================================

def get_optimized_products():

    return Product.objects.select_related(
        "artist",
        "category"
    ).prefetch_related(
        "images"
    )


# ==========================================
# PRODUCT LIST + CREATE API
# ==========================================

class ProductListCreateView(generics.ListCreateAPIView):

    serializer_class = ProductSerializer
    pagination_class = ProductPagination
    permission_classes = [IsArtistOrReadOnly]

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    filterset_fields = [
        "category",
        "status",
        "is_featured",
    ]

    search_fields = [
        "name",
        "description",
        "category__name",
        "artist__first_name",
        "artist__last_name",
    ]

    ordering_fields = [
        "price",
        "created_at",
        "name",
    ]

    ordering = ["-created_at"]

    def get_queryset(self):

        user = self.request.user
        queryset = get_optimized_products()

        if user.is_authenticated and (
            user.is_superuser or user.role == "ADMIN"
        ):
            return queryset

        if user.is_authenticated and user.role == "ARTIST":

            return queryset.filter(
                Q(artist=user)
                |
                Q(
                    status="PUBLISHED",
                    artist__seller_profile__status="APPROVED",
                    artist__seller_profile__is_active=True
                )
            )

        return queryset.filter(
            status="PUBLISHED",
            artist__seller_profile__status="APPROVED",
            artist__seller_profile__is_active=True
        )

    def perform_create(self, serializer):

        serializer.save(
            artist=self.request.user
        )


# ==========================================
# PRODUCT DETAIL + UPDATE + DELETE API
# ==========================================

class ProductDetailView(generics.RetrieveUpdateDestroyAPIView):

    serializer_class = ProductSerializer
    permission_classes = [IsArtistOrReadOnly]

    def get_queryset(self):

        user = self.request.user
        queryset = get_optimized_products()

        if user.is_authenticated and (
            user.is_superuser or user.role == "ADMIN"
        ):
            return queryset

        if user.is_authenticated and user.role == "ARTIST":

            return queryset.filter(
                Q(artist=user)
                |
                Q(
                    status="PUBLISHED",
                    artist__seller_profile__status="APPROVED",
                    artist__seller_profile__is_active=True
                )
            )

        return queryset.filter(
            status="PUBLISHED",
            artist__seller_profile__status="APPROVED",
            artist__seller_profile__is_active=True
        )


# ==========================================
# PRODUCT DETAIL HTML PAGE - SLUG BASED
# ==========================================

def product_detail_page(request, slug):

    product = get_object_or_404(
        Product,
        slug=slug
    )

    return render(
        request,
        "products/detail.html",
        {
            "product_id": product.id,
            "product": product,
        }
    )
# ==========================================
# PRODUCT DETAIL HTML PAGE - ID BASED
# ==========================================

def product_detail_by_id(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id
    )

    return render(
        request,
        "products/detail.html",
        {
            "product_id": product.id,
            "product": product,
        }
    )
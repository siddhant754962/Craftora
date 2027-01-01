
from rest_framework import serializers
from django.db import models
from django.db.models import Sum, Avg, F, DecimalField, ExpressionWrapper

from .models import SellerProfile
from products.models import Product
from orders.models import OrderItem, SellerOrder
from django.db.models import Count

# ==============================================
# SELLER REGISTRATION SERIALIZER
# ==============================================

class SellerRegistrationSerializer(serializers.ModelSerializer):

    class Meta:
        model = SellerProfile

        fields = [
            "id",
            "shop_name",
            "slug",
            "description",
            "logo",
            "banner",
            "phone",
            "location",
            "website",
            "instagram",
            "status",
            "commission_rate",
            "is_active",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "slug",
            "status",
            "commission_rate",
            "is_active",
            "created_at",
        ]

    def validate(self, attrs):

        user = self.context["request"].user

        if user.role != "ARTIST":
            raise serializers.ValidationError(
                "Only artist accounts can register a seller shop."
            )

        if SellerProfile.objects.filter(user=user).exists():
            raise serializers.ValidationError(
                "You already have a seller profile."
            )

        return attrs

    def create(self, validated_data):

        user = self.context["request"].user

        return SellerProfile.objects.create(
            user=user,
            **validated_data
        )


# ==============================================
# SELLER PROFILE SERIALIZER
# ==============================================

class SellerProfileSerializer(serializers.ModelSerializer):

    user_email = serializers.EmailField(
        source="user.email",
        read_only=True
    )

    class Meta:
        model = SellerProfile

        fields = [
            "id",
            "user_email",
            "shop_name",
            "slug",
            "description",
            "logo",
            "banner",
            "phone",
            "location",
            "website",
            "instagram",
            "status",
            "verification_note",
            "commission_rate",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "user_email",
            "slug",
            "status",
            "verification_note",
            "commission_rate",
            "is_active",
            "created_at",
            "updated_at",
        ]

    def validate_shop_name(self, value):

        queryset = SellerProfile.objects.filter(
            shop_name__iexact=value
        )

        if self.instance:
            queryset = queryset.exclude(
                pk=self.instance.pk
            )

        if queryset.exists():
            raise serializers.ValidationError(
                "This shop name is already taken."
            )

        return value


# ==============================================
# PUBLIC SELLER PRODUCT SERIALIZER
# ==============================================

class PublicSellerProductSerializer(serializers.ModelSerializer):

    category_name = serializers.CharField(
        source="category.name",
        read_only=True
    )

    class Meta:
        model = Product

        fields = [
            "id",
            "name",
            "slug",
            "description",
            "price",
            "main_image",
            "category_name",
            "is_featured",
        ]


# ==============================================
# PUBLIC SELLER SHOP SERIALIZER
# ==============================================

class PublicSellerShopSerializer(serializers.ModelSerializer):

    products = serializers.SerializerMethodField()
    product_count = serializers.SerializerMethodField()

    class Meta:
        model = SellerProfile

        fields = [
            "shop_name",
            "slug",
            "description",
            "logo",
            "banner",
            "location",
            "website",
            "instagram",
            "status",
            "products",
            "product_count",
        ]

    def get_products(self, obj):

        products = Product.objects.filter(
            artist=obj.user,
            status="PUBLISHED"
        ).select_related(
            "category"
        )

        return PublicSellerProductSerializer(
            products,
            many=True,
            context=self.context
        ).data

    def get_product_count(self, obj):

        return Product.objects.filter(
            artist=obj.user,
            status="PUBLISHED"
        ).count()


# ==============================================
# SELLER DASHBOARD SERIALIZER
# ==============================================

class SellerDashboardSerializer(serializers.ModelSerializer):

    total_products = serializers.SerializerMethodField()
    published_products = serializers.SerializerMethodField()
    draft_products = serializers.SerializerMethodField()
    out_of_stock_products = serializers.SerializerMethodField()
    featured_products = serializers.SerializerMethodField()
    total_stock = serializers.SerializerMethodField()

    class Meta:
        model = SellerProfile

        fields = [
            "shop_name",
            "slug",
            "status",
            "is_active",
            "commission_rate",
            "total_products",
            "published_products",
            "draft_products",
            "out_of_stock_products",
            "featured_products",
            "total_stock",
        ]

    def get_product_queryset(self, obj):

        return Product.objects.filter(
            artist=obj.user
        )

    def get_total_products(self, obj):
        return self.get_product_queryset(obj).count()

    def get_published_products(self, obj):

        return self.get_product_queryset(obj).filter(
            status="PUBLISHED"
        ).count()

    def get_draft_products(self, obj):

        return self.get_product_queryset(obj).filter(
            status="DRAFT"
        ).count()

    def get_out_of_stock_products(self, obj):

        return self.get_product_queryset(obj).filter(
            status="OUT_OF_STOCK"
        ).count()

    def get_featured_products(self, obj):

        return self.get_product_queryset(obj).filter(
            is_featured=True
        ).count()

    def get_total_stock(self, obj):

        return self.get_product_queryset(obj).aggregate(
            total=models.Sum("stock")
        )["total"] or 0


# ==============================================
# SELLER PRODUCT SERIALIZER
# ==============================================

class SellerProductSerializer(serializers.ModelSerializer):

    category_name = serializers.CharField(
        source="category.name",
        read_only=True
    )

    class Meta:
        model = Product

        fields = [
            "id",
            "name",
            "slug",
            "category",
            "category_name",
            "description",
            "price",
            "stock",
            "main_image",
            "status",
            "is_featured",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "slug",
            "is_featured",
            "created_at",
            "updated_at",
        ]

    def validate_price(self, value):

        if value <= 0:
            raise serializers.ValidationError(
                "Price must be greater than zero."
            )

        return value

    def validate_category(self, value):

        if not value.is_active:
            raise serializers.ValidationError(
                "This category is currently unavailable."
            )

        return value

    def validate_stock(self, value):

        if value < 0:
            raise serializers.ValidationError(
                "Stock cannot be negative."
            )

        return value


# ==============================================
# SELLER ANALYTICS SERIALIZER
# ==============================================


class SellerAnalyticsSerializer(serializers.ModelSerializer):

    # Product Analytics
    total_products = serializers.SerializerMethodField()
    published_products = serializers.SerializerMethodField()
    draft_products = serializers.SerializerMethodField()
    featured_products = serializers.SerializerMethodField()
    out_of_stock_products = serializers.SerializerMethodField()

    average_product_price = serializers.SerializerMethodField()
    total_stock_units = serializers.SerializerMethodField()
    inventory_value = serializers.SerializerMethodField()

    # Sales Analytics
    total_orders = serializers.SerializerMethodField()
    total_revenue = serializers.SerializerMethodField()
    pending_orders = serializers.SerializerMethodField()
    completed_orders = serializers.SerializerMethodField()

    class Meta:
        model = SellerProfile

        fields = [
            "shop_name",
            "status",

            # Product Analytics
            "total_products",
            "published_products",
            "draft_products",
            "featured_products",
            "out_of_stock_products",

            "average_product_price",
            "total_stock_units",
            "inventory_value",

            # Sales Analytics
            "total_orders",
            "total_revenue",
            "pending_orders",
            "completed_orders",
        ]

    # ==========================================
    # PRODUCT QUERYSET
    # ==========================================

    def get_queryset(self, obj):

        return Product.objects.filter(
            artist=obj.user
        )

    # ==========================================
    # ORDER QUERYSET
    # ==========================================

    def get_seller_orders(self, obj):

        return SellerOrder.objects.filter(
            seller=obj.user
        ).select_related("order")

    # ==========================================
    # PRODUCT ANALYTICS
    # ==========================================

    def get_total_products(self, obj):
        return self.get_queryset(obj).count()

    def get_published_products(self, obj):
        return self.get_queryset(obj).filter(
            status="PUBLISHED"
        ).count()

    def get_draft_products(self, obj):
        return self.get_queryset(obj).filter(
            status="DRAFT"
        ).count()

    def get_featured_products(self, obj):
        return self.get_queryset(obj).filter(
            is_featured=True
        ).count()

    def get_out_of_stock_products(self, obj):
        return self.get_queryset(obj).filter(
            status="OUT_OF_STOCK"
        ).count()

    def get_average_product_price(self, obj):

        result = self.get_queryset(obj).aggregate(
            average=Avg("price")
        )

        return result["average"] or 0

    def get_total_stock_units(self, obj):

        result = self.get_queryset(obj).aggregate(
            total=Sum("stock")
        )

        return result["total"] or 0

    def get_inventory_value(self, obj):

        result = self.get_queryset(obj).aggregate(
            total=Sum(
                ExpressionWrapper(
                    F("price") * F("stock"),
                    output_field=DecimalField(
                        max_digits=20,
                        decimal_places=2
                    )
                )
            )
        )

        return result["total"] or 0

    # ==========================================
    # SALES ANALYTICS
    # ==========================================

    def get_total_orders(self, obj):

        return self.get_seller_orders(obj).values(
            "order_id"
        ).distinct().count()

    def get_total_revenue(self, obj):

        result = OrderItem.objects.filter(
            artist=obj.user,
            order__payment_status="PAID"
        ).exclude(
            order__status="CANCELLED"
        ).aggregate(
            total=Sum("total_price")
        )

        return result["total"] or 0

    def get_pending_orders(self, obj):

        return self.get_seller_orders(obj).filter(
            status="PENDING"
        ).count()

    def get_completed_orders(self, obj):

        return self.get_seller_orders(obj).filter(
            status="DELIVERED"
        ).count()


# ==============================================
# ADMIN SELLER SERIALIZER
# ==============================================

class AdminSellerSerializer(serializers.ModelSerializer):

    user_email = serializers.EmailField(
        source="user.email",
        read_only=True
    )

    class Meta:
        model = SellerProfile

        fields = [
            "id",
            "user_email",
            "shop_name",
            "slug",
            "description",
            "phone",
            "location",
            "status",
            "verification_note",
            "commission_rate",
            "is_active",
            "created_at",
        ]

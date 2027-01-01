
from rest_framework import serializers

from .models import Category, Product, ProductImage


class CategorySerializer(serializers.ModelSerializer):

    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "image",
            "is_active",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "slug",
            "created_at",
        ]


class ProductImageSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProductImage
        fields = [
            "id",
            "product",
            "image",
            "alt_text",
            "is_primary",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "product",
            "created_at",
        ]

    def validate_image(self, value):

        if value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "Image size cannot exceed 5 MB."
            )

        allowed_types = [
            "image/jpeg",
            "image/png",
            "image/webp",
        ]

        if value.content_type not in allowed_types:
            raise serializers.ValidationError(
                "Only JPG, PNG and WEBP images are allowed."
            )

        return value


class ProductSerializer(serializers.ModelSerializer):

    artist_name = serializers.CharField(
        source="artist.full_name",
        read_only=True
    )

    category_name = serializers.CharField(
        source="category.name",
        read_only=True
    )

    # Public seller shop information
    shop_name = serializers.SerializerMethodField()
    shop_slug = serializers.SerializerMethodField()
    shop_logo = serializers.SerializerMethodField()

    main_image = serializers.ImageField(
        read_only=True
    )

    images = ProductImageSerializer(
        many=True,
        read_only=True
    )

    class Meta:

        model = Product

        fields = [
            "id",
            "artist",
            "artist_name",
            "shop_name",
            "shop_slug",
            "shop_logo",
            "category",
            "category_name",
            "name",
            "slug",
            "description",
            "price",
            "stock",
            "main_image",
            "images",
            "status",
            "is_featured",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "artist",
            "slug",
            "created_at",
            "updated_at",
        ]

    def get_approved_shop(self, obj):

        try:
            shop = obj.artist.seller_profile

            if shop.status != "APPROVED" or not shop.is_active:
                return None

            return shop

        except Exception:
            return None

    def get_shop_name(self, obj):

        shop = self.get_approved_shop(obj)

        return shop.shop_name if shop else None

    def get_shop_slug(self, obj):

        shop = self.get_approved_shop(obj)

        return shop.slug if shop else None

    def get_shop_logo(self, obj):

        shop = self.get_approved_shop(obj)

        if not shop or not shop.logo:
            return None

        request = self.context.get("request")

        if request:
            return request.build_absolute_uri(shop.logo.url)

        return shop.logo.url

    def validate_price(self, value):

        if value <= 0:
            raise serializers.ValidationError(
                "Product price must be greater than zero."
            )

        return value

    def validate_stock(self, value):

        if value < 0:
            raise serializers.ValidationError(
                "Stock cannot be negative."
            )

        return value


from rest_framework import serializers

from .models import Cart, CartItem, Wishlist, WishlistItem
from products.models import Product
from products.serializers import ProductSerializer


class CartItemSerializer(serializers.ModelSerializer):

    product_details = ProductSerializer(
        source="product",
        read_only=True
    )

    line_total = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True
    )

    class Meta:
        model = CartItem

        fields = [
            "id",
            "product",
            "product_details",
            "quantity",
            "line_total",
            "added_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "product_details",
            "line_total",
            "added_at",
            "updated_at",
        ]

    def validate_quantity(self, value):
        if value < 1:
            raise serializers.ValidationError(
                "Quantity must be at least 1."
            )

        return value


class CartSerializer(serializers.ModelSerializer):

    items = CartItemSerializer(many=True, read_only=True)

    total_items = serializers.IntegerField(read_only=True)

    subtotal = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True
    )

    class Meta:
        model = Cart

        fields = [
            "id",
            "items",
            "total_items",
            "subtotal",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields


class WishlistItemSerializer(serializers.ModelSerializer):

    product_details = ProductSerializer(
        source="product",
        read_only=True
    )

    class Meta:
        model = WishlistItem

        fields = [
            "id",
            "product",
            "product_details",
            "added_at",
        ]

        read_only_fields = [
            "id",
            "product_details",
            "added_at",
        ]


class WishlistSerializer(serializers.ModelSerializer):

    items = WishlistItemSerializer(many=True, read_only=True)

    total_items = serializers.SerializerMethodField()

    class Meta:
        model = Wishlist

        fields = [
            "id",
            "items",
            "total_items",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields

    def get_total_items(self, obj):
        return obj.items.count()


from rest_framework import serializers
from .models import CustomOrder


class CustomOrderSerializer(serializers.ModelSerializer):

    customer_name = serializers.CharField(
        source="customer.full_name",
        read_only=True
    )

    artist_name = serializers.CharField(
        source="artist.full_name",
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = CustomOrder

        fields = [
            "id",
            "customer",
            "customer_name",
            "artist",
            "artist_name",
            "title",
            "description",
            "product_type",
            "budget",
            "required_date",
            "reference_image",
            "status",
            "artist_notes",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "customer",
            "customer_name",
            "artist",
            "artist_name",
            "status",
            "artist_notes",
            "created_at",
            "updated_at",
        ]

    def validate_budget(self, value):

        if value is not None and value <= 0:
            raise serializers.ValidationError(
                "Budget must be greater than zero."
            )

        return value

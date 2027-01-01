
from rest_framework import serializers
from .models import Review


class ReviewSerializer(serializers.ModelSerializer):

    customer_name = serializers.SerializerMethodField()

    class Meta:

        model = Review

        fields = [
            "id",
            "product",
            "user",
            "customer_name",
            "rating",
            "title",
            "comment",
            "is_approved",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "user",
            "customer_name",
            "is_approved",
            "created_at",
            "updated_at",
        ]

    def get_customer_name(self, obj):

        full_name = (
            f"{obj.user.first_name} {obj.user.last_name}"
        ).strip()

        return full_name or obj.user.email

    def validate_rating(self, value):

        if value < 1 or value > 5:

            raise serializers.ValidationError(
                "Rating must be between 1 and 5 stars."
            )

        return value

    def validate_title(self, value):

        if not value.strip():

            raise serializers.ValidationError(
                "Review title cannot be empty."
            )

        return value.strip()

    def validate_comment(self, value):

        if not value.strip():

            raise serializers.ValidationError(
                "Review comment cannot be empty."
            )

        return value.strip()

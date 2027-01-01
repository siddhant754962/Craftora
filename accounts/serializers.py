
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from .models import Address

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={"input_type": "password"}
    )

    confirm_password = serializers.CharField(
        write_only=True,
        required=True,
        style={"input_type": "password"}
    )

    role = serializers.ChoiceField(
        choices=[
            User.Role.CUSTOMER,
            User.Role.ARTIST,
        ],
        default=User.Role.CUSTOMER
    )

    class Meta:
        model = User

        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "phone_number",
            "role",
            "password",
            "confirm_password",
        ]

        read_only_fields = ["id"]

    def validate_email(self, value):
        value = User.objects.normalize_email(value).lower()

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "An account with this email already exists."
            )

        return value

    def validate(self, attrs):

        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({
                "confirm_password": "Passwords do not match."
            })

        return attrs

    def create(self, validated_data):

        validated_data.pop("confirm_password")

        password = validated_data.pop("password")

        return User.objects.create_user(
            password=password,
            **validated_data
        )


class UserProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = User

        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "phone_number",
            "profile_picture",
            "role",
            "is_verified",
            "date_joined",
        ]

        read_only_fields = [
            "id",
            "email",
            "role",
            "is_verified",
            "date_joined",
        ]

class AddressSerializer(serializers.ModelSerializer):

    class Meta:
        model = Address

        fields = [
            "id",
            "full_name",
            "phone",
            "address_type",
            "address_line_1",
            "address_line_2",
            "landmark",
            "city",
            "state",
            "postal_code",
            "country",
            "is_default",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate_phone(self, value):

        phone = value.strip()

        if not phone.isdigit() or not 10 <= len(phone) <= 15:
            raise serializers.ValidationError(
                "Enter a valid phone number containing 10 to 15 digits."
            )

        return phone

    def validate_postal_code(self, value):

        postal_code = value.strip()

        if not postal_code.isdigit() or len(postal_code) != 6:
            raise serializers.ValidationError(
                "Enter a valid 6-digit Indian PIN code."
            )

        return postal_code

    def validate(self, attrs):

        request = self.context.get("request")

        if request and request.method == "POST":
            if attrs.get("is_default"):
                return attrs

            user = request.user

            has_default = Address.objects.filter(
                user=user,
                is_default=True
            ).exists()

            if not has_default:
                attrs["is_default"] = True

        return attrs

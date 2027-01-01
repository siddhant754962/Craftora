
from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsArtistOrReadOnly(BasePermission):

    message = (
        "Only approved and active sellers can manage products."
    )

    def has_permission(self, request, view):

        # Allow public read operations
        if request.method in SAFE_METHODS:
            return True

        user = request.user

        # Authentication required
        if not user.is_authenticated:
            return False

        # Admin access
        if user.is_superuser or user.role == "ADMIN":
            return True

        # Only artists can manage products
        if user.role != "ARTIST":
            return False

        # Check seller profile
        seller = getattr(user, "seller_profile", None)

        if seller is None:
            return False

        # Seller must be approved and active
        return (
            seller.status == "APPROVED"
            and seller.is_active
        )

    def has_object_permission(self, request, view, obj):

        # Public read access
        if request.method in SAFE_METHODS:
            return True

        user = request.user

        # Admin can manage every product
        if user.is_superuser or user.role == "ADMIN":
            return True

        # Artist can manage only their own products
        return (
            user.role == "ARTIST"
            and obj.artist_id == user.id
        )

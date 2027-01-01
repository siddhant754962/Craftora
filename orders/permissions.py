
from rest_framework.permissions import BasePermission


class IsApprovedArtist(BasePermission):

    message = "Only approved and active artists can access seller orders."

    def has_permission(self, request, view):

        user = request.user

        if not user.is_authenticated:
            return False

        if user.role != "ARTIST":
            return False

        seller = getattr(user, "seller_profile", None)

        if seller is None:
            return False

        return (
            seller.status == "APPROVED"
            and seller.is_active
        )

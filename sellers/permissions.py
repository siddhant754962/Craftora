
from rest_framework.permissions import BasePermission


class IsArtist(BasePermission):

    message = "Only artists can register a seller shop."

    def has_permission(self, request, view):

        return (
            request.user.is_authenticated
            and request.user.role == "ARTIST"
        )


from rest_framework.permissions import BasePermission


class IsAdminUserRole(BasePermission):

    message = "Only administrators can manage sellers."

    def has_permission(self, request, view):

        user = request.user

        return (
            user.is_authenticated
            and (
                user.is_superuser
                or user.role == "ADMIN"
            )
        )

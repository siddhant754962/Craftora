
from django.shortcuts import render, get_object_or_404

from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated

from rest_framework_simplejwt.tokens import RefreshToken

from .models import Address
from .serializers import (
    RegisterSerializer,
    UserProfileSerializer,
    AddressSerializer,
)


# ==========================================
# USER REGISTRATION
# ==========================================

class RegisterView(generics.CreateAPIView):

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


# ==========================================
# USER PROFILE API
# ==========================================

class ProfileView(generics.RetrieveUpdateAPIView):

    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


# ==========================================
# LOGOUT API
# ==========================================

class LogoutView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        refresh_token = request.data.get("refresh")

        if not refresh_token:
            return Response(
                {"error": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            token = RefreshToken(refresh_token)

            if str(token["user_id"]) != str(request.user.pk):
                return Response(
                    {"error": "Invalid refresh token."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            token.blacklist()

            return Response(
                {"message": "Successfully logged out."},
                status=status.HTTP_200_OK
            )

        except Exception:
            return Response(
                {"error": "Invalid or expired refresh token."},
                status=status.HTTP_400_BAD_REQUEST
            )


# ==========================================
# ADDRESS LIST AND CREATE
# ==========================================

class AddressListCreateView(generics.ListCreateAPIView):

    serializer_class = AddressSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


# ==========================================
# ADDRESS DETAIL AND UPDATE
# ==========================================

class AddressDetailView(generics.RetrieveUpdateAPIView):

    serializer_class = AddressSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)


# ==========================================
# DELETE ADDRESS
# ==========================================

class AddressDeleteView(generics.DestroyAPIView):

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)


# ==========================================
# SET DEFAULT ADDRESS
# ==========================================

class SetDefaultAddressView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        address = get_object_or_404(
            Address,
            id=pk,
            user=request.user
        )

        address.is_default = True
        address.save(update_fields=["is_default", "updated_at"])

        return Response({
            "success": True,
            "message": "Default address updated successfully.",
            "address": AddressSerializer(address).data
        })


# ==========================================
# FRONTEND PAGES
# ==========================================

def login_page(request):
    return render(request, "accounts/login.html")


def register_page(request):
    return render(request, "accounts/register.html")


def address_page(request):
    return render(request, "accounts/addresses.html")


def profile_page(request):
    return render(request, "accounts/profile.html")

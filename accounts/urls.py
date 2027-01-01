
from django.urls import path
from django.urls import path

from . import views

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from .views import (
    RegisterView,
    ProfileView,
    LogoutView,
    AddressListCreateView,
    AddressDetailView,
    AddressDeleteView,
    SetDefaultAddressView,
    login_page,
    register_page,
    address_page,
    profile_page,
)


urlpatterns = [

    # ==================================
    # AUTHENTICATION APIs
    # ==================================

    path(
        "register/",
        RegisterView.as_view(),
        name="register"
    ),

    path(
        "login/",
        TokenObtainPairView.as_view(),
        name="login"
    ),

    path(
        "token/refresh/",
        TokenRefreshView.as_view(),
        name="token_refresh"
    ),

    path(
        "logout/",
        LogoutView.as_view(),
        name="logout"
    ),

    # ==================================
    # USER PROFILE API
    # ==================================

    path(
        "profile/",
        ProfileView.as_view(),
        name="profile"
    ),

    # ==================================
    # ADDRESS APIs
    # ==================================

    path(
        "addresses/",
        AddressListCreateView.as_view(),
        name="address-list-create"
    ),

    path(
        "addresses/<int:pk>/",
        AddressDetailView.as_view(),
        name="address-detail"
    ),

    path(
        "addresses/<int:pk>/delete/",
        AddressDeleteView.as_view(),
        name="address-delete"
    ),

    path(
        "addresses/<int:pk>/set-default/",
        SetDefaultAddressView.as_view(),
        name="set-default-address"
    ),

    # ==================================
    # FRONTEND PAGES
    # ==================================

    path(
        "login-page/",
        login_page,
        name="login-page"
    ),

    path(
        "register-page/",
        register_page,
        name="register-page"
    ),

    path(
        "addresses-page/",
        address_page,
        name="address-page"
    ),

    path(
        "profile-page/",
        profile_page,
        name="profile-page"
    ),

]

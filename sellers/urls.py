
from django.urls import path
from . import views


urlpatterns = [

    # ==========================================
    # SELLER FRONTEND PAGES
    # ==========================================

    # Seller Home
    path(
        "",
        views.seller_home_page,
        name="seller-home"
    ),

    # Seller Registration Page
    path(
        "register-page/",
        views.seller_register_page,
        name="seller-register-page"
    ),

    # Seller Dashboard Page
    path(
        "dashboard/",
        views.seller_dashboard_page,
        name="seller-dashboard-page"
    ),

    # Seller Products Page
    path(
        "products/",
        views.seller_products_page,
        name="seller-products-page"
    ),

    # Seller Analytics Page
    path(
        "analytics/",
        views.seller_analytics_page,
        name="seller-analytics-page"
    ),

    # Seller Profile Page
    path(
        "profile/",
        views.seller_profile_page,
        name="seller-profile-page"
    ),


    # ==========================================
    # SELLER REGISTRATION API
    # ==========================================

    path(
        "register/",
        views.SellerRegistrationView.as_view(),
        name="seller-register"
    ),


    # ==========================================
    # SELLER PROFILE API
    # ==========================================

    path(
        "profile-data/",
        views.SellerProfileView.as_view(),
        name="seller-profile"
    ),


    # ==========================================
    # PUBLIC SELLER SHOP
    # ==========================================

   # ==========================================
# PUBLIC SELLER SHOP FRONTEND
# ==========================================

path(
    "shop/<slug:slug>/",
    views.public_seller_shop_page,
    name="public-seller-shop"
),

# ==========================================
# PUBLIC SELLER SHOP API
# ==========================================

path(
    "shop-data/<slug:slug>/",
    views.PublicSellerShopView.as_view(),
    name="public-seller-shop-api"
),

    # ==========================================
    # SELLER DASHBOARD API
    # ==========================================

    path(
        "dashboard-data/",
        views.SellerDashboardView.as_view(),
        name="seller-dashboard"
    ),


    # ==========================================
    # SELLER PRODUCTS API
    # ==========================================

    # List and Create Products
    path(
        "products-data/",
        views.SellerProductListView.as_view(),
        name="seller-products"
    ),

    # Retrieve, Update and Delete Product
    path(
        "products/<int:pk>/",
        views.SellerProductDetailView.as_view(),
        name="seller-product-detail"
    ),


    # ==========================================
    # SELLER ANALYTICS API
    # ==========================================

    path(
        "analytics-api/",
        views.SellerAnalyticsView.as_view(),
        name="seller-analytics-api"
    ),


    # ==========================================
    # ADMIN SELLER MANAGEMENT API
    # ==========================================

    # Admin Seller List
    path(
        "admin/",
        views.AdminSellerListView.as_view(),
        name="admin-seller-list"
    ),

    # Admin Seller Detail
    path(
        "admin/<int:pk>/",
        views.AdminSellerDetailView.as_view(),
        name="admin-seller-detail"
    ),

]

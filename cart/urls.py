
from django.urls import path
from django.urls import path
from . import views
from .views import (
    AddToCartView,
    UpdateCartItemView,
    RemoveCartItemView,
    CartDetailView,
    AddToWishlistView,
    WishlistDetailView,
    RemoveWishlistItemView,
    MoveWishlistToCartView,
    cart_page,
)

urlpatterns = [

    # Cart HTML page
    path(
        "page/",
        cart_page,
        name="cart-page"
    ),

    # Cart APIs
    path(
        "add/",
        AddToCartView.as_view(),
        name="add-to-cart"
    ),

    path(
        "items/<int:pk>/update/",
        UpdateCartItemView.as_view(),
        name="update-cart-item"
    ),

    path(
        "items/<int:pk>/remove/",
        RemoveCartItemView.as_view(),
        name="remove-cart-item"
    ),

    path(
        "",
        CartDetailView.as_view(),
        name="cart-detail"
    ),

    # Wishlist APIs
    path(
        "wishlist/add/",
        AddToWishlistView.as_view(),
        name="add-to-wishlist"
    ),

    path(
        "wishlist/",
        WishlistDetailView.as_view(),
        name="wishlist-detail"
    ),

    path(
        "wishlist/items/<int:pk>/remove/",
        RemoveWishlistItemView.as_view(),
        name="remove-wishlist-item"
    ),

    path(
        "wishlist/items/<int:pk>/move-to-cart/",
        MoveWishlistToCartView.as_view(),
        name="move-wishlist-to-cart"
    ),
    path(
    "wishlist/page/",
    views.wishlist_page,
    name="wishlist-page"
),

]

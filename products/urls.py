from django.urls import path
from . import views

urlpatterns = [

    path(
        "",
        views.shop_page,
        name="shop"
    ),

    # ID-based URL
    path(
        "<int:product_id>/",
        views.product_detail_by_id,
        name="product-detail-by-id"
    ),

    # Slug-based URL
    path(
        "<slug:slug>/",
        views.product_detail_page,
        name="product-detail-page"
    ),

]
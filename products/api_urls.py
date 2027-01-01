
from django.urls import path

from . import views, image_views

urlpatterns = [

    # Categories API
    path(
        "categories/",
        views.CategoryListView.as_view(),
        name="category-list"
    ),

    # Products API
    path(
        "",
        views.ProductListCreateView.as_view(),
        name="product-list-create"
    ),

    path(
        "<int:pk>/",
        views.ProductDetailView.as_view(),
        name="product-detail"
    ),

    # Product Images
    path(
        "<int:product_id>/images/",
        image_views.ProductImageUploadView.as_view(),
        name="product-image-list-upload"
    ),

    path(
        "<int:product_id>/images/<int:pk>/",
        image_views.ProductImageDeleteView.as_view(),
        name="product-image-delete"
    ),

    path(
        "<int:product_id>/images/<int:image_id>/primary/",
        image_views.ProductPrimaryImageView.as_view(),
        name="product-image-primary"
    ),
]

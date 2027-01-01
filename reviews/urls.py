
from django.urls import path

from .views import (
    ProductReviewListCreateView,
    ReviewDetailView,
)

urlpatterns = [

    # Product Reviews - List and Create
    path(
        "",
        ProductReviewListCreateView.as_view(),
        name="review-list-create"
    ),

    # Review Detail, Update and Delete
    path(
        "<int:pk>/",
        ReviewDetailView.as_view(),
        name="review-detail"
    ),

]

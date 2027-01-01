from django.urls import path
from . import views

urlpatterns = [

    # Customer page
    path(
        "",
        views.custom_orders_page,
        name="custom-orders-page"
    ),

    # Artist dashboard page
    path(
        "artist/",
        views.artist_custom_orders_page,
        name="artist-custom-orders-page"
    ),

    # Customer APIs
    path(
        "api/",
        views.CustomOrderListCreateView.as_view(),
        name="custom-order-list-create"
    ),

    path(
        "api/<int:pk>/",
        views.CustomOrderDetailView.as_view(),
        name="custom-order-detail"
    ),

    # Artist APIs
    path(
        "artist/api/",
        views.ArtistCustomOrderListView.as_view(),
        name="artist-custom-order-list"
    ),

    path(
        "artist/api/<int:pk>/accept/",
        views.ArtistAcceptCustomOrderView.as_view(),
        name="artist-custom-order-accept"
    ),

    path(
        "artist/api/<int:pk>/reject/",
        views.ArtistRejectCustomOrderView.as_view(),
        name="artist-custom-order-reject"
    ),

    path(
        "artist/api/<int:pk>/status/",
        views.ArtistUpdateCustomOrderStatusView.as_view(),
        name="artist-custom-order-status"
    ),

]
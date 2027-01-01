
from django.db import transaction
from django.shortcuts import get_object_or_404

from rest_framework import generics, permissions, status
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied

from .models import Product, ProductImage
from .serializers import ProductImageSerializer


def can_manage_product(user, product):
    return (
        user.is_superuser
        or user.role == "ADMIN"
        or (
            user.role == "ARTIST"
            and product.artist_id == user.id
        )
    )


class ProductImageUploadView(generics.ListCreateAPIView):

    serializer_class = ProductImageSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_product(self):
        return get_object_or_404(
            Product,
            pk=self.kwargs["product_id"]
        )

    def get_queryset(self):
        return ProductImage.objects.filter(
            product_id=self.kwargs["product_id"]
        )

    def perform_create(self, serializer):

        product = self.get_product()

        if not can_manage_product(self.request.user, product):
            raise PermissionDenied(
                "You cannot upload images for this product."
            )

        with transaction.atomic():

            make_primary = serializer.validated_data.get(
                "is_primary", False
            )

            has_primary = ProductImage.objects.filter(
                product=product,
                is_primary=True
            ).exists()

            image = serializer.save(
                product=product,
                is_primary=make_primary or not has_primary
            )

            if image.is_primary:
                ProductImage.objects.filter(
                    product=product
                ).exclude(pk=image.pk).update(
                    is_primary=False
                )

                product.main_image = image.image
                product.save(update_fields=["main_image"])


class ProductImageDeleteView(generics.DestroyAPIView):

    serializer_class = ProductImageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ProductImage.objects.filter(
            product_id=self.kwargs["product_id"]
        )

    def perform_destroy(self, instance):

        product = instance.product

        if not can_manage_product(self.request.user, product):
            raise PermissionDenied(
                "You cannot delete this image."
            )

        with transaction.atomic():

            was_primary = instance.is_primary

            instance.delete()

            if was_primary:

                next_image = ProductImage.objects.filter(
                    product=product
                ).order_by("-created_at").first()

                if next_image:
                    next_image.is_primary = True
                    next_image.save(update_fields=["is_primary"])
                    product.main_image = next_image.image

                else:
                    product.main_image = None

                product.save(update_fields=["main_image"])


class ProductPrimaryImageView(generics.GenericAPIView):

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, product_id, image_id):

        product = get_object_or_404(
            Product,
            pk=product_id
        )

        if not can_manage_product(request.user, product):
            raise PermissionDenied(
                "You cannot change this product's primary image."
            )

        image = get_object_or_404(
            ProductImage,
            pk=image_id,
            product=product
        )

        with transaction.atomic():

            ProductImage.objects.filter(
                product=product
            ).update(is_primary=False)

            image.is_primary = True
            image.save(update_fields=["is_primary"])

            product.main_image = image.image
            product.save(update_fields=["main_image"])

        return Response(
            {
                "message": "Primary image updated successfully.",
                "image_id": image.id
            },
            status=status.HTTP_200_OK
        )

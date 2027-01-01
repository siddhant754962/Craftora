
from django.shortcuts import get_object_or_404, render
from django.db import transaction

from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError

from .models import Cart, CartItem, Wishlist, WishlistItem
from .serializers import CartSerializer, WishlistSerializer
from .validators import validate_product_availability, validate_cart_quantity

from products.models import Product


# =====================================================
# 1. ADD PRODUCT TO CART
# =====================================================

class AddToCartView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        product_id = request.data.get("product_id")
        quantity = request.data.get("quantity", 1)

        if not product_id:
            return Response(
                {"error": "Product ID is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            quantity = int(quantity)

            if quantity < 1:
                raise ValueError

        except (ValueError, TypeError):
            return Response(
                {"error": "Quantity must be a positive integer."},
                status=status.HTTP_400_BAD_REQUEST
            )

        product = get_object_or_404(
            Product.objects.select_related(
                "artist",
                "artist__seller_profile"
            ),
            id=product_id
        )

        try:
            validate_cart_quantity(product, quantity)

            with transaction.atomic():

                cart, created = Cart.objects.get_or_create(
                    user=request.user
                )

                cart_item = CartItem.objects.filter(
                    cart=cart,
                    product=product
                ).first()

                if cart_item:

                    new_quantity = cart_item.quantity + quantity

                    validate_cart_quantity(
                        product,
                        new_quantity
                    )

                    cart_item.quantity = new_quantity
                    cart_item.save()

                else:

                    CartItem.objects.create(
                        cart=cart,
                        product=product,
                        quantity=quantity
                    )

        except ValidationError as e:
            return Response(
                {"error": e.detail},
                status=status.HTTP_400_BAD_REQUEST
            )

        cart.refresh_from_db()

        return Response(
            {
                "success": True,
                "message": "Product added to cart successfully.",
                "cart": CartSerializer(cart).data
            },
            status=status.HTTP_201_CREATED
        )


# =====================================================
# 2. UPDATE CART ITEM QUANTITY
# =====================================================

class UpdateCartItemView(APIView):

    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):

        cart = get_object_or_404(
            Cart,
            user=request.user
        )

        cart_item = get_object_or_404(
            CartItem.objects.select_related(
                "product",
                "product__artist",
                "product__artist__seller_profile"
            ),
            id=pk,
            cart=cart
        )

        quantity = request.data.get("quantity")

        try:
            quantity = int(quantity)

            if quantity < 1:
                raise ValueError

        except (ValueError, TypeError):
            return Response(
                {"error": "Quantity must be a positive integer."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            validate_cart_quantity(
                cart_item.product,
                quantity
            )

        except ValidationError as e:
            return Response(
                {"error": e.detail},
                status=status.HTTP_400_BAD_REQUEST
            )

        cart_item.quantity = quantity
        cart_item.save()

        return Response({
            "success": True,
            "message": "Cart item updated successfully.",
            "cart": CartSerializer(cart).data
        })


# =====================================================
# 3. REMOVE CART ITEM
# =====================================================

class RemoveCartItemView(APIView):

    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):

        cart = get_object_or_404(
            Cart,
            user=request.user
        )

        cart_item = get_object_or_404(
            CartItem,
            id=pk,
            cart=cart
        )

        cart_item.delete()

        return Response({
            "success": True,
            "message": "Product removed from cart."
        })


# =====================================================
# 4. CUSTOMER CART DETAILS
# =====================================================

class CartDetailView(generics.RetrieveAPIView):

    serializer_class = CartSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):

        cart, created = Cart.objects.get_or_create(
            user=self.request.user
        )

        return (
            Cart.objects
            .prefetch_related(
                "items__product",
                "items__product__artist",
                "items__product__category",
                "items__product__images",
            )
            .get(pk=cart.pk)
        )


# =====================================================
# 5. ADD PRODUCT TO WISHLIST
# =====================================================

class AddToWishlistView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        product_id = request.data.get("product_id")

        if not product_id:
            return Response(
                {"error": "Product ID is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        product = get_object_or_404(
            Product.objects.select_related(
                "artist",
                "artist__seller_profile"
            ),
            id=product_id
        )

        try:
            validate_product_availability(product)

        except ValidationError as e:
            return Response(
                {"error": e.detail},
                status=status.HTTP_400_BAD_REQUEST
            )

        wishlist, created = Wishlist.objects.get_or_create(
            user=request.user
        )

        wishlist_item, item_created = (
            WishlistItem.objects.get_or_create(
                wishlist=wishlist,
                product=product
            )
        )

        message = (
            "Product added to wishlist successfully."
            if item_created
            else "Product is already in your wishlist."
        )

        return Response(
            {
                "success": True,
                "message": message,
                "wishlist": WishlistSerializer(wishlist).data
            },
            status=(
                status.HTTP_201_CREATED
                if item_created
                else status.HTTP_200_OK
            )
        )


# =====================================================
# 6. CUSTOMER WISHLIST DETAILS
# =====================================================

class WishlistDetailView(generics.RetrieveAPIView):

    serializer_class = WishlistSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):

        wishlist, created = Wishlist.objects.get_or_create(
            user=self.request.user
        )

        return (
            Wishlist.objects
            .prefetch_related(
                "items__product",
                "items__product__artist",
                "items__product__category",
                "items__product__images",
            )
            .get(pk=wishlist.pk)
        )


# =====================================================
# 7. REMOVE WISHLIST ITEM
# =====================================================

class RemoveWishlistItemView(APIView):

    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):

        wishlist = get_object_or_404(
            Wishlist,
            user=request.user
        )

        wishlist_item = get_object_or_404(
            WishlistItem,
            id=pk,
            wishlist=wishlist
        )

        wishlist_item.delete()

        return Response({
            "success": True,
            "message": "Product removed from wishlist."
        })


# =====================================================
# 8. MOVE WISHLIST PRODUCT TO CART
# =====================================================

class MoveWishlistToCartView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        wishlist = get_object_or_404(
            Wishlist,
            user=request.user
        )

        wishlist_item = get_object_or_404(
            WishlistItem.objects.select_related(
                "product",
                "product__artist",
                "product__artist__seller_profile"
            ),
            id=pk,
            wishlist=wishlist
        )

        product = wishlist_item.product

        try:
            with transaction.atomic():

                validate_product_availability(product)

                cart, created = Cart.objects.get_or_create(
                    user=request.user
                )

                cart_item = CartItem.objects.filter(
                    cart=cart,
                    product=product
                ).first()

                new_quantity = (
                    cart_item.quantity + 1
                    if cart_item
                    else 1
                )

                validate_cart_quantity(
                    product,
                    new_quantity
                )

                if cart_item:

                    cart_item.quantity = new_quantity
                    cart_item.save()

                else:

                    CartItem.objects.create(
                        cart=cart,
                        product=product,
                        quantity=1
                    )

                wishlist_item.delete()

        except ValidationError as e:
            return Response(
                {"error": e.detail},
                status=status.HTTP_400_BAD_REQUEST
            )

        cart.refresh_from_db()

        return Response({
            "success": True,
            "message": "Product moved to cart successfully.",
            "cart": CartSerializer(cart).data
        })
# ==========================================
# CUSTOMER CART HTML PAGE
# ==========================================

def cart_page(request):
    return render(request, "cart/cart.html")


def wishlist_page(request):
    return render(request, "cart/wishlist.html")
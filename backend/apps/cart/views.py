from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cart.models import Cart, CartItem
from apps.cart.serializers import (
    AddCartItemSerializer,
    CartSerializer,
    MergeCartSerializer,
    UpdateCartItemSerializer,
)
from apps.products.models import Product


def _get_or_create_cart(user) -> Cart:
    cart, _ = Cart.objects.get_or_create(user=user)
    return Cart.objects.prefetch_related(
        "items__product__category",
        "items__product__images",
    ).get(pk=cart.pk)


def _serialize_cart(cart: Cart, request) -> dict:
    cart = Cart.objects.prefetch_related(
        "items__product__category",
        "items__product__images",
    ).get(pk=cart.pk)
    return CartSerializer(cart, context={"request": request}).data


class CartView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cart = _get_or_create_cart(request.user)
        return Response(_serialize_cart(cart, request), status=status.HTTP_200_OK)

    def delete(self, request):
        cart = _get_or_create_cart(request.user)
        cart.items.all().delete()
        return Response(_serialize_cart(cart, request), status=status.HTTP_200_OK)


class CartItemCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = AddCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product_id = serializer.validated_data["productId"]
        quantity = serializer.validated_data["quantity"]
        product = get_object_or_404(Product, pk=product_id, is_active=True)

        if product.stock <= 0:
            return Response(
                {"detail": "This product is currently out of stock."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            cart = _get_or_create_cart(request.user)
            item, created = CartItem.objects.get_or_create(
                cart=cart,
                product=product,
                defaults={"quantity": min(quantity, product.stock)},
            )
            if not created:
                item.quantity = min(item.quantity + quantity, product.stock)
                item.save(update_fields=["quantity"])

        return Response(_serialize_cart(cart, request), status=status.HTTP_200_OK)


class CartItemDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, product_id: int):
        serializer = UpdateCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        cart = _get_or_create_cart(request.user)
        item = get_object_or_404(CartItem, cart=cart, product_id=product_id)
        if item.product.stock <= 0:
            item.delete()
            return Response(
                {"detail": "Product is out of stock and was removed from your cart."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        item.quantity = min(serializer.validated_data["quantity"], item.product.stock)
        item.save(update_fields=["quantity"])
        return Response(_serialize_cart(cart, request), status=status.HTTP_200_OK)

    def delete(self, request, product_id: int):
        cart = _get_or_create_cart(request.user)
        CartItem.objects.filter(cart=cart, product_id=product_id).delete()
        return Response(_serialize_cart(cart, request), status=status.HTTP_200_OK)


class CartMergeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = MergeCartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            cart = _get_or_create_cart(request.user)
            for entry in serializer.validated_data["items"]:
                product = Product.objects.filter(pk=entry["productId"], is_active=True, stock__gt=0).first()
                if not product:
                    continue
                item, created = CartItem.objects.get_or_create(
                    cart=cart,
                    product=product,
                    defaults={"quantity": min(entry["quantity"], product.stock)},
                )
                if not created:
                    item.quantity = min(item.quantity + entry["quantity"], product.stock)
                    item.save(update_fields=["quantity"])

        return Response(_serialize_cart(cart, request), status=status.HTTP_200_OK)

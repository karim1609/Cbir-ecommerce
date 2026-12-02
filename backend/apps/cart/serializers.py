from decimal import Decimal
from rest_framework import serializers

from apps.cart.models import Cart, CartItem
from apps.products.serializers import ProductSerializer


class CartItemSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)

    class Meta:
        model = CartItem
        fields = ["id", "product", "quantity"]


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    subtotal = serializers.SerializerMethodField()
    tax = serializers.SerializerMethodField()
    total = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ["items", "subtotal", "tax", "total"]

    def get_subtotal(self, obj) -> float:
        total = sum((item.product.price * item.quantity for item in obj.items.all()), Decimal("0.00"))
        return float(round(total, 2))

    def get_tax(self, obj) -> float:
        subtotal = sum((item.product.price * item.quantity for item in obj.items.all()), Decimal("0.00"))
        return float(round(subtotal * Decimal("0.10"), 2))

    def get_total(self, obj) -> float:
        subtotal = sum((item.product.price * item.quantity for item in obj.items.all()), Decimal("0.00"))
        tax = round(subtotal * Decimal("0.10"), 2)
        return float(round(subtotal + tax, 2))


class AddCartItemSerializer(serializers.Serializer):
    productId = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1, max_value=100, default=1)


class UpdateCartItemSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1, max_value=100)


class MergeCartSerializer(serializers.Serializer):
    items = AddCartItemSerializer(many=True)

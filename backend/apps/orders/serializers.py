from rest_framework import serializers

from apps.orders.models import Order, OrderItem, Payment
from apps.products.serializers import ProductSerializer


class ShippingAddressInputSerializer(serializers.Serializer):
    fullName = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=20)
    street = serializers.CharField(max_length=255)
    city = serializers.CharField(max_length=100)
    state = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    postalCode = serializers.CharField(max_length=20)
    country = serializers.CharField(max_length=100)


class CheckoutItemInputSerializer(serializers.Serializer):
    productId = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1, max_value=100)


class CheckoutSerializer(serializers.Serializer):
    shippingAddress = ShippingAddressInputSerializer()
    paymentMethod = serializers.ChoiceField(
        choices=[Payment.Method.CARD, Payment.Method.CASH_ON_DELIVERY]
    )
    cardBrand = serializers.CharField(max_length=32, required=False, allow_blank=True, default="Sandbox Visa")
    cardLast4 = serializers.CharField(max_length=4, required=False, allow_blank=True, default="4242")
    simulateOutcome = serializers.ChoiceField(
        choices=["succeed", "fail"],
        required=False,
        default="succeed",
    )
    items = CheckoutItemInputSerializer(many=True, required=False)


class PaymentSerializer(serializers.ModelSerializer):
    paymentMethod = serializers.CharField(source="payment_method")
    transactionId = serializers.CharField(source="transaction_id")
    cardBrand = serializers.CharField(source="card_brand")
    cardLast4 = serializers.CharField(source="card_last4")
    failureReason = serializers.CharField(source="failure_reason")
    paidAt = serializers.DateTimeField(source="paid_at", format="%Y-%m-%dT%H:%M:%SZ", allow_null=True)
    createdAt = serializers.DateTimeField(source="created_at", format="%Y-%m-%dT%H:%M:%SZ")
    amount = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = [
            "id",
            "paymentMethod",
            "provider",
            "transactionId",
            "amount",
            "currency",
            "status",
            "cardBrand",
            "cardLast4",
            "failureReason",
            "paidAt",
            "createdAt",
        ]

    def get_amount(self, obj) -> float:
        return float(obj.amount)


class OrderItemSerializer(serializers.ModelSerializer):
    product = serializers.SerializerMethodField()
    productName = serializers.CharField(source="product_name")
    price = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = ["id", "product", "productName", "quantity", "price"]

    def get_price(self, obj) -> float:
        return float(obj.unit_price)

    def get_product(self, obj):
        if obj.product:
            return ProductSerializer(obj.product, context=self.context).data
        return {
            "id": 0,
            "name": obj.product_name,
            "slug": "",
            "description": "",
            "price": float(obj.unit_price),
            "category": {"id": 0, "name": "Catalog", "slug": "catalog", "description": "", "image": "", "productCount": 0},
            "images": [],
            "rating": 0,
            "reviewCount": 0,
            "inStock": False,
            "stockCount": 0,
            "tags": [],
            "brand": "",
            "isFeatured": False,
            "isTrending": False,
            "createdAt": "",
        }


class OrderSerializer(serializers.ModelSerializer):
    orderNumber = serializers.CharField(source="order_number")
    items = OrderItemSerializer(many=True, read_only=True)
    subtotal = serializers.SerializerMethodField()
    tax = serializers.SerializerMethodField()
    shipping = serializers.SerializerMethodField()
    total = serializers.SerializerMethodField()
    shippingAddress = serializers.SerializerMethodField()
    payment = serializers.SerializerMethodField()
    createdAt = serializers.DateTimeField(source="created_at", format="%Y-%m-%dT%H:%M:%SZ")
    updatedAt = serializers.DateTimeField(source="updated_at", format="%Y-%m-%dT%H:%M:%SZ")

    class Meta:
        model = Order
        fields = [
            "id",
            "orderNumber",
            "status",
            "items",
            "subtotal",
            "tax",
            "shipping",
            "total",
            "shippingAddress",
            "payment",
            "createdAt",
            "updatedAt",
        ]

    def get_subtotal(self, obj) -> float:
        return float(obj.subtotal)

    def get_tax(self, obj) -> float:
        return float(obj.tax)

    def get_shipping(self, obj) -> float:
        return float(obj.shipping_cost)

    def get_total(self, obj) -> float:
        return float(obj.total)

    def get_shippingAddress(self, obj) -> dict:
        return {
            "fullName": obj.shipping_full_name,
            "phone": obj.shipping_phone,
            "street": obj.shipping_address,
            "city": obj.shipping_city,
            "state": obj.shipping_state,
            "postalCode": obj.shipping_postal_code,
            "country": obj.shipping_country,
        }

    def get_payment(self, obj):
        latest = obj.latest_payment
        if not latest:
            return None
        return PaymentSerializer(latest).data

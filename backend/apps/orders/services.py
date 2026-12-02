"""Atomic checkout, stock management, and order cancellation services."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.db.models import F

from apps.cart.models import Cart
from apps.orders.models import Order, OrderItem, Payment
from apps.orders.payments import PaymentGatewayError, get_payment_gateway
from apps.products.models import Product

TAX_RATE = Decimal("0.10")
FREE_SHIPPING_THRESHOLD = Decimal("50.00")
STANDARD_SHIPPING_COST = Decimal("9.99")


class CheckoutError(Exception):
    """Raised when cart/stock validation or payment fails during checkout."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


def _quantize(amount: Decimal) -> Decimal:
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def execute_checkout(user, validated_data: dict, raw_payload: dict) -> tuple[Order, Payment]:
    """Create Order + OrderItems + Payment atomically from authoritative DB prices/stock."""
    shipping = validated_data["shippingAddress"]
    payment_method = validated_data["paymentMethod"]

    # Guard against forbidden raw card fields anywhere in request payload
    for forbidden in ("cardNumber", "card_number", "cvv", "cvc", "pan"):
        if forbidden in raw_payload:
            raise CheckoutError(
                "Raw card numbers and CVV must never be transmitted or stored.",
                status_code=400,
            )

    gateway = get_payment_gateway(payment_method)

    with transaction.atomic():
        cart = Cart.objects.filter(user=user).prefetch_related("items").first()
        cart_items = list(cart.items.all()) if cart else []

        requested_lines: list[tuple[int, int]] = []
        if cart_items:
            requested_lines = [(ci.product_id, ci.quantity) for ci in cart_items]
        elif validated_data.get("items"):
            requested_lines = [
                (entry["productId"], entry["quantity"]) for entry in validated_data["items"]
            ]

        if not requested_lines:
            raise CheckoutError("Your cart is empty.")

        product_ids = [pid for pid, _ in requested_lines]
        locked_products = {
            p.id: p
            for p in Product.objects.select_for_update().filter(id__in=product_ids, is_active=True)
        }

        order_lines: list[tuple[Product, int, Decimal]] = []
        subtotal = Decimal("0.00")

        for product_id, qty in requested_lines:
            product = locked_products.get(product_id)
            if product is None:
                raise CheckoutError(f"Product #{product_id} is no longer available.")
            if qty <= 0:
                raise CheckoutError("Item quantity must be at least 1.")
            if product.stock < qty:
                raise CheckoutError(
                    f"Insufficient stock for '{product.name}' (available: {product.stock})."
                )
            unit_price = _quantize(product.price)
            subtotal += unit_price * qty
            order_lines.append((product, qty, unit_price))

        subtotal = _quantize(subtotal)
        tax = _quantize(subtotal * TAX_RATE)
        shipping_cost = Decimal("0.00") if subtotal >= FREE_SHIPPING_THRESHOLD else STANDARD_SHIPPING_COST
        total = _quantize(subtotal + tax + shipping_cost)

        order = Order.objects.create(
            user=user,
            status=Order.Status.PENDING,
            subtotal=subtotal,
            tax=tax,
            shipping_cost=shipping_cost,
            total=total,
            shipping_full_name=shipping["fullName"].strip(),
            shipping_phone=shipping["phone"].strip(),
            shipping_address=shipping["street"].strip(),
            shipping_city=shipping["city"].strip(),
            shipping_state=shipping.get("state", "").strip(),
            shipping_postal_code=shipping["postalCode"].strip(),
            shipping_country=shipping["country"].strip(),
        )

        OrderItem.objects.bulk_create(
            [
                OrderItem(
                    order=order,
                    product=product,
                    product_name=product.name,
                    quantity=qty,
                    unit_price=unit_price,
                )
                for product, qty, unit_price in order_lines
            ]
        )

        try:
            result = gateway.process(order, validated_data)
        except PaymentGatewayError as exc:
            raise CheckoutError(str(exc), status_code=400) from exc

        payment = Payment.objects.create(
            order=order,
            user=user,
            payment_method=payment_method,
            provider=result.provider,
            transaction_id=result.transaction_id,
            amount=total,
            currency="USD",
            status=result.status,
            card_brand=result.card_brand,
            card_last4=result.card_last4,
            failure_reason=result.failure_reason,
            paid_at=result.paid_at,
        )

        if result.status == Payment.Status.FAILED:
            raise CheckoutError(
                result.failure_reason or "Payment was declined.",
                status_code=402,
            )

        if result.status == Payment.Status.SUCCEEDED:
            order.status = Order.Status.PROCESSING
            order.save(update_fields=["status", "updated_at"])

        # Decrement product stock atomically
        for product, qty, _ in order_lines:
            Product.objects.filter(pk=product.pk).update(stock=F("stock") - qty)

        # Clear persisted cart
        if cart:
            cart.items.all().delete()

        return order, payment


def cancel_user_order(user, order_number: str) -> Order:
    """Cancel an eligible order owned by ``user`` and restore product stock."""
    with transaction.atomic():
        order = (
            Order.objects.select_for_update()
            .prefetch_related("items", "payments")
            .filter(user=user, order_number=order_number)
            .first()
        )
        if order is None:
            raise CheckoutError("Order not found.", status_code=404)

        if order.status not in (Order.Status.PENDING, Order.Status.PROCESSING):
            raise CheckoutError(
                f"Orders in '{order.status}' status cannot be cancelled.",
                status_code=400,
            )

        for item in order.items.all():
            if item.product_id:
                Product.objects.filter(pk=item.product_id).update(
                    stock=F("stock") + item.quantity
                )

        order.status = Order.Status.CANCELLED
        order.save(update_fields=["status", "updated_at"])

        latest_payment = order.latest_payment
        if latest_payment and latest_payment.status == Payment.Status.SUCCEEDED:
            latest_payment.status = Payment.Status.REFUNDED
            latest_payment.save(update_fields=["status", "updated_at"])

        return order

from django.test import TestCase
from rest_framework.test import APIClient

from apps.categories.models import Category
from apps.orders.models import Order, Payment
from apps.products.models import Product
from apps.users.models import User


class OrderAndPaymentTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="buyer",
            email="buyer@example.com",
            password="StrongPassword123!",
        )
        self.other_user = User.objects.create_user(
            username="other",
            email="other@example.com",
            password="StrongPassword123!",
        )
        self.category = Category.objects.create(name="Watches", slug="watches")
        self.product = Product.objects.create(
            external_id=7001,
            name="Automatic Dive Watch",
            slug="automatic-dive-watch-7001",
            price="100.00",
            stock=5,
            category=self.category,
        )
        self.shipping = {
            "fullName": "Karim Erradi",
            "phone": "+212611223344",
            "street": "123 Market St",
            "city": "Casablanca",
            "state": "Casablanca-Settat",
            "postalCode": "20000",
            "country": "Morocco",
        }
        self.client.force_authenticate(user=self.user)

    def test_sandbox_card_checkout_deducts_stock_and_records_payment(self):
        self.client.post("/api/cart/items/", {"productId": self.product.id, "quantity": 2}, format="json")

        res = self.client.post(
            "/api/orders/checkout/",
            {
                "shippingAddress": self.shipping,
                "paymentMethod": "card",
                "cardBrand": "Visa",
                "cardLast4": "4242",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["status"], "processing")
        self.assertEqual(data["subtotal"], 200.0)
        self.assertEqual(data["tax"], 20.0)
        self.assertEqual(data["shipping"], 0.0)
        self.assertEqual(data["total"], 220.0)
        self.assertEqual(data["payment"]["status"], "succeeded")
        self.assertEqual(data["payment"]["cardLast4"], "4242")

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)

        # Other user cannot access this order
        self.client.force_authenticate(user=self.other_user)
        other_res = self.client.get(f"/api/orders/{data['orderNumber']}/")
        self.assertEqual(other_res.status_code, 404)

    def test_rejects_raw_card_number_or_cvv_and_rolls_back_declined_payment(self):
        self.client.post("/api/cart/items/", {"productId": self.product.id, "quantity": 1}, format="json")

        bad_res = self.client.post(
            "/api/orders/checkout/",
            {
                "shippingAddress": self.shipping,
                "paymentMethod": "card",
                "cardNumber": "4242424242424242",
                "cvv": "123",
            },
            format="json",
        )
        self.assertEqual(bad_res.status_code, 400)

        fail_res = self.client.post(
            "/api/orders/checkout/",
            {
                "shippingAddress": self.shipping,
                "paymentMethod": "card",
                "cardBrand": "Visa",
                "cardLast4": "0002",
                "simulateOutcome": "fail",
            },
            format="json",
        )
        self.assertEqual(fail_res.status_code, 402)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(Payment.objects.count(), 0)

    def test_cash_on_delivery_and_cancel_restores_stock(self):
        res = self.client.post(
            "/api/orders/checkout/",
            {
                "shippingAddress": self.shipping,
                "paymentMethod": "cash_on_delivery",
                "items": [{"productId": self.product.id, "quantity": 1}],
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["status"], "pending")
        self.assertEqual(data["payment"]["paymentMethod"], "cash_on_delivery")
        self.assertEqual(data["payment"]["status"], "pending")

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 4)

        cancel_res = self.client.post(f"/api/orders/{data['orderNumber']}/cancel/")
        self.assertEqual(cancel_res.status_code, 200)
        self.assertEqual(cancel_res.json()["status"], "cancelled")
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)

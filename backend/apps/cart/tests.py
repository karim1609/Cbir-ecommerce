from django.test import TestCase
from rest_framework.test import APIClient

from apps.categories.models import Category
from apps.products.models import Product
from apps.users.models import User


class CartAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="shopper",
            email="shopper@example.com",
            password="StrongPassword123!",
        )
        self.category = Category.objects.create(name="Electronics", slug="electronics")
        self.product = Product.objects.create(
            external_id=8001,
            name="Studio Headphones",
            slug="studio-headphones-8001",
            price="50.00",
            stock=3,
            category=self.category,
        )
        self.client.force_authenticate(user=self.user)

    def test_add_update_merge_and_stock_cap(self):
        res = self.client.post(
            "/api/cart/items/",
            {"productId": self.product.id, "quantity": 2},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["subtotal"], 100.0)
        self.assertEqual(res.json()["items"][0]["quantity"], 2)

        # Merge caps at stock=3
        merge_res = self.client.post(
            "/api/cart/merge/",
            {"items": [{"productId": self.product.id, "quantity": 5}]},
            format="json",
        )
        self.assertEqual(merge_res.status_code, 200)
        self.assertEqual(merge_res.json()["items"][0]["quantity"], 3)

        # Delete item
        del_res = self.client.delete(f"/api/cart/items/{self.product.id}/")
        self.assertEqual(del_res.status_code, 200)
        self.assertEqual(del_res.json()["items"], [])

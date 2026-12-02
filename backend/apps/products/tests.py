from django.test import TestCase
from rest_framework.test import APIClient

from apps.categories.models import Category
from apps.products.models import Product


class ProductTextSearchTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.watches = Category.objects.create(name="Mens Watches", slug="mens-watches")
        self.shoes = Category.objects.create(name="Mens Shoes", slug="mens-shoes")

        Product.objects.create(
            external_id=9001,
            name="Brown Leather Belt Watch",
            slug="brown-leather-belt-watch-9001",
            description="Classic leather strap analog timepiece.",
            brand="Fashion Co.",
            price="89.99",
            stock=12,
            category=self.watches,
        )
        Product.objects.create(
            external_id=9002,
            name="Nike Air Jordan 1 Red",
            slug="nike-air-jordan-1-red-9002",
            description="High-top basketball sneakers.",
            brand="Nike",
            price="149.99",
            stock=8,
            category=self.shoes,
        )

    def test_search_matches_name_brand_category_and_multi_word_query(self):
        # Single-word name match
        res = self.client.get("/api/products/", {"search": "Jordan"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["count"], 1)
        self.assertEqual(res.json()["results"][0]["name"], "Nike Air Jordan 1 Red")

        # Multi-word match across category + title
        res_multi = self.client.get("/api/products/", {"search": "mens leather"})
        self.assertEqual(res_multi.status_code, 200)
        self.assertEqual(res_multi.json()["count"], 1)
        self.assertEqual(res_multi.json()["results"][0]["name"], "Brown Leather Belt Watch")

        # Sort name_desc
        res_sort = self.client.get("/api/products/", {"sortBy": "name_desc"})
        self.assertEqual(res_sort.status_code, 200)
        names = [item["name"] for item in res_sort.json()["results"]]
        self.assertEqual(names, ["Nike Air Jordan 1 Red", "Brown Leather Belt Watch"])

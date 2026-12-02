import io
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import torch
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework.test import APIClient

from apps.categories.models import Category
from apps.image_processing.services.feature_extractor import (
    EMBEDDING_DIM,
    DINOv2FeatureExtractor,
    reset_extractor,
)
from apps.image_processing.services.indexing import index_product_image
from apps.products.models import Product, ProductImage


def _make_png(color=(255, 0, 0), size=(64, 64)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=color).save(buf, format="PNG")
    return buf.getvalue()


class _FakeProcessor:
    def __call__(self, images, return_tensors="pt"):
        if not isinstance(images, list):
            images = [images]
        rows = []
        for img in images:
            arr = np.asarray(img.resize((16, 16)), dtype=np.float32) / 255.0
            rows.append(torch.tensor(arr.mean(axis=(0, 1)), dtype=torch.float32))
        return {"pixel_values": torch.stack(rows, dim=0)}


class _FakeModel:
    def to(self, device):
        return self

    def eval(self):
        return self

    def __call__(self, **inputs):
        pv = inputs["pixel_values"]
        hidden = torch.zeros((pv.shape[0], 5, EMBEDDING_DIM), dtype=torch.float32)
        for i in range(pv.shape[0]):
            hidden[i, 0, :3] = pv[i] + 0.1
            hidden[i, 0, 3:] = 0.05
        return SimpleNamespace(last_hidden_state=hidden)


class ImageSearchAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.temp_media = tempfile.TemporaryDirectory()
        self.category = Category.objects.create(name="Watches", slug="watches")
        self.extractor = DINOv2FeatureExtractor(
            processor=_FakeProcessor(),
            model=_FakeModel(),
            device="cpu",
        )

    def tearDown(self):
        self.temp_media.cleanup()
        reset_extractor()

    @override_settings(CBIR_AUTO_INDEX_ON_SAVE=False)
    def test_post_image_search_returns_top_5_ranked_products(self):
        with override_settings(MEDIA_ROOT=self.temp_media.name):
            palette = [
                (250, 20, 20),
                (200, 40, 40),
                (20, 250, 20),
                (20, 20, 250),
                (240, 240, 20),
                (20, 240, 240),
            ]
            for idx, color in enumerate(palette, start=1):
                product = Product.objects.create(
                    external_id=2000 + idx,
                    name=f"Watch #{idx}",
                    slug=f"watch-{idx}",
                    price=f"{100 + idx}.00",
                    stock=5,
                    category=self.category,
                )
                prod_img = ProductImage.objects.create(
                    product=product,
                    image=SimpleUploadedFile(
                        f"watch_{idx}.png",
                        _make_png(color=color),
                        content_type="image/png",
                    ),
                    is_primary=True,
                )
                index_product_image(prod_img, extractor=self.extractor)

            query_upload = SimpleUploadedFile(
                "query.png",
                _make_png(color=(250, 20, 20)),
                content_type="image/png",
            )
            with patch(
                "apps.search.services.get_extractor",
                return_value=self.extractor,
            ):
                response = self.client.post(
                    "/api/search/image/",
                    {"image": query_upload},
                    format="multipart",
                )

            self.assertEqual(response.status_code, 200)
            payload = response.json()
            self.assertEqual(payload["embedding_dim"], 384)
            self.assertEqual(payload["count"], 5)
            self.assertEqual(len(payload["results"]), 5)
            self.assertEqual(payload["results"][0]["rank"], 1)
            self.assertEqual(payload["results"][0]["name"], "Watch #1")
            self.assertIn("similarity", payload["results"][0])
            self.assertIn("image_url", payload["results"][0])
            self.assertNotIn(self.temp_media.name, str(payload))

    def test_post_image_search_rejects_invalid_upload(self):
        bad_file = SimpleUploadedFile(
            "bad.jpg",
            b"not-a-valid-image",
            content_type="image/jpeg",
        )
        with patch("apps.search.services.get_extractor", return_value=self.extractor):
            response = self.client.post(
                "/api/search/image/",
                {"image": bad_file},
                format="multipart",
            )
        self.assertEqual(response.status_code, 400)

import io
import os
import tempfile
from types import SimpleNamespace
from unittest import skipUnless
from unittest.mock import patch

import numpy as np
import torch
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from PIL import Image

from apps.categories.models import Category
from apps.image_processing.exceptions import (
    InvalidImageError,
    ModelInitializationError,
)
from apps.image_processing.models import ImageFeature
from apps.image_processing.services.feature_extractor import (
    DINOV2_MODEL_ID,
    EMBEDDING_DIM,
    DINOv2FeatureExtractor,
    _resolve_device,
    get_extractor,
    reset_extractor,
)
from apps.image_processing.services.indexing import (
    index_product_image,
    index_product_images_batch,
)
from apps.image_processing.services.preprocessing import ImagePreprocessor
from apps.image_processing.services.retrieval import TOP_K, SimilarityRetriever
from apps.image_processing.services.similarity import (
    batch_cosine_similarity,
    cosine_similarity,
    l2_normalize,
)
from apps.products.models import Product, ProductImage


def _image_bytes(mode: str = "RGB", size: tuple[int, int] = (64, 64), fmt: str = "PNG", color=(120, 60, 200)) -> bytes:
    buf = io.BytesIO()
    if mode == "L":
        img = Image.new("L", size, color=128)
    elif mode == "RGBA":
        img = Image.new("RGBA", size, color=(color[0], color[1], color[2], 128))
    else:
        img = Image.new("RGB", size, color=color)
    img.save(buf, format=fmt)
    return buf.getvalue()


class _FakeProcessor:
    def __call__(self, images, return_tensors="pt"):
        if not isinstance(images, list):
            images = [images]
        # Encode average RGB intensity into deterministic tensor so different colors yield distinct vectors
        rows = []
        for img in images:
            arr = np.asarray(img.resize((16, 16)), dtype=np.float32) / 255.0
            mean_rgb = arr.mean(axis=(0, 1))
            rows.append(torch.tensor(mean_rgb, dtype=torch.float32))
        return {"pixel_values": torch.stack(rows, dim=0)}


class _FakeModel:
    def __init__(self):
        self.device = "cpu"
        self.eval_called = False

    def to(self, device):
        self.device = device
        return self

    def eval(self):
        self.eval_called = True
        return self

    def __call__(self, **inputs):
        pixel_values = inputs["pixel_values"]
        batch_size = pixel_values.shape[0]
        hidden = torch.zeros((batch_size, 5, EMBEDDING_DIM), dtype=torch.float32)
        for idx in range(batch_size):
            r, g, b = pixel_values[idx]
            hidden[idx, 0, 0] = r + 0.1
            hidden[idx, 0, 1] = g + 0.1
            hidden[idx, 0, 2] = b + 0.1
            hidden[idx, 0, 3:] = 0.05
        return SimpleNamespace(last_hidden_state=hidden)


class ImagePreprocessingTests(TestCase):
    def setUp(self):
        self.preprocessor = ImagePreprocessor(max_upload_mb=1)

    def test_accepts_rgb_grayscale_and_rgba_images(self):
        for mode, fmt in [("RGB", "JPEG"), ("L", "PNG"), ("RGBA", "PNG"), ("RGB", "WEBP")]:
            raw = _image_bytes(mode=mode, fmt=fmt)
            rgb, meta = self.preprocessor.validate_and_load(raw)
            self.assertEqual(rgb.mode, "RGB")
            self.assertEqual(meta.image_format, fmt)
            self.assertEqual((meta.width, meta.height), (64, 64))

    def test_rejects_invalid_and_empty_uploads(self):
        with self.assertRaises(InvalidImageError):
            self.preprocessor.validate_and_load(b"")

        with self.assertRaises(InvalidImageError):
            self.preprocessor.validate_and_load(b"not-an-image-at-all")

        # Unsupported BMP format
        buf = io.BytesIO()
        Image.new("RGB", (32, 32), color="red").save(buf, format="BMP")
        with self.assertRaises(InvalidImageError):
            self.preprocessor.validate_and_load(buf.getvalue())

    def test_rejects_oversized_upload(self):
        tiny_limit = ImagePreprocessor(max_upload_mb=0)
        with self.assertRaises(InvalidImageError):
            tiny_limit.validate_and_load(_image_bytes())


class FeatureExtractorTests(TestCase):
    def tearDown(self):
        reset_extractor()

    def test_output_shape_and_l2_normalization(self):
        fake_model = _FakeModel()
        extractor = DINOv2FeatureExtractor(
            processor=_FakeProcessor(),
            model=fake_model,
            device="cpu",
        )
        self.assertTrue(fake_model.eval_called)

        embedding = extractor.extract(_image_bytes(mode="RGB"))
        self.assertEqual(embedding.shape, (EMBEDDING_DIM,))
        self.assertEqual(embedding.dtype, np.float32)
        self.assertAlmostEqual(float(np.linalg.norm(embedding)), 1.0, places=5)

    def test_cpu_fallback_when_cuda_unavailable(self):
        with patch("torch.cuda.is_available", return_value=False):
            self.assertEqual(_resolve_device("cuda"), "cpu")
            self.assertEqual(_resolve_device("auto"), "cpu")

    def test_singleton_model_loads_once_and_raises_clear_error_on_failure(self):
        reset_extractor()
        with patch(
            "apps.image_processing.services.feature_extractor.AutoImageProcessor.from_pretrained",
            return_value=_FakeProcessor(),
        ) as proc_mock, patch(
            "apps.image_processing.services.feature_extractor.AutoModel.from_pretrained",
            return_value=_FakeModel(),
        ) as model_mock:
            first = get_extractor()
            second = get_extractor()
            self.assertIs(first, second)
            self.assertEqual(proc_mock.call_count, 1)
            self.assertEqual(model_mock.call_count, 1)

        reset_extractor()
        with patch(
            "apps.image_processing.services.feature_extractor.AutoImageProcessor.from_pretrained",
            side_effect=OSError("offline error"),
        ):
            with self.assertRaises(ModelInitializationError):
                DINOv2FeatureExtractor()


class SimilarityAndRetrievalTests(TestCase):
    def setUp(self):
        self.temp_media = tempfile.TemporaryDirectory()
        self.category = Category.objects.create(name="Footwear", slug="footwear")
        self.extractor = DINOv2FeatureExtractor(
            processor=_FakeProcessor(),
            model=_FakeModel(),
            device="cpu",
        )

    def tearDown(self):
        self.temp_media.cleanup()
        reset_extractor()

    def test_cosine_similarity_and_normalization(self):
        a = np.zeros(EMBEDDING_DIM, dtype=np.float32)
        a[0] = 3.0
        a[1] = 4.0
        b = np.zeros(EMBEDDING_DIM, dtype=np.float32)
        b[0] = 6.0
        b[1] = 8.0
        c = np.zeros(EMBEDDING_DIM, dtype=np.float32)
        c[2] = 5.0

        self.assertAlmostEqual(float(np.linalg.norm(l2_normalize(a))), 1.0, places=5)
        self.assertAlmostEqual(cosine_similarity(a, b), 1.0, places=5)
        self.assertAlmostEqual(cosine_similarity(a, c), 0.0, places=5)

        scores = batch_cosine_similarity(a, np.stack([b, c]))
        self.assertAlmostEqual(float(scores[0]), 1.0, places=5)
        self.assertAlmostEqual(float(scores[1]), 0.0, places=5)

    def _create_product_with_image(self, idx: int, color: tuple[int, int, int], *, active: bool = True):
        product = Product.objects.create(
            external_id=1000 + idx,
            name=f"Product {idx}",
            slug=f"product-{idx}",
            price="49.99",
            stock=10,
            category=self.category,
            is_active=active,
        )
        uploaded = SimpleUploadedFile(
            f"prod_{idx}.png",
            _image_bytes(mode="RGB", fmt="PNG", color=color),
            content_type="image/png",
        )
        prod_img = ProductImage.objects.create(
            product=product,
            image=uploaded,
            is_primary=True,
        )
        return product, prod_img

    @override_settings(CBIR_AUTO_INDEX_ON_SAVE=False)
    def test_catalog_indexing_skips_existing_unless_rebuild_and_retrieves_top_k(self):
        with override_settings(MEDIA_ROOT=self.temp_media.name):
            colors = [
                (250, 10, 10),
                (10, 250, 10),
                (10, 10, 250),
                (240, 240, 10),
                (240, 10, 240),
                (10, 240, 240),
            ]
            created_images = []
            for idx, color in enumerate(colors):
                _, prod_img = self._create_product_with_image(idx, color)
                created_images.append(prod_img)

            # Index via management command
            with patch(
                "apps.image_processing.management.commands.index_product_images.get_extractor",
                return_value=self.extractor,
            ):
                call_command("index_product_images", batch_size=3)

            self.assertEqual(ImageFeature.objects.count(), 6)
            first_feature = ImageFeature.objects.get(product_image=created_images[0])
            self.assertEqual(first_feature.model_id, DINOV2_MODEL_ID)
            self.assertEqual(first_feature.embedding_dim, EMBEDDING_DIM)

            # Calling index_product_image again without changes skips re-extraction
            _, extracted = index_product_image(created_images[0], extractor=self.extractor)
            self.assertFalse(extracted)

            # Batch --rebuild re-extracts all
            summary = index_product_images_batch(
                created_images,
                extractor=self.extractor,
                rebuild=True,
                batch_size=2,
            )
            self.assertEqual(summary.indexed, 6)
            self.assertEqual(summary.failed, 0)

            # Query with red image should rank red product (#0) first and return TOP_K = 5
            query_vec = self.extractor.extract(_image_bytes(mode="RGB", fmt="PNG", color=(250, 10, 10)))
            retriever = SimilarityRetriever(model_id=DINOV2_MODEL_ID)
            results = retriever.find_similar(query_vec, k=TOP_K)

            self.assertEqual(len(results), TOP_K)
            self.assertEqual(results[0].product_image.pk, created_images[0].pk)
            similarities = [r.similarity for r in results]
            self.assertEqual(similarities, sorted(similarities, reverse=True))

    @override_settings(CBIR_AUTO_INDEX_ON_SAVE=False)
    def test_handles_empty_catalogue_and_duplicate_product_images(self):
        retriever = SimilarityRetriever(model_id=DINOV2_MODEL_ID)
        query_vec = self.extractor.extract(_image_bytes())
        self.assertEqual(retriever.find_similar(query_vec, k=5), [])

        with override_settings(MEDIA_ROOT=self.temp_media.name):
            product, primary = self._create_product_with_image(1, (200, 30, 30))
            secondary = ProductImage.objects.create(
                product=product,
                image=SimpleUploadedFile(
                    "dup.png",
                    _image_bytes(color=(210, 35, 35)),
                    content_type="image/png",
                ),
                is_primary=False,
                position=1,
            )
            index_product_image(primary, extractor=self.extractor)
            index_product_image(secondary, extractor=self.extractor)

            results = retriever.find_similar(query_vec, k=5, deduplicate_products=True)
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0].product_image.product_id, product.id)


@skipUnless(
    os.environ.get("RUN_DINOV2_SMOKE_TEST") == "1",
    "Set RUN_DINOV2_SMOKE_TEST=1 to download and execute the real facebook/dinov2-small model.",
)
class RealDINOv2SmokeTest(TestCase):
    def tearDown(self):
        reset_extractor()

    def test_real_dinov2_model_inference_smoke(self):
        extractor = DINOv2FeatureExtractor(model_id=DINOV2_MODEL_ID)
        vec = extractor.extract(_image_bytes(mode="RGB", size=(224, 224), fmt="JPEG"))
        self.assertEqual(vec.shape, (EMBEDDING_DIM,))
        self.assertAlmostEqual(float(np.linalg.norm(vec)), 1.0, places=5)

"""Catalog indexing helpers for extracting and persisting DINOv2 embeddings."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Optional

from django.db import transaction

from apps.image_processing.exceptions import CBIRError, InvalidImageError
from apps.image_processing.models import ImageFeature
from apps.image_processing.services.feature_extractor import (
    DINOv2FeatureExtractor,
    EMBEDDING_DIM,
    get_extractor,
)
from apps.image_processing.services.preprocessing import (
    ImagePreprocessor,
    compute_image_sha256,
)

logger = logging.getLogger(__name__)


@dataclass
class BatchIndexSummary:
    """Counters and errors produced by a batch catalogue indexing run."""

    total: int = 0
    indexed: int = 0
    skipped: int = 0
    failed: int = 0
    errors: list[tuple[int, str]] = field(default_factory=list)


def _resolve_image_path(product_image) -> Path:
    """Resolve and validate the physical image path on disk for a ProductImage."""
    if not product_image.image:
        raise InvalidImageError(f"ProductImage #{product_image.pk} has no attached image.")
    try:
        file_path = Path(product_image.image.path)
    except Exception as exc:
        raise InvalidImageError(
            f"ProductImage #{product_image.pk} image path could not be resolved."
        ) from exc
    if not file_path.is_file():
        raise InvalidImageError(
            f"Image file missing on disk for ProductImage #{product_image.pk}."
        )
    return file_path


def needs_indexing(
    product_image,
    *,
    model_id: str,
    preprocessing_version: str,
    checksum: Optional[str] = None,
    rebuild: bool = False,
) -> bool:
    """Return True when ``product_image`` lacks an up-to-date ImageFeature row."""
    if rebuild:
        return True

    existing = ImageFeature.objects.filter(product_image=product_image).first()
    if existing is None:
        return True

    if (
        existing.model_id != model_id
        or existing.embedding_dim != EMBEDDING_DIM
        or existing.preprocessing_version != preprocessing_version
    ):
        return True

    if checksum and existing.image_checksum != checksum:
        return True

    return False


def index_product_image(
    product_image,
    *,
    extractor: Optional[DINOv2FeatureExtractor] = None,
    preprocessor: Optional[ImagePreprocessor] = None,
    rebuild: bool = False,
) -> tuple[Optional[ImageFeature], bool]:
    """Validate, extract, L2-normalize, and persist the DINOv2 embedding for one image.

    Returns ``(image_feature, was_extracted)``. Skips extraction unnecessarily when an
    up-to-date embedding for the exact image checksum already exists.
    """
    active_extractor = extractor or get_extractor()
    active_preprocessor = preprocessor or active_extractor.preprocessor

    image_path = _resolve_image_path(product_image)
    checksum = compute_image_sha256(image_path)

    if not needs_indexing(
        product_image,
        model_id=active_extractor.model_id,
        preprocessing_version=active_extractor.preprocessing_version,
        checksum=checksum,
        rebuild=rebuild,
    ):
        existing = ImageFeature.objects.filter(product_image=product_image).first()
        return existing, False

    rgb_image, _ = active_preprocessor.validate_and_load(
        image_path,
        enforce_size_limit=False,
        enforce_format=True,
    )
    embedding = active_extractor.extract(rgb_image)

    with transaction.atomic():
        feature, _ = ImageFeature.objects.update_or_create(
            product_image=product_image,
            defaults={
                "embedding": embedding.tolist(),
                "model_id": active_extractor.model_id,
                "embedding_dim": active_extractor.embedding_dim,
                "preprocessing_version": active_extractor.preprocessing_version,
                "image_checksum": checksum,
            },
        )
    return feature, True


def index_product_images_batch(
    product_images: Iterable,
    *,
    extractor: Optional[DINOv2FeatureExtractor] = None,
    preprocessor: Optional[ImagePreprocessor] = None,
    rebuild: bool = False,
    batch_size: int = 16,
    progress_callback=None,
) -> BatchIndexSummary:
    """Extract and store DINOv2 embeddings across catalogue images in batches."""
    active_extractor = extractor or get_extractor()
    active_preprocessor = preprocessor or active_extractor.preprocessor
    summary = BatchIndexSummary()

    items = list(product_images)
    summary.total = len(items)
    if not items:
        return summary

    # Filter items needing extraction
    pending: list[tuple[object, object, str]] = []
    for prod_img in items:
        try:
            image_path = _resolve_image_path(prod_img)
            checksum = compute_image_sha256(image_path)
            if not needs_indexing(
                prod_img,
                model_id=active_extractor.model_id,
                preprocessing_version=active_extractor.preprocessing_version,
                checksum=checksum,
                rebuild=rebuild,
            ):
                summary.skipped += 1
                continue

            rgb_image, _ = active_preprocessor.validate_and_load(
                image_path,
                enforce_size_limit=False,
                enforce_format=True,
            )
            pending.append((prod_img, rgb_image, checksum))
        except CBIRError as exc:
            summary.failed += 1
            summary.errors.append((prod_img.pk, str(exc)))
            logger.error("Failed validating ProductImage #%s: %s", prod_img.pk, exc)
        except Exception as exc:
            summary.failed += 1
            summary.errors.append((prod_img.pk, str(exc)))
            logger.exception("Unexpected error preparing ProductImage #%s", prod_img.pk)

    # Process pending images in forward-pass batches
    step = max(1, int(batch_size))
    for start in range(0, len(pending), step):
        chunk = pending[start : start + step]
        chunk_images = [entry[1] for entry in chunk]

        try:
            embeddings = active_extractor.extract_batch(chunk_images)
            with transaction.atomic():
                for (prod_img, _, checksum), vector in zip(chunk, embeddings):
                    ImageFeature.objects.update_or_create(
                        product_image=prod_img,
                        defaults={
                            "embedding": vector.tolist(),
                            "model_id": active_extractor.model_id,
                            "embedding_dim": active_extractor.embedding_dim,
                            "preprocessing_version": active_extractor.preprocessing_version,
                            "image_checksum": checksum,
                        },
                    )
                    summary.indexed += 1
        except Exception as batch_exc:
            logger.warning(
                "Batch extraction failed (%s); falling back to per-image extraction.",
                batch_exc,
            )
            for prod_img, rgb_image, checksum in chunk:
                try:
                    vector = active_extractor.extract(rgb_image)
                    with transaction.atomic():
                        ImageFeature.objects.update_or_create(
                            product_image=prod_img,
                            defaults={
                                "embedding": vector.tolist(),
                                "model_id": active_extractor.model_id,
                                "embedding_dim": active_extractor.embedding_dim,
                                "preprocessing_version": active_extractor.preprocessing_version,
                                "image_checksum": checksum,
                            },
                        )
                    summary.indexed += 1
                except Exception as item_exc:
                    summary.failed += 1
                    summary.errors.append((prod_img.pk, str(item_exc)))
                    logger.error(
                        "Failed extracting ProductImage #%s: %s",
                        prod_img.pk,
                        item_exc,
                    )

        if progress_callback:
            progress_callback(min(start + len(chunk), len(pending)), len(pending), summary)

    return summary

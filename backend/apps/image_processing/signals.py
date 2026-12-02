"""Automatic indexing hooks when ProductImage records are created or updated."""

from __future__ import annotations

import logging

from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.image_processing.exceptions import CBIRError
from apps.image_processing.services.indexing import index_product_image
from apps.products.models import ProductImage

logger = logging.getLogger(__name__)


@receiver(post_save, sender=ProductImage)
def auto_index_product_image(sender, instance: ProductImage, raw: bool = False, **kwargs) -> None:
    """Extract and store DINOv2 embeddings whenever a ProductImage is added/updated."""
    if raw:
        return
    if not getattr(settings, "CBIR_AUTO_INDEX_ON_SAVE", True):
        return
    if not instance.image:
        return

    try:
        index_product_image(instance)
    except CBIRError as exc:
        logger.warning(
            "Skipped automatic DINOv2 indexing for ProductImage #%s: %s",
            instance.pk,
            exc,
        )
    except Exception:
        logger.exception(
            "Unexpected error during automatic indexing for ProductImage #%s",
            instance.pk,
        )

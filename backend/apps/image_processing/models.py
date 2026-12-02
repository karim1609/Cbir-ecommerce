from django.db import models
from pgvector.django import VectorField

from apps.image_processing.constants import (
    DINOV2_MODEL_ID,
    EMBEDDING_DIM,
    PREPROCESSING_VERSION,
)


class ImageFeature(models.Model):
    """Stores a 384-D L2-normalized DINOv2 embedding for a catalog ProductImage."""

    product_image = models.OneToOneField(
        "products.ProductImage",
        on_delete=models.CASCADE,
        related_name="feature",
    )
    embedding = VectorField(dimensions=EMBEDDING_DIM)
    model_id = models.CharField(
        max_length=128,
        default=DINOV2_MODEL_ID,
        db_index=True,
    )
    embedding_dim = models.PositiveSmallIntegerField(default=EMBEDDING_DIM)
    preprocessing_version = models.CharField(
        max_length=64,
        default=PREPROCESSING_VERSION,
    )
    image_checksum = models.CharField(
        max_length=64,
        blank=True,
        db_index=True,
    )
    extracted_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-extracted_at"]
        indexes = [
            models.Index(fields=["model_id", "embedding_dim"]),
        ]

    def __str__(self) -> str:
        return (
            f"ImageFeature(image_id={self.product_image_id}, "
            f"model={self.model_id}, dim={self.embedding_dim})"
        )

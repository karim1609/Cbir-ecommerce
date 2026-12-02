"""Catalog similarity search and retrieval built on PostgreSQL + pgvector."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

import numpy as np
from django.db import connection
from pgvector.django import CosineDistance

from apps.image_processing.models import ImageFeature
from apps.image_processing.services.feature_extractor import (
    DINOV2_MODEL_ID,
    EMBEDDING_DIM,
)
from apps.image_processing.services.similarity import (
    batch_cosine_similarity,
    l2_normalize,
)

logger = logging.getLogger(__name__)

TOP_K: int = 5


@dataclass(frozen=True)
class RetrievalCandidate:
    """Matched catalog ProductImage paired with its descending similarity score."""

    product_image: object
    similarity: float


class SimilarityRetriever:
    """Retrieves top-K visually similar catalog products from PostgreSQL embeddings."""

    def __init__(
        self,
        model_id: str = DINOV2_MODEL_ID,
        use_pgvector: Optional[bool] = None,
    ) -> None:
        self.model_id = model_id
        self.use_pgvector = use_pgvector

    def _should_use_pgvector(self) -> bool:
        if self.use_pgvector is not None:
            return self.use_pgvector
        return connection.vendor == "postgresql"

    def _base_queryset(
        self,
        *,
        category_slug: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
    ):
        qs = ImageFeature.objects.select_related(
            "product_image",
            "product_image__product",
            "product_image__product__category",
        ).prefetch_related(
            "product_image__product__images",
        ).filter(
            model_id=self.model_id,
            embedding_dim=EMBEDDING_DIM,
            product_image__product__is_active=True,
        )

        if category_slug:
            qs = qs.filter(product_image__product__category__slug=category_slug)
        if min_price is not None:
            qs = qs.filter(product_image__product__price__gte=min_price)
        if max_price is not None:
            qs = qs.filter(product_image__product__price__lte=max_price)
        return qs

    def find_similar(
        self,
        query_vector: np.ndarray,
        k: int = TOP_K,
        *,
        category_slug: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        deduplicate_products: bool = True,
    ) -> list[RetrievalCandidate]:
        """Return up to ``k`` most similar catalog entries sorted descending."""
        if k <= 0:
            return []

        normalized_query = l2_normalize(query_vector)
        qs = self._base_queryset(
            category_slug=category_slug,
            min_price=min_price,
            max_price=max_price,
        )

        if self._should_use_pgvector():
            try:
                return self._find_similar_pgvector(
                    qs,
                    normalized_query,
                    k=k,
                    deduplicate_products=deduplicate_products,
                )
            except Exception as exc:
                logger.warning(
                    "pgvector similarity query failed (%s); falling back to NumPy cosine comparison.",
                    exc,
                )

        return self._find_similar_numpy(
            qs,
            normalized_query,
            k=k,
            deduplicate_products=deduplicate_products,
        )

    @staticmethod
    def _find_similar_pgvector(
        qs,
        normalized_query: np.ndarray,
        *,
        k: int,
        deduplicate_products: bool,
    ) -> list[RetrievalCandidate]:
        # Over-fetch candidates so products with multiple images do not crowd out distinct items.
        candidate_limit = max(k * 5, 50) if deduplicate_products else k
        ranked_features = list(
            qs.annotate(
                distance=CosineDistance("embedding", normalized_query.tolist())
            )
            .order_by("distance")[:candidate_limit]
        )

        results: list[RetrievalCandidate] = []
        seen_products: set[int] = set()

        for feature in ranked_features:
            product_image = feature.product_image
            product_id = product_image.product_id
            if deduplicate_products and product_id in seen_products:
                continue

            similarity = max(-1.0, min(1.0, 1.0 - float(feature.distance)))
            results.append(RetrievalCandidate(product_image=product_image, similarity=similarity))
            seen_products.add(product_id)

            if len(results) >= k:
                break

        return results

    @staticmethod
    def _find_similar_numpy(
        qs,
        normalized_query: np.ndarray,
        *,
        k: int,
        deduplicate_products: bool,
    ) -> list[RetrievalCandidate]:
        features = list(qs)
        if not features:
            return []

        vectors = np.stack(
            [np.asarray(f.embedding, dtype=np.float32) for f in features],
            axis=0,
        )
        scores = batch_cosine_similarity(normalized_query, vectors)
        order = np.argsort(-scores)

        results: list[RetrievalCandidate] = []
        seen_products: set[int] = set()

        for idx in order:
            feature = features[int(idx)]
            product_image = feature.product_image
            product_id = product_image.product_id
            if deduplicate_products and product_id in seen_products:
                continue

            results.append(
                RetrievalCandidate(
                    product_image=product_image,
                    similarity=float(scores[int(idx)]),
                )
            )
            seen_products.add(product_id)

            if len(results) >= k:
                break

        return results

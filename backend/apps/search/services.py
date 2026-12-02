from dataclasses import dataclass
import time
from typing import Optional

from apps.image_processing.services.feature_extractor import (
    DINOV2_MODEL_ID,
    EMBEDDING_DIM,
    get_extractor,
)
from apps.image_processing.services.preprocessing import (
    ImageMetadata,
    ImagePreprocessor,
)
from apps.image_processing.services.retrieval import (
    TOP_K,
    SimilarityRetriever,
)


@dataclass
class SearchHit:
    rank: int
    product: object
    matched_image: object
    similarity: float


@dataclass
class ImageSearchOutput:
    hits: list[SearchHit]
    query_metadata: ImageMetadata
    search_time: float
    model_id: str = DINOV2_MODEL_ID
    embedding_dim: int = EMBEDDING_DIM


class ImageSearchService:
    """Executes end-to-end visual similarity search for an uploaded image."""

    def __init__(self, preprocessor=None, extractor=None, retriever=None):
        self.preprocessor = preprocessor or ImagePreprocessor()
        self.extractor = extractor or get_extractor()
        self.retriever = retriever or SimilarityRetriever(model_id=self.extractor.model_id)

    def search(
        self,
        uploaded_file,
        limit: int = TOP_K,
        *,
        category_slug: Optional[str] = None,
    ) -> ImageSearchOutput:
        started_at = time.monotonic()

        rgb_image, metadata = self.preprocessor.validate_and_load(uploaded_file)
        query_vector = self.extractor.extract(rgb_image)

        candidates = self.retriever.find_similar(
            query_vector,
            k=limit,
            category_slug=category_slug or None,
            deduplicate_products=True,
        )

        hits = [
            SearchHit(
                rank=idx,
                product=candidate.product_image.product,
                matched_image=candidate.product_image,
                similarity=candidate.similarity,
            )
            for idx, candidate in enumerate(candidates, start=1)
        ]

        elapsed = time.monotonic() - started_at
        return ImageSearchOutput(
            hits=hits,
            query_metadata=metadata,
            search_time=round(elapsed, 4),
            model_id=self.extractor.model_id,
            embedding_dim=self.extractor.embedding_dim,
        )

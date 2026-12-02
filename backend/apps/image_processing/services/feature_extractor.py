"""DINOv2 ViT-S/14 (facebook/dinov2-small) feature extraction service.

Loads the Hugging Face ``AutoImageProcessor`` and ``AutoModel`` once per process
(thread-safe singleton), automatically selects CUDA when available with clean
CPU fallback, executes inference under ``torch.inference_mode()``, extracts the
384-dimensional CLS token embedding, and applies L2 normalization.
"""

from __future__ import annotations

import logging
import os
import threading
from typing import Optional, Sequence

import numpy as np
import torch
from transformers import AutoImageProcessor, AutoModel

from apps.image_processing.constants import (
    DINOV2_MODEL_ID,
    EMBEDDING_DIM,
    PREPROCESSING_VERSION,
)
from apps.image_processing.exceptions import (
    FeatureExtractionError,
    ModelInitializationError,
)
from apps.image_processing.services.preprocessing import (
    ImagePreprocessor,
    ImageSource,
)

logger = logging.getLogger(__name__)


def _resolve_device(requested_device: Optional[str] = None) -> str:
    """Resolve PyTorch compute device ('cuda' or 'cpu') cleanly."""
    choice = (
        requested_device
        or os.environ.get("CBIR_DEVICE", "auto")
    ).strip().lower()

    if choice == "cpu":
        return "cpu"

    if choice in ("cuda", "gpu"):
        if torch.cuda.is_available():
            return "cuda"
        logger.warning(
            "CUDA requested via CBIR_DEVICE=%s, but no compatible GPU is available. Falling back to CPU.",
            choice,
        )
        return "cpu"

    # Default: "auto"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"


def _l2_normalize_batch(vectors: np.ndarray) -> np.ndarray:
    """L2-normalize a 2D array of shape (N, 384) along axis 1."""
    if vectors.ndim != 2 or vectors.shape[1] != EMBEDDING_DIM:
        raise FeatureExtractionError(
            f"Expected batch embedding shape (N, {EMBEDDING_DIM}), got {vectors.shape}."
        )
    if not np.all(np.isfinite(vectors)):
        raise FeatureExtractionError("Extracted embeddings contain non-finite values.")

    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    if np.any(norms <= 1e-12):
        raise FeatureExtractionError("Cannot L2-normalize a zero-norm embedding vector.")

    normalized = (vectors / norms).astype(np.float32, copy=False)
    return normalized


class DINOv2FeatureExtractor:
    """Pretrained DINOv2 ViT-S/14 CLS-token embedding extractor."""

    def __init__(
        self,
        model_id: str = DINOV2_MODEL_ID,
        device: Optional[str] = None,
        preprocessor: Optional[ImagePreprocessor] = None,
        processor: Optional[object] = None,
        model: Optional[object] = None,
    ) -> None:
        self.model_id = model_id or os.environ.get("DINOV2_MODEL_ID", DINOV2_MODEL_ID)
        self.embedding_dim = EMBEDDING_DIM
        self.preprocessing_version = PREPROCESSING_VERSION
        self.preprocessor = preprocessor or ImagePreprocessor()
        self.device = _resolve_device(device)

        if processor is not None and model is not None:
            self.processor = processor
            self.model = model
            self._configure_loaded_model()
        else:
            self.processor, self.model = self._load_pretrained()

    def _configure_loaded_model(self) -> None:
        """Move model to target device and switch to evaluation mode."""
        if hasattr(self.model, "to"):
            try:
                self.model = self.model.to(self.device)
            except RuntimeError as exc:
                if self.device != "cpu":
                    logger.warning(
                        "Failed to move DINOv2 model to %s (%s); falling back to CPU.",
                        self.device,
                        exc,
                    )
                    self.device = "cpu"
                    self.model = self.model.to("cpu")
                else:
                    raise ModelInitializationError(
                        f"Failed to place model on device '{self.device}': {exc}"
                    ) from exc

        if hasattr(self.model, "eval"):
            self.model.eval()

    def _load_pretrained(self) -> tuple[object, object]:
        """Download (if not cached) and initialize DINOv2 processor and model."""
        logger.info(
            "Initializing DINOv2 model '%s' on device '%s'...",
            self.model_id,
            self.device,
        )
        try:
            processor = AutoImageProcessor.from_pretrained(self.model_id)
            model = AutoModel.from_pretrained(self.model_id)
        except Exception as exc:
            logger.exception("Failed to load DINOv2 model '%s'", self.model_id)
            raise ModelInitializationError(
                f"Unable to initialize DINOv2 model '{self.model_id}': {exc}"
            ) from exc

        self.processor = processor
        self.model = model
        self._configure_loaded_model()
        logger.info(
            "DINOv2 model '%s' ready on device '%s' (dim=%d).",
            self.model_id,
            self.device,
            self.embedding_dim,
        )
        return self.processor, self.model

    def extract(self, image_input: ImageSource) -> np.ndarray:
        """Extract a single L2-normalized 384-D CLS-token embedding from ``image_input``.

        Returns a 1D ``np.ndarray`` of dtype ``float32`` and shape ``(384,)``.
        """
        batch_embeddings = self.extract_batch([image_input])
        embedding = batch_embeddings[0]
        if embedding.shape != (self.embedding_dim,):
            raise FeatureExtractionError(
                f"Expected embedding shape ({self.embedding_dim},), got {embedding.shape}."
            )
        return embedding

    def extract_batch(self, image_inputs: Sequence[ImageSource]) -> np.ndarray:
        """Extract L2-normalized 384-D embeddings for a batch of images.

        Returns a 2D ``np.ndarray`` of dtype ``float32`` and shape ``(N, 384)``.
        """
        if not image_inputs:
            return np.empty((0, self.embedding_dim), dtype=np.float32)

        rgb_images = [self.preprocessor.process(item) for item in image_inputs]
        inputs = self.preprocessor.prepare_model_inputs(rgb_images, self.processor)

        tensor_inputs = {
            key: val.to(self.device) if hasattr(val, "to") else val
            for key, val in inputs.items()
        }

        try:
            with torch.inference_mode():
                outputs = self.model(**tensor_inputs)
                cls_tokens = outputs.last_hidden_state[:, 0, :]
        except Exception as exc:
            logger.exception("DINOv2 inference failed on batch of %d images", len(rgb_images))
            raise FeatureExtractionError(f"DINOv2 inference failed: {exc}") from exc

        if hasattr(cls_tokens, "detach"):
            cls_np = cls_tokens.detach().cpu().numpy().astype(np.float32, copy=False)
        else:
            cls_np = np.asarray(cls_tokens, dtype=np.float32)

        return _l2_normalize_batch(cls_np)


_extractor_instance: Optional[DINOv2FeatureExtractor] = None
_extractor_lock = threading.Lock()


def get_extractor() -> DINOv2FeatureExtractor:
    """Return the process-wide singleton ``DINOv2FeatureExtractor`` instance."""
    global _extractor_instance
    if _extractor_instance is None:
        with _extractor_lock:
            if _extractor_instance is None:
                _extractor_instance = DINOv2FeatureExtractor()
    return _extractor_instance


def reset_extractor() -> None:
    """Clear the cached singleton extractor (intended for unit tests)."""
    global _extractor_instance
    with _extractor_lock:
        _extractor_instance = None

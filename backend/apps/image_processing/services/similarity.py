"""Cosine similarity and vector normalization utilities for 384-D embeddings."""

from __future__ import annotations

import numpy as np

from apps.image_processing.exceptions import FeatureExtractionError
from apps.image_processing.services.feature_extractor import EMBEDDING_DIM


def l2_normalize(vector: np.ndarray) -> np.ndarray:
    """Validate shape ``(384,)`` and return an L2-normalized float32 vector."""
    arr = np.asarray(vector, dtype=np.float32).reshape(-1)
    if arr.shape != (EMBEDDING_DIM,):
        raise FeatureExtractionError(
            f"Expected {EMBEDDING_DIM}-D vector, got shape {arr.shape}."
        )
    if not np.all(np.isfinite(arr)):
        raise FeatureExtractionError("Vector contains NaN or infinite values.")

    norm = float(np.linalg.norm(arr))
    if norm <= 1e-12:
        raise FeatureExtractionError("Cannot normalize a zero-norm vector.")

    return (arr / norm).astype(np.float32, copy=False)


def cosine_similarity(query_vector: np.ndarray, target_vector: np.ndarray) -> float:
    """Compute cosine similarity in ``[-1.0, 1.0]`` between two 384-D vectors."""
    q = l2_normalize(query_vector)
    t = l2_normalize(target_vector)
    score = float(np.dot(q, t))
    return max(-1.0, min(1.0, score))


def batch_cosine_similarity(
    query_vector: np.ndarray,
    catalog_matrix: np.ndarray,
) -> np.ndarray:
    """Compute cosine similarity between a query vector and an ``(N, 384)`` matrix."""
    matrix = np.asarray(catalog_matrix, dtype=np.float32)
    if matrix.size == 0:
        return np.empty((0,), dtype=np.float32)

    if matrix.ndim != 2 or matrix.shape[1] != EMBEDDING_DIM:
        raise FeatureExtractionError(
            f"Expected catalog matrix shape (N, {EMBEDDING_DIM}), got {matrix.shape}."
        )

    q = l2_normalize(query_vector)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    safe_norms = np.where(norms > 1e-12, norms, 1.0)
    normalized_matrix = matrix / safe_norms
    scores = normalized_matrix @ q
    scores = np.where(norms.squeeze(axis=1) > 1e-12, scores, 0.0)
    return np.clip(scores, -1.0, 1.0).astype(np.float32, copy=False)

"""Custom exceptions for the DINOv2 CBIR image processing pipeline."""


class CBIRError(Exception):
    """Base exception for CBIR image processing and retrieval errors."""


class InvalidImageError(CBIRError):
    """Raised when an uploaded or catalogue image fails validation or decoding."""


class ModelInitializationError(CBIRError):
    """Raised when the DINOv2 model or processor cannot be loaded."""


class FeatureExtractionError(CBIRError):
    """Raised when embedding extraction or normalization fails."""

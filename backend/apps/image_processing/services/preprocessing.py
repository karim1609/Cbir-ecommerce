"""Image validation and preprocessing utilities for the DINOv2 CBIR pipeline.

Catalogue images and user-uploaded query images both pass through this module so
they receive identical format validation, EXIF normalization, RGB conversion, and
official Hugging Face ``AutoImageProcessor`` preparation.
"""

from __future__ import annotations

import hashlib
import io
import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, BinaryIO, Union

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from apps.image_processing.exceptions import InvalidImageError

logger = logging.getLogger(__name__)

# Guard against decompression bombs while still supporting high-res product photos.
Image.MAX_IMAGE_PIXELS = 40_000_000

ALLOWED_IMAGE_FORMATS: frozenset[str] = frozenset({"JPEG", "PNG", "WEBP"})
DEFAULT_MAX_UPLOAD_MB: int = 10
MIN_IMAGE_DIMENSION: int = 1

ImageSource = Union[Image.Image, str, Path, bytes, bytearray, BinaryIO]


@dataclass(frozen=True)
class ImageMetadata:
    """Validated metadata describing an input image (never exposes server paths)."""

    filename: str
    image_format: str
    width: int
    height: int
    original_mode: str
    size_bytes: int


def _to_rgb(image: Image.Image) -> Image.Image:
    """Convert any Pillow image (RGB, grayscale, palette, CMYK, RGBA) to RGB.

    Alpha-bearing images (RGBA, LA, PA) are composited onto a clean white
    background so transparent product cutouts do not turn black.
    """
    if image.mode == "RGB":
        return image

    if image.mode in ("RGBA", "LA") or (
        image.mode == "P" and "transparency" in image.info
    ):
        rgba = image.convert("RGBA")
        background = Image.new("RGB", rgba.size, (255, 255, 255))
        background.paste(rgba, mask=rgba.split()[3])
        return background

    return image.convert("RGB")


def _extract_raw_bytes(source: ImageSource) -> tuple[bytes, str]:
    """Read raw bytes and a sanitized basename from supported image sources."""
    if isinstance(source, (str, Path)):
        path = Path(source)
        if not path.is_file():
            raise InvalidImageError("Image file does not exist.")
        try:
            data = path.read_bytes()
        except OSError as exc:
            raise InvalidImageError("Unable to read image file.") from exc
        return data, path.name

    if isinstance(source, (bytes, bytearray)):
        return bytes(source), "upload"

    if hasattr(source, "read"):
        pos = None
        if hasattr(source, "tell"):
            try:
                pos = source.tell()
            except Exception:
                pos = None
        try:
            if hasattr(source, "seek"):
                source.seek(0)
            data = source.read()
        except OSError as exc:
            raise InvalidImageError("Unable to read uploaded image stream.") from exc
        finally:
            if pos is not None and hasattr(source, "seek"):
                try:
                    source.seek(pos)
                except Exception:
                    pass

        raw_name = getattr(source, "name", "upload") or "upload"
        return bytes(data), os.path.basename(str(raw_name))

    raise InvalidImageError(f"Unsupported image input type: {type(source).__name__}")


def compute_image_sha256(source: ImageSource) -> str:
    """Compute SHA-256 digest for an image source to detect unchanged files."""
    if isinstance(source, Image.Image):
        buf = io.BytesIO()
        source.save(buf, format="PNG")
        return hashlib.sha256(buf.getvalue()).hexdigest()
    raw_bytes, _ = _extract_raw_bytes(source)
    return hashlib.sha256(raw_bytes).hexdigest()


class ImagePreprocessor:
    """Validates images and prepares RGB ``PIL.Image.Image`` inputs for DINOv2."""

    def __init__(
        self,
        max_upload_mb: int = DEFAULT_MAX_UPLOAD_MB,
        allowed_formats: frozenset[str] = ALLOWED_IMAGE_FORMATS,
        min_dimension: int = MIN_IMAGE_DIMENSION,
    ) -> None:
        self.max_upload_mb = max_upload_mb
        self.max_bytes = max_upload_mb * 1024 * 1024
        self.allowed_formats = allowed_formats
        self.min_dimension = min_dimension

    def validate_and_load(
        self,
        source: ImageSource,
        *,
        enforce_size_limit: bool = True,
        enforce_format: bool = True,
    ) -> tuple[Image.Image, ImageMetadata]:
        """Validate ``source``, verify pixel integrity, and convert to RGB.

        Returns a tuple of ``(rgb_pil_image, ImageMetadata)``.
        Raises ``InvalidImageError`` on oversized, malformed, or unsupported inputs.
        """
        if isinstance(source, Image.Image):
            if source.width < self.min_dimension or source.height < self.min_dimension:
                raise InvalidImageError("Image dimensions are invalid.")
            original_mode = source.mode
            image_format = (source.format or "PNG").upper()
            if enforce_format and source.format and image_format not in self.allowed_formats:
                raise InvalidImageError(
                    f"Unsupported image format '{image_format}'. "
                    f"Allowed formats: {', '.join(sorted(self.allowed_formats))}."
                )
            rgb_image = _to_rgb(ImageOps.exif_transpose(source))
            meta = ImageMetadata(
                filename="in-memory.png",
                image_format=image_format,
                width=rgb_image.width,
                height=rgb_image.height,
                original_mode=original_mode,
                size_bytes=0,
            )
            return rgb_image, meta

        raw_bytes, filename = _extract_raw_bytes(source)
        size_bytes = len(raw_bytes)

        if size_bytes == 0:
            raise InvalidImageError("Uploaded image file is empty.")

        if enforce_size_limit and size_bytes > self.max_bytes:
            raise InvalidImageError(
                f"Image file is too large ({size_bytes / (1024 * 1024):.1f} MB). "
                f"Maximum allowed size is {self.max_upload_mb} MB."
            )

        # Verify container structure first without keeping truncated stream open
        try:
            with Image.open(io.BytesIO(raw_bytes)) as probe:
                detected_format = (probe.format or "").upper()
                probe.verify()
        except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
            raise InvalidImageError("Invalid or corrupted image file.") from exc

        if enforce_format and detected_format not in self.allowed_formats:
            raise InvalidImageError(
                f"Unsupported image format '{detected_format or 'UNKNOWN'}'. "
                f"Use JPEG, PNG, or WebP."
            )

        # Full pixel decode with Pillow + OpenCV integrity check
        try:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                img.load()
                original_mode = img.mode
                if img.width < self.min_dimension or img.height < self.min_dimension:
                    raise InvalidImageError("Image dimensions are invalid.")
                transposed = ImageOps.exif_transpose(img)
                rgb_image = _to_rgb(transposed)
        except InvalidImageError:
            raise
        except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
            raise InvalidImageError("Failed to decode image pixels.") from exc

        # Cross-verify non-empty decoded raster via OpenCV when standard codecs are used
        arr = np.frombuffer(raw_bytes, dtype=np.uint8)
        decoded_cv = cv2.imdecode(arr, cv2.IMREAD_UNCHANGED)
        if decoded_cv is None or decoded_cv.size == 0:
            logger.debug("OpenCV secondary decode returned empty for %s; using Pillow RGB.", filename)

        meta = ImageMetadata(
            filename=filename,
            image_format=detected_format or "UNKNOWN",
            width=rgb_image.width,
            height=rgb_image.height,
            original_mode=original_mode,
            size_bytes=size_bytes,
        )
        return rgb_image, meta

    def process(self, source: ImageSource) -> Image.Image:
        """Validate, decode, and normalize ``source`` into an RGB ``PIL.Image.Image``."""
        rgb_image, _ = self.validate_and_load(source)
        return rgb_image

    @staticmethod
    def prepare_model_inputs(
        images: Image.Image | list[Image.Image],
        processor: Any,
    ) -> dict[str, Any]:
        """Run the official DINOv2 ``AutoImageProcessor`` resize/crop/normalize pipeline."""
        return processor(images=images, return_tensors="pt")

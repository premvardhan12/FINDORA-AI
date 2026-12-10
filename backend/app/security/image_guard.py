"""Secure image validation, decoding, dimension bounding, and EXIF stripping."""

from __future__ import annotations

import hashlib
import io
import uuid
from dataclasses import dataclass
from typing import Tuple

from fastapi import HTTPException, status
from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_PIL_FORMATS: dict[str, tuple[str, str]] = {
    "JPEG": ("image/jpeg", ".jpg"),
    "PNG": ("image/png", ".png"),
    "WEBP": ("image/webp", ".webp"),
}

# Hard limit against decompression bombs before PIL opens full pixel buffer
Image.MAX_IMAGE_PIXELS = 25_000_000


@dataclass(frozen=True)
class SanitizedImage:
    image_id: str
    filename: str
    mime_type: str
    extension: str
    data: bytes
    width: int
    height: int
    size_bytes: int
    sha256: str
    dominant_rgb_palette: list[list[int]]


def _extract_dominant_palette(img: Image.Image, num_colors: int = 3) -> list[list[int]]:
    """Extract top RGB colors cleanly from a downsampled copy."""
    thumb = img.convert("RGB").resize((48, 48), Image.Resampling.BILINEAR)
    quantized = thumb.quantize(colors=num_colors, method=Image.Quantize.MEDIANCUT)
    palette = quantized.getpalette() or []
    counts = quantized.getcolors() or []
    counts.sort(key=lambda pair: pair[0], reverse=True)
    result: list[list[int]] = []
    for _, color_idx in counts[:num_colors]:
        base = color_idx * 3
        if base + 2 < len(palette):
            result.append([palette[base], palette[base + 1], palette[base + 2]])
    return result


def validate_and_sanitize_image(
    raw_bytes: bytes,
    claimed_content_type: str | None,
    max_bytes: int,
    max_dimension: int,
) -> SanitizedImage:
    """Validate uploaded bytes as a safe raster image and strip all EXIF/metadata."""
    if not raw_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
        )

    if claimed_content_type and claimed_content_type.lower() in {
        "image/svg+xml",
        "application/x-msdownload",
        "application/octet-stream",
        "text/html",
    }:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported or potentially unsafe file media type.",
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as probe:
            probe.verify()
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="File is not a valid supported image (JPEG, PNG, or WEBP).",
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img_format = (img.format or "").upper()
            if img_format not in ALLOWED_PIL_FORMATS:
                raise HTTPException(
                    status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                    detail="Only JPEG, PNG, and WEBP images are accepted.",
                )

            mime_type, ext = ALLOWED_PIL_FORMATS[img_format]

            # Apply orientation safely before stripping EXIF tags
            img = ImageOps.exif_transpose(img)
            img.load()

            # Resize down safely if exceeding configured dimension ceiling
            if img.width > max_dimension or img.height > max_dimension:
                img.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)

            palette = _extract_dominant_palette(img)

            # Create a fresh pixel-only buffer so zero EXIF/XMP/ICC/comment chunks remain
            if img_format == "JPEG":
                clean_img = img.convert("RGB")
                save_kwargs = {"format": "JPEG", "quality": 88, "optimize": True}
            elif img_format == "PNG":
                mode = "RGBA" if img.mode in ("RGBA", "LA", "P") else "RGB"
                clean_img = img.convert(mode)
                save_kwargs = {"format": "PNG", "optimize": True}
            else:
                mode = "RGBA" if img.mode in ("RGBA", "LA", "P") else "RGB"
                clean_img = img.convert(mode)
                save_kwargs = {"format": "WEBP", "quality": 86, "method": 4}

            pixel_copy = Image.new(clean_img.mode, clean_img.size)
            pixel_copy.putdata(list(clean_img.getdata()))

            out_buf = io.BytesIO()
            pixel_copy.save(out_buf, **save_kwargs)
            clean_bytes = out_buf.getvalue()
            width, height = pixel_copy.size
    except HTTPException:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unable to safely decode uploaded image.",
        )

    image_id = uuid.uuid4().hex
    filename = f"{image_id}{ext}"
    sha256_digest = hashlib.sha256(clean_bytes).hexdigest()

    return SanitizedImage(
        image_id=image_id,
        filename=filename,
        mime_type=mime_type,
        extension=ext,
        data=clean_bytes,
        width=width,
        height=height,
        size_bytes=len(clean_bytes),
        sha256=sha256_digest,
        dominant_rgb_palette=palette,
    )

"""Utilities for automatic WebP image conversion and resizing."""

from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile
from PIL import Image, ImageOps


def convert_to_webp(image_field, max_width: int = 1600, max_height: int = 1600, quality: int = 82) -> ContentFile:
    """Convert an uploaded image to WebP format with EXIF orientation fix and optional downscaling."""
    image_field.seek(0)
    with Image.open(image_field) as img:
        img = ImageOps.exif_transpose(img)
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGB")
        img.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)

        buffer = BytesIO()
        img.save(buffer, format="WEBP", quality=quality, method=6)
        buffer.seek(0)

    stem = Path(image_field.name).stem
    return ContentFile(buffer.getvalue(), name=f"{stem}.webp")

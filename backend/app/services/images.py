from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

from PIL import Image, ImageOps

from app.core.config import settings


class ImageProcessingError(ValueError):
    pass


@dataclass(frozen=True)
class ImageVariant:
    content_type: str
    width: int
    height: int
    data: bytes


@dataclass(frozen=True)
class ImageVariants:
    source_width: int
    source_height: int
    normal: ImageVariant
    thumb: ImageVariant


def _open_image(data: bytes) -> Image.Image:
    try:
        img = Image.open(BytesIO(data))
        img = ImageOps.exif_transpose(img)
        img.load()
        return img
    except Exception as e:  # Pillow raises multiple types
        raise ImageProcessingError("Invalid image") from e


def _to_webp(img: Image.Image, *, max_side: int, quality: int) -> ImageVariant:
    resized = ImageOps.contain(img, (max_side, max_side), Image.Resampling.LANCZOS)
    buf = BytesIO()
    # Do not pass EXIF/ICC to strip metadata for privacy by default
    resized.save(buf, format="WEBP", quality=quality, method=6)
    data = buf.getvalue()
    return ImageVariant(
        content_type="image/webp",
        width=resized.width,
        height=resized.height,
        data=data,
    )


def process_image_upload(data: bytes) -> ImageVariants:
    img = _open_image(data)
    # Ensure compatible pixel format for WebP encoding
    if img.mode not in {"RGB", "RGBA"}:
        img = img.convert("RGBA" if "A" in img.getbands() else "RGB")

    normal = _to_webp(
        img,
        max_side=settings.IMAGE_NORMAL_MAX_SIDE,
        quality=settings.IMAGE_WEBP_QUALITY_NORMAL,
    )
    thumb = _to_webp(
        img,
        max_side=settings.IMAGE_THUMB_MAX_SIDE,
        quality=settings.IMAGE_WEBP_QUALITY_THUMB,
    )
    return ImageVariants(
        source_width=img.width,
        source_height=img.height,
        normal=normal,
        thumb=thumb,
    )


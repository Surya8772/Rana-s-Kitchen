from io import BytesIO

from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
STANDARD_MAX_SIZE = (800, 800)


def process_food_image(uploaded_file, slug: str) -> ContentFile:
    """Validate, resize (max 800x800), and convert an uploaded image to WebP."""
    if uploaded_file.size > MAX_IMAGE_BYTES:
        raise ValueError("Image file must be 5 MB or smaller.")

    try:
        uploaded_file.seek(0)
        with Image.open(uploaded_file) as probe:
            fmt = (probe.format or "").upper()
            if fmt not in ALLOWED_FORMATS:
                raise ValueError("Only JPEG, PNG, and WebP images are allowed.")
            probe.verify()

        uploaded_file.seek(0)
        with Image.open(uploaded_file) as img:
            img = ImageOps.exif_transpose(img)
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGBA" if "A" in img.getbands() else "RGB")
            img.thumbnail(STANDARD_MAX_SIZE, Image.Resampling.LANCZOS)
            out = BytesIO()
            img.save(out, format="WEBP", quality=85)
            return ContentFile(out.getvalue(), name=f"{slug}.webp")
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("Invalid or corrupted image file.") from exc

"""
Service that orchestrates image analysis.

Responsibilities:
- Validate the uploaded file (type, size)
- Save the image to the configured directory
- Call the active AI provider
- Persist the result to the database
"""
import os
import uuid
from pathlib import Path

from PIL import Image
from sqlalchemy.orm import Session

from app.ai_providers import get_provider
from app.config import UPLOAD_DIR, ALLOWED_EXTENSIONS, MAX_FILE_SIZE_MB, RESPONSE_LANGUAGE
from app.models import ImageAnalysis


def _validate_extension(filename: str) -> str:
    """Validates that the file extension is allowed and returns it."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise ValueError(
            f"Format '{ext}' not supported. Allowed formats: {allowed}"
        )
    return ext


def _validate_size(image_bytes: bytes) -> None:
    """Validates that the image does not exceed the configured maximum size."""
    size_mb = len(image_bytes) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise ValueError(
            f"Image is {size_mb:.1f}MB and exceeds the {MAX_FILE_SIZE_MB}MB limit."
        )


def _save_image(image_bytes: bytes, ext: str) -> tuple[str, str]:
    """
    Saves the image to the uploads directory with a unique name.

    Returns:
        Tuple (filename, filepath) with the file name and relative path.
    """
    upload_path = Path(UPLOAD_DIR)
    upload_path.mkdir(parents=True, exist_ok=True)

    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = upload_path / filename
    filepath.write_bytes(image_bytes)

    return filename, str(filepath)


def _normalize_to_jpeg(image_bytes: bytes) -> bytes:
    """
    Converts the image to JPEG if necessary for API compatibility.
    Returns the original bytes if already compatible.
    """
    try:
        from io import BytesIO
        img = Image.open(BytesIO(image_bytes))
        # Convert to RGB if it has an alpha channel (PNG/GIF with transparency)
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGB")
        buffer = BytesIO()
        img.save(buffer, format="JPEG", quality=90)
        return buffer.getvalue()
    except Exception:
        # If conversion fails, use the original bytes
        return image_bytes


def analyze_image(
    file_bytes: bytes,
    filename: str,
    db: Session,
    language: str | None = None,
) -> ImageAnalysis:
    """
    Analyzes an image and persists the result to the database.

    Args:
        file_bytes: Binary content of the uploaded image.
        filename: Original file name (used to extract extension).
        db: Active SQLAlchemy session.
        language: ISO language code for the response. Uses the one configured in .env if None.

    Returns:
        ImageAnalysis instance saved to the database.

    Raises:
        ValueError: If the file is not valid (type or size).
        RuntimeError: If the AI provider fails.
    """
    lang = language or RESPONSE_LANGUAGE

    # Validations
    ext = _validate_extension(filename)
    _validate_size(file_bytes)

    # Normalize to JPEG for universal compatibility with vision APIs
    normalized_bytes = _normalize_to_jpeg(file_bytes)

    # Save original image (before normalizing)
    saved_filename, saved_path = _save_image(file_bytes, ext)

    # Analyze with the active AI provider
    provider = get_provider()
    result = provider.analyze_image(normalized_bytes, lang)

    # Persist to database
    record = ImageAnalysis(
        image_filename=saved_filename,
        image_path=saved_path,
        main_object=result.main_object,
        description=result.description,
        language=lang,
        provider=result.provider,
        model_used=result.model_used,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return record


def get_history(db: Session, page: int = 1, per_page: int = 10) -> dict:
    """
    Returns the paginated analysis history.

    Args:
        db: Active SQLAlchemy session.
        page: Page number (1-indexed).
        per_page: Number of records per page.

    Returns:
        Dict with items, total, page, per_page and total_pages.
    """
    offset = (page - 1) * per_page
    total = db.query(ImageAnalysis).count()
    items = (
        db.query(ImageAnalysis)
        .order_by(ImageAnalysis.created_at.desc())
        .offset(offset)
        .limit(per_page)
        .all()
    )
    return {
        "items": items,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": max(1, -(-total // per_page)),  # Ceil division
    }

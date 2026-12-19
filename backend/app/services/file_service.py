from __future__ import annotations

import uuid
from pathlib import Path
from typing import Tuple

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/webp",
}


async def save_secure_upload(upload: UploadFile, subdir: str = "documents") -> Tuple[str, str, int]:
    """Validate and store upload using randomized filename outside web root."""
    if not upload.filename:
        raise HTTPException(status_code=400, detail="Missing filename")

    ext = Path(upload.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}.",
        )
    if upload.content_type and upload.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported content type. Upload PDF, JPEG, PNG, or WEBP files.",
        )

    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    data = await upload.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_MB} MB.",
        )
    if len(data) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    target_dir = (settings.upload_path / subdir).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid.uuid4().hex}{ext}"
    target_path = (target_dir / stored_filename).resolve()
    if not str(target_path).startswith(str(target_dir)):
        raise HTTPException(status_code=400, detail="Invalid upload path")

    target_path.write_bytes(data)
    return upload.filename[:255], stored_filename, len(data)


def resolve_upload_path(stored_filename: str, subdir: str = "documents") -> Path:
    base_dir = (settings.upload_path / subdir).resolve()
    safe_name = Path(stored_filename).name
    target = (base_dir / safe_name).resolve()
    if not str(target).startswith(str(base_dir)) or not target.exists():
        raise HTTPException(status_code=404, detail="Document file not found")
    return target

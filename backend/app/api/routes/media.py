import uuid
from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import APIRouter, File, HTTPException, UploadFile
from sqlmodel import func, select

from app.api.deps import CurrentUser, SessionDep
from app.core.config import settings
from app.models import (
    MediaImage,
    MediaImagePublic,
    MediaImagesPublic,
    MediaImageVariantUrl,
)
from app.services.images import ImageProcessingError, process_image_upload
from app.services.s3 import StorageError, presign_get_url, put_bytes

router = APIRouter(prefix="/media", tags=["media"])

ImageVariant = Literal["normal", "thumb"]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _object_key(*, user_id: uuid.UUID, image_id: uuid.UUID, variant: ImageVariant) -> str:
    dt = _utcnow()
    return f"media/{user_id}/{dt:%Y/%m/%d}/{image_id}/{variant}.webp"


def _ensure_can_access(*, current_user: Any, image: MediaImage) -> None:
    if current_user.is_superuser:
        return
    if image.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")


@router.post("/images", response_model=MediaImagePublic)
def upload_image(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    file: UploadFile = File(...),
) -> Any:
    """
    Upload an image, convert to WebP, generate normal + thumbnail variants,
    then store them in S3-compatible storage (e.g. Cloudflare R2).
    """

    content_type = file.content_type or ""
    if not content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image uploads are supported")

    raw = file.file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Empty upload")
    if len(raw) > settings.MEDIA_MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large")

    try:
        variants = process_image_upload(raw)
    except ImageProcessingError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    bytes_to_store = len(variants.normal.data) + len(variants.thumb.data)

    # Global quota check (MVP: stop accepting new uploads once exceeded)
    from app.models import GlobalStorageUsage, UserStorageUsage, get_datetime_utc

    global_usage = session.get(GlobalStorageUsage, 1)
    if not global_usage:
        global_usage = GlobalStorageUsage(id=1)
        session.add(global_usage)
        session.commit()
        session.refresh(global_usage)
    if global_usage.bytes_stored + bytes_to_store > settings.STORAGE_GLOBAL_QUOTA_BYTES:
        raise HTTPException(status_code=507, detail="Global storage quota exceeded")

    image_id = uuid.uuid4()
    normal_key = _object_key(user_id=current_user.id, image_id=image_id, variant="normal")
    thumb_key = _object_key(user_id=current_user.id, image_id=image_id, variant="thumb")

    try:
        put_bytes(key=normal_key, data=variants.normal.data, content_type="image/webp")
        put_bytes(key=thumb_key, data=variants.thumb.data, content_type="image/webp")
    except StorageError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e

    image = MediaImage(
        id=image_id,
        owner_id=current_user.id,
        original_filename=file.filename,
        source_content_type=content_type,
        source_size_bytes=len(raw),
        source_width=variants.source_width,
        source_height=variants.source_height,
        normal_key=normal_key,
        normal_content_type=variants.normal.content_type,
        normal_size_bytes=len(variants.normal.data),
        normal_width=variants.normal.width,
        normal_height=variants.normal.height,
        thumb_key=thumb_key,
        thumb_content_type=variants.thumb.content_type,
        thumb_size_bytes=len(variants.thumb.data),
        thumb_width=variants.thumb.width,
        thumb_height=variants.thumb.height,
    )
    session.add(image)

    user_usage = session.get(UserStorageUsage, current_user.id)
    if not user_usage:
        user_usage = UserStorageUsage(user_id=current_user.id)
        session.add(user_usage)

    user_usage.bytes_stored += bytes_to_store
    user_usage.uploads_count += 1
    user_usage.r2_class_a_ops += 2
    user_usage.updated_at = get_datetime_utc()

    global_usage.bytes_stored += bytes_to_store
    global_usage.uploads_count += 1
    global_usage.r2_class_a_ops += 2
    global_usage.updated_at = get_datetime_utc()

    session.commit()
    session.refresh(image)

    return image


@router.get("/images", response_model=MediaImagesPublic)
def list_images(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
) -> Any:
    if current_user.is_superuser:
        count_statement = select(func.count()).select_from(MediaImage)
        count = session.exec(count_statement).one()
        statement = (
            select(MediaImage)
            .order_by(MediaImage.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        images = session.exec(statement).all()
    else:
        count_statement = (
            select(func.count())
            .select_from(MediaImage)
            .where(MediaImage.owner_id == current_user.id)
        )
        count = session.exec(count_statement).one()
        statement = (
            select(MediaImage)
            .where(MediaImage.owner_id == current_user.id)
            .order_by(MediaImage.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        images = session.exec(statement).all()

    return MediaImagesPublic(data=images, count=count)


@router.get("/images/{id}", response_model=MediaImagePublic)
def get_image(session: SessionDep, current_user: CurrentUser, id: uuid.UUID) -> Any:
    image = session.get(MediaImage, id)
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")
    _ensure_can_access(current_user=current_user, image=image)
    return image


@router.get("/images/{id}/url", response_model=MediaImageVariantUrl)
def get_image_url(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    variant: ImageVariant,
) -> Any:
    image = session.get(MediaImage, id)
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")
    _ensure_can_access(current_user=current_user, image=image)

    key = image.normal_key if variant == "normal" else image.thumb_key
    try:
        url = presign_get_url(key=key, expires_in=settings.S3_PRESIGNED_EXPIRES_SECONDS)
    except StorageError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e

    # Operation counters (best-effort estimate for GETs via presigned URLs)
    from app.models import GlobalStorageUsage, UserStorageUsage, get_datetime_utc

    global_usage = session.get(GlobalStorageUsage, 1)
    if not global_usage:
        global_usage = GlobalStorageUsage(id=1)
        session.add(global_usage)
        session.commit()
        session.refresh(global_usage)

    user_usage = session.get(UserStorageUsage, current_user.id)
    if not user_usage:
        user_usage = UserStorageUsage(user_id=current_user.id)
        session.add(user_usage)

    user_usage.r2_class_b_ops += 1
    user_usage.updated_at = get_datetime_utc()
    global_usage.r2_class_b_ops += 1
    global_usage.updated_at = get_datetime_utc()
    session.commit()

    return MediaImageVariantUrl(url=url, expires_in=settings.S3_PRESIGNED_EXPIRES_SECONDS)


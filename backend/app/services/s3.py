from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import settings


class StorageError(RuntimeError):
    pass


@dataclass(frozen=True)
class PutResult:
    bucket: str
    key: str
    etag: str | None


def _require_storage_settings() -> None:
    if not settings.S3_ENDPOINT_URL:
        raise StorageError("S3_ENDPOINT_URL is not configured")
    if not settings.S3_BUCKET_NAME:
        raise StorageError("S3_BUCKET_NAME is not configured")
    if not settings.S3_ACCESS_KEY_ID or not settings.S3_SECRET_ACCESS_KEY:
        raise StorageError("S3 credentials are not configured")


@lru_cache
def get_s3_client():
    _require_storage_settings()
    session = boto3.session.Session()
    return session.client(
        "s3",
        endpoint_url=str(settings.S3_ENDPOINT_URL),
        aws_access_key_id=settings.S3_ACCESS_KEY_ID,
        aws_secret_access_key=settings.S3_SECRET_ACCESS_KEY,
        region_name=settings.S3_REGION,
        config=Config(signature_version="s3v4"),
    )


def put_bytes(
    *,
    key: str,
    data: bytes,
    content_type: str,
    cache_control: str = "public, max-age=31536000, immutable",
) -> PutResult:
    client = get_s3_client()
    try:
        resp = client.put_object(
            Bucket=settings.S3_BUCKET_NAME,
            Key=key,
            Body=data,
            ContentType=content_type,
            CacheControl=cache_control,
        )
    except (BotoCoreError, ClientError) as e:
        raise StorageError("Failed to upload object") from e
    etag = resp.get("ETag")
    return PutResult(bucket=settings.S3_BUCKET_NAME, key=key, etag=etag)


def presign_get_url(*, key: str, expires_in: int | None = None) -> str:
    client = get_s3_client()
    try:
        return client.generate_presigned_url(
            "get_object",
            Params={"Bucket": settings.S3_BUCKET_NAME, "Key": key},
            ExpiresIn=expires_in or settings.S3_PRESIGNED_EXPIRES_SECONDS,
        )
    except (BotoCoreError, ClientError) as e:
        raise StorageError("Failed to generate presigned URL") from e


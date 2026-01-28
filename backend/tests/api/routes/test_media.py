import uuid
from io import BytesIO
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image
from sqlmodel import Session

from app.core.config import settings
from app.models import MediaImage, UserStorageUsage


def _make_test_png() -> bytes:
    img = Image.new("RGB", (16, 16), color=(255, 0, 0))
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_upload_image_and_presign_url(
    client: TestClient, normal_user_token_headers: dict[str, str], db: Session
) -> None:
    png = _make_test_png()

    with (
        patch("app.api.routes.media.put_bytes", return_value=None) as put_mock,
        patch(
            "app.api.routes.media.presign_get_url",
            return_value="https://example.com/test.webp",
        ),
    ):
        r = client.post(
            f"{settings.API_V1_STR}/media/images",
            headers=normal_user_token_headers,
            files={"file": ("test.png", png, "image/png")},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["source_content_type"] == "image/png"
        assert body["normal_content_type"] == "image/webp"
        assert body["thumb_content_type"] == "image/webp"
        assert "id" in body

        put_mock.assert_called()
        assert put_mock.call_count == 2

        image = db.get(MediaImage, uuid.UUID(body["id"]))
        assert image

        r2 = client.get(
            f"{settings.API_V1_STR}/media/images/{image.id}/url?variant=thumb",
            headers=normal_user_token_headers,
        )
        assert r2.status_code == 200
        body2 = r2.json()
        assert body2["url"] == "https://example.com/test.webp"
        assert body2["expires_in"] == settings.S3_PRESIGNED_EXPIRES_SECONDS

        usage = db.get(UserStorageUsage, image.owner_id)
        assert usage
        assert usage.uploads_count >= 1
        assert usage.r2_class_a_ops >= 2
        assert usage.r2_class_b_ops >= 1

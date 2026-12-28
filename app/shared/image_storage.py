"""Chuyển ảnh sang WebP và ghi, xóa object trên Cloudflare R2. Không mang nghiệp vụ."""

import asyncio
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from typing import Any, BinaryIO
from urllib.parse import urlsplit
from uuid import uuid4

import boto3
from botocore.config import Config as S3Config
from botocore.exceptions import BotoCoreError, ClientError
from PIL import Image, ImageOps

from app.config.settings import Config
from app.shared.slugs import slugify

_logger = logging.getLogger(__name__)
_FORMATS = ("JPEG", "PNG", "WEBP")


class ImageStorageError(Exception):
    def __init__(self, message: str, status: int = 503):
        super().__init__(message)
        self.message = message
        self.status = status


@dataclass(frozen=True)
class ImageFile:
    filename: str
    data: bytes


def slug(value: str) -> str:
    return slugify(value)[:80].rstrip("-") or "anh"


def to_webp(file: BinaryIO) -> bytes:
    """Nhận diện JPEG, PNG, WebP bằng chữ ký tệp; tệp khác báo ValueError."""
    output = BytesIO()
    try:
        with Image.open(file, formats=_FORMATS) as image:
            oriented = ImageOps.exif_transpose(image)
            oriented.convert("RGBA").save(output, format="WEBP", quality=86)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise ValueError("Ảnh không phải JPEG, PNG hoặc WebP hợp lệ.") from None
    return output.getvalue()


@lru_cache(maxsize=1)
def r2_client():
    if not all((Config.R2_BUCKET, Config.R2_ENDPOINT, Config.R2_ACCESS_KEY_ID, Config.R2_SECRET_ACCESS_KEY)):
        raise ImageStorageError("Chưa cấu hình kho ảnh Cloudflare R2.")
    return boto3.client(
        "s3",
        endpoint_url=Config.R2_ENDPOINT,
        aws_access_key_id=Config.R2_ACCESS_KEY_ID,
        aws_secret_access_key=Config.R2_SECRET_ACCESS_KEY,
        region_name="auto",
        config=S3Config(connect_timeout=3, read_timeout=10, retries={"total_max_attempts": 2, "mode": "standard"}),
    )


def _put_object(client: Callable[[], Any], owner: str, image: ImageFile, key: str, write_id: str) -> None:
    client().put_object(
        Bucket=Config.R2_BUCKET,
        Key=key,
        Body=BytesIO(image.data),
        ContentLength=len(image.data),
        ContentType="image/webp",
        IfNoneMatch="*",
        Metadata={"owner": owner, "write-id": write_id},
    )


async def upload_images(
    client: Callable[[], Any], owner: str, folder: str, images: list[ImageFile], attempted: dict[str, str],
) -> list[str]:
    """Tải ảnh lên `folder` mà không ghi đè. `attempted` nhận URL và write-id đã thử, để bên gọi dọn khi lỗi."""
    if not images:
        return []
    base_url = Config.R2_PUBLIC_BASE_URL.rstrip("/")
    try:
        base = urlsplit(base_url)
    except ValueError:
        raise ImageStorageError("URL công khai của kho ảnh Cloudflare R2 không hợp lệ.") from None
    if base.scheme != "https" or not base.hostname or base.username is not None or base.query or base.fragment:
        raise ImageStorageError("Chưa cấu hình URL công khai hợp lệ cho kho ảnh Cloudflare R2.")

    urls = []
    for image in images:
        filename = re.split(r"[/\\]", image.filename)[-1]
        stem = slug(filename.rsplit(".", 1)[0])
        for attempt in range(6):
            suffix = f"-{uuid4().hex[:6]}" if attempt else ""
            key = f"{folder}/{stem}{suffix}.webp"
            url = f"{base_url}/{key}"
            if len(url) > 500:
                raise ImageStorageError("URL kho ảnh Cloudflare R2 vượt giới hạn lưu trữ.")
            if url in attempted:
                continue
            write_id = uuid4().hex
            attempted[url] = write_id
            upload = asyncio.create_task(asyncio.to_thread(_put_object, client, owner, image, key, write_id))
            try:
                await asyncio.shield(upload)
            except asyncio.CancelledError:
                # Chờ SDK hoàn tất trước khi service kiểm tra và dọn object.
                try:
                    await upload
                except (BotoCoreError, ClientError, ImageStorageError):
                    _logger.warning("Tải ảnh R2 bị gián đoạn tại %s", key)
                raise
            except (BotoCoreError, ClientError) as exc:
                if isinstance(exc, ClientError) and (
                    exc.response.get("Error", {}).get("Code") in {"412", "PreconditionFailed"}
                    or exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode") == 412
                ):
                    del attempted[url]
                    continue
                _logger.warning("Không thể tải ảnh lên R2 tại %s", key)
                raise ImageStorageError(f"Không thể tải ảnh {image.filename} lên R2, vui lòng thử lại.") from None
            urls.append(url)
            break
        else:
            raise ImageStorageError("Không thể tạo tên ảnh duy nhất trên R2, vui lòng thử lại.")
    return urls


def is_managed_url(url: str, key_pattern: re.Pattern[str]) -> bool:
    base = Config.R2_PUBLIC_BASE_URL.rstrip("/")
    return bool(base and url.startswith(base + "/") and key_pattern.fullmatch(url.removeprefix(base + "/")))


def _delete_owned(client: Callable[[], Any], owner: str, url: str, write_id: str | None) -> None:
    key = url.removeprefix(Config.R2_PUBLIC_BASE_URL.rstrip("/") + "/")
    r2 = client()
    try:
        metadata = r2.head_object(Bucket=Config.R2_BUCKET, Key=key).get("Metadata", {})
    except ClientError as exc:
        if exc.response["Error"]["Code"] in {"404", "NoSuchKey", "NotFound"}:
            return
        raise
    if metadata.get("owner") == owner and (write_id is None or metadata.get("write-id") == write_id):
        r2.delete_object(Bucket=Config.R2_BUCKET, Key=key)


async def delete_owned_image(client: Callable[[], Any], owner: str, url: str, write_id: str | None) -> None:
    """Xóa object khi đúng `owner` (và `write_id` nếu có). Lỗi R2 chỉ ghi log."""
    try:
        await asyncio.to_thread(_delete_owned, client, owner, url, write_id)
    except (BotoCoreError, ClientError, ImageStorageError):
        _logger.warning("Không thể dọn ảnh trên R2 tại %s", url)

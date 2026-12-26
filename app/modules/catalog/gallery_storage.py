"""Kiểm tra ảnh sản phẩm, banner và quản lý object trên Cloudflare R2."""

import asyncio
import logging
import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from os import SEEK_END
from urllib.parse import urlsplit
from uuid import uuid4

import boto3
from botocore.config import Config as S3Config
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import UploadFile
from PIL import Image, ImageOps

from app.config.settings import Config

from .errors import CatalogError
from .schemas import MAX_IMAGE_BYTES

_logger = logging.getLogger(__name__)
_FORMATS = ("JPEG", "PNG", "WEBP")
_OBJECT_KEY = re.compile(
    r"product-image/SP-[0-9]{4}/[0-9a-f]{32}\.(?:jpg|png|webp)"
    r"|(?:sobie-products/SP-[0-9]{4}|sobie-collections/[a-z0-9-]{1,80})/[a-z0-9-]{1,87}\.webp"
)
_OWNER = "sobie-product-gallery"


@dataclass(frozen=True)
class GalleryImage:
    filename: str
    data: bytes


def slug(value: str) -> str:
    value = unicodedata.normalize("NFD", value.lower().replace("đ", "d"))
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub("[^a-z0-9]+", "-", value).strip("-")[:80].rstrip("-") or "anh"


def _inspect_image(upload: UploadFile, banner: bool) -> GalleryImage:
    label = "Ảnh banner" if banner else f"Ảnh {upload.filename}"
    file = upload.file
    size = file.seek(0, SEEK_END)
    file.seek(0)
    if size > MAX_IMAGE_BYTES:
        raise CatalogError("Ảnh banner tối đa 5 MB" if banner else f"{label} vượt quá 5 MB.")
    try:
        output = BytesIO()
        with Image.open(file, formats=_FORMATS) as image:
            oriented = ImageOps.exif_transpose(image)
            oriented.convert("RGBA").save(output, format="WEBP", quality=86)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        if banner:
            raise CatalogError("Ảnh banner phải là JPEG, PNG hoặc WebP") from None
        raise CatalogError(f"{label} không phải ảnh JPEG, PNG hoặc WebP hợp lệ.") from None
    return GalleryImage(upload.filename or "", output.getvalue())


async def validate_images(uploads: Iterable[UploadFile], *, banner: bool = False) -> list[GalleryImage]:
    return [await asyncio.to_thread(_inspect_image, upload, banner) for upload in uploads]


@lru_cache(maxsize=1)
def _r2_client():
    if not all((Config.R2_BUCKET, Config.R2_ENDPOINT, Config.R2_ACCESS_KEY_ID, Config.R2_SECRET_ACCESS_KEY)):
        raise CatalogError("Chưa cấu hình kho ảnh Cloudflare R2.", 503)
    return boto3.client(
        "s3",
        endpoint_url=Config.R2_ENDPOINT,
        aws_access_key_id=Config.R2_ACCESS_KEY_ID,
        aws_secret_access_key=Config.R2_SECRET_ACCESS_KEY,
        region_name="auto",
        config=S3Config(connect_timeout=3, read_timeout=10, retries={"total_max_attempts": 2, "mode": "standard"}),
    )


def _put_object(image: GalleryImage, key: str, write_id: str) -> None:
    _r2_client().put_object(
        Bucket=Config.R2_BUCKET,
        Key=key,
        Body=BytesIO(image.data),
        ContentLength=len(image.data),
        ContentType="image/webp",
        IfNoneMatch="*",
        Metadata={"owner": _OWNER, "write-id": write_id},
    )


async def upload_images(
    folder: str, images: list[GalleryImage], attempted: dict[str, str],
    *, banner: bool = False,
) -> list[str]:
    if not images:
        return []
    base_url = Config.R2_PUBLIC_BASE_URL.rstrip("/")
    try:
        base = urlsplit(base_url)
    except ValueError:
        raise CatalogError("URL công khai của kho ảnh Cloudflare R2 không hợp lệ.", 503) from None
    if base.scheme != "https" or not base.hostname or base.username is not None or base.query or base.fragment:
        raise CatalogError("Chưa cấu hình URL công khai hợp lệ cho kho ảnh Cloudflare R2.", 503)

    prefix = "sobie-collections" if banner else "sobie-products"
    urls = []
    for image in images:
        filename = re.split(r"[/\\]", image.filename)[-1]
        stem = slug(filename.rsplit(".", 1)[0])
        for attempt in range(6):
            suffix = f"-{uuid4().hex[:6]}" if attempt else ""
            key = f"{prefix}/{folder}/{stem}{suffix}.webp"
            url = f"{base_url}/{key}"
            if len(url) > 500:
                raise CatalogError("URL kho ảnh Cloudflare R2 vượt giới hạn lưu trữ.", 503)
            if url in attempted:
                continue
            write_id = uuid4().hex
            attempted[url] = write_id
            upload = asyncio.create_task(asyncio.to_thread(_put_object, image, key, write_id))
            try:
                await asyncio.shield(upload)
            except asyncio.CancelledError:
                # Chờ SDK hoàn tất trước khi service kiểm tra và dọn object.
                try:
                    await upload
                except (BotoCoreError, ClientError, CatalogError):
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
                raise CatalogError(f"Không thể tải ảnh {image.filename} lên R2, vui lòng thử lại.", 503) from None
            urls.append(url)
            break
        else:
            raise CatalogError("Không thể tạo tên ảnh duy nhất trên R2, vui lòng thử lại.", 503)
    return urls


def is_managed_url(url: str) -> bool:
    base = Config.R2_PUBLIC_BASE_URL.rstrip("/")
    return bool(base and url.startswith(base + "/") and _OBJECT_KEY.fullmatch(url.removeprefix(base + "/")))


def _delete_owned(url: str, write_id: str | None) -> None:
    key = url.removeprefix(Config.R2_PUBLIC_BASE_URL.rstrip("/") + "/")
    client = _r2_client()
    try:
        metadata = client.head_object(Bucket=Config.R2_BUCKET, Key=key).get("Metadata", {})
    except ClientError as exc:
        if exc.response["Error"]["Code"] in {"404", "NoSuchKey", "NotFound"}:
            return
        raise
    if metadata.get("owner") == _OWNER and (write_id is None or metadata.get("write-id") == write_id):
        client.delete_object(Bucket=Config.R2_BUCKET, Key=key)


async def delete_owned_image(url: str, write_id: str | None) -> None:
    if not is_managed_url(url):
        return
    try:
        await asyncio.to_thread(_delete_owned, url, write_id)
    except (BotoCoreError, ClientError, CatalogError):
        _logger.warning("Không thể dọn ảnh trên R2 tại %s", url)

"""Ảnh của bài viết trên Cloudflare R2: sobie-blog/<tiêu đề dạng địa chỉ>/<tên ảnh>.webp."""

import asyncio
import re
from os import SEEK_END

from fastapi import UploadFile

from app.shared import image_storage

from .errors import ContentError
from .schemas import MAX_IMAGE_BYTES

# Chỉ object có owner này mới bị dọn. Ảnh mẫu của seed dùng owner khác nên luôn được giữ.
_OWNER = "sobie-article-image"
_OBJECT_KEY = re.compile(r"sobie-blog/[a-z0-9-]{1,80}/[a-z0-9-]{1,87}\.webp")
_r2_client = image_storage.r2_client


def _inspect_image(upload: UploadFile, field: str) -> image_storage.ImageFile:
    file, name = upload.file, upload.filename or ""
    size = file.seek(0, SEEK_END)
    file.seek(0)
    message = f"Ảnh {name} vượt quá 5 MB."
    if size <= MAX_IMAGE_BYTES:
        try:
            return image_storage.ImageFile(name, image_storage.to_webp(file))
        except ValueError:
            message = f"Ảnh {name} không phải ảnh JPEG, PNG hoặc WebP hợp lệ."
    raise ContentError(message, errors={field: message})


async def validate_image(upload: UploadFile, field: str) -> image_storage.ImageFile:
    return await asyncio.to_thread(_inspect_image, upload, field)


async def upload_images(title: str, images: list[image_storage.ImageFile], attempted: dict[str, str]) -> list[str]:
    folder = f"sobie-blog/{image_storage.slug(title)}"
    try:
        return await image_storage.upload_images(_r2_client, _OWNER, folder, images, attempted)
    except image_storage.ImageStorageError as exc:
        raise ContentError(exc.message, exc.status) from None


def is_managed_url(url: str) -> bool:
    return image_storage.is_managed_url(url, _OBJECT_KEY)


async def delete_owned_image(url: str, write_id: str | None) -> None:
    if is_managed_url(url):
        await image_storage.delete_owned_image(_r2_client, _OWNER, url, write_id)

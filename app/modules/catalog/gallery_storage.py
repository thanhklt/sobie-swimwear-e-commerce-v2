"""Kiểm tra ảnh sản phẩm, banner và quản lý object trên Cloudflare R2."""

import asyncio
import re
from collections.abc import Iterable
from os import SEEK_END

from fastapi import UploadFile

from app.shared import image_storage

from .errors import CatalogError
from .schemas import MAX_IMAGE_BYTES

_OBJECT_KEY = re.compile(
    r"product-image/SP-[0-9]{4}/[0-9a-f]{32}\.(?:jpg|png|webp)"
    r"|(?:sobie-products/SP-[0-9]{4}|sobie-collections/[a-z0-9-]{1,80})/[a-z0-9-]{1,87}\.webp"
)
_OWNER = "sobie-product-gallery"
GalleryImage = image_storage.ImageFile
slug = image_storage.slug
_r2_client = image_storage.r2_client


def _inspect_image(upload: UploadFile, banner: bool) -> GalleryImage:
    label = "Ảnh banner" if banner else f"Ảnh {upload.filename}"
    file = upload.file
    size = file.seek(0, SEEK_END)
    file.seek(0)
    if size > MAX_IMAGE_BYTES:
        raise CatalogError("Ảnh banner tối đa 5 MB" if banner else f"{label} vượt quá 5 MB.")
    try:
        data = image_storage.to_webp(file)
    except ValueError:
        if banner:
            raise CatalogError("Ảnh banner phải là JPEG, PNG hoặc WebP") from None
        raise CatalogError(f"{label} không phải ảnh JPEG, PNG hoặc WebP hợp lệ.") from None
    return GalleryImage(upload.filename or "", data)


async def validate_images(uploads: Iterable[UploadFile], *, banner: bool = False) -> list[GalleryImage]:
    return [await asyncio.to_thread(_inspect_image, upload, banner) for upload in uploads]


async def upload_images(
    folder: str, images: list[GalleryImage], attempted: dict[str, str],
    *, banner: bool = False,
) -> list[str]:
    prefix = "sobie-collections" if banner else "sobie-products"
    try:
        return await image_storage.upload_images(_r2_client, _OWNER, f"{prefix}/{folder}", images, attempted)
    except image_storage.ImageStorageError as exc:
        raise CatalogError(exc.message, exc.status) from None


def is_managed_url(url: str) -> bool:
    return image_storage.is_managed_url(url, _OBJECT_KEY)


async def delete_owned_image(url: str, write_id: str | None) -> None:
    if is_managed_url(url):
        await image_storage.delete_owned_image(_r2_client, _OWNER, url, write_id)

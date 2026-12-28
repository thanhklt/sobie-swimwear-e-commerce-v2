"""Schema Pydantic của module content."""

from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import UploadFile
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints
from starlette.datastructures import UploadFile as StarletteUploadFile

MAX_TITLE_LENGTH = 255
MAX_CONTENT_LENGTH = 20_000  # ký tự chữ người đọc thấy, không tính ảnh và mã định dạng
MAX_IMAGE_BYTES = 5 * 1024 * 1024

ArticleStatus = Literal["HIDDEN", "VISIBLE"]
ArticleNotice = Literal["created", "updated", "visible", "hidden", "ordered", "deleted"]


class ArticleBase(BaseModel):
    article_title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_TITLE_LENGTH)]
    article_content: Annotated[str, StringConstraints(min_length=1)]
    article_cover_image_url: str | None = Field(default=None, max_length=500)


class ArticleCreate(ArticleBase):
    pass


class Article(ArticleBase):
    model_config = ConfigDict(from_attributes=True)

    article_key: UUID
    article_slug: str
    article_status: ArticleStatus
    article_order_no: int
    article_created_at: datetime
    article_updated_at: datetime


class VisibleArticle(BaseModel):
    """Bài Hiển thị cho module khác. Bài không có ảnh đại diện nhận ảnh mặc định của bài viết."""

    title: str
    slug: str
    content: str
    cover_image_url: str
    created_at: datetime


def _text(value: Any) -> str:
    return value if isinstance(value, str) else ""


def _is_file(value: Any) -> bool:
    return isinstance(value, StarletteUploadFile) and bool(value.filename)


def _file(value: Any) -> Any:
    return value if _is_file(value) else None


def _files(value: Any) -> list[Any]:
    values = value if isinstance(value, (list, tuple)) else [value]
    return [item for item in values if _is_file(item)]


class ArticleForm(BaseModel):
    """Dữ liệu thô của form. Service kiểm tra giới hạn để trả lại form kèm nội dung vừa nhập."""

    title: Annotated[str, BeforeValidator(_text)] = ""
    content: Annotated[str, BeforeValidator(_text)] = ""
    cover_image: Annotated[UploadFile | None, BeforeValidator(_file)] = None
    remove_cover: Annotated[bool, BeforeValidator(lambda value: value == "1")] = False
    content_image: Annotated[list[UploadFile], BeforeValidator(_files)] = []


class ArticlePath(BaseModel):
    article_key: UUID


class ArticleStatusForm(BaseModel):
    status: ArticleStatus


class ArticleDeleteForm(BaseModel):
    confirm: Literal["yes"]


class ArticleOrderForm(BaseModel):
    article_key: list[UUID] = []


class ArticleListQuery(BaseModel):
    notice: Annotated[
        ArticleNotice | None,
        BeforeValidator(lambda value: value if value in ArticleNotice.__args__ else None),
    ] = None

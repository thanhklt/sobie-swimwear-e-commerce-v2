"""Nhân viên quản lý bài viết Góc SOBIE."""

from collections.abc import Callable
from datetime import UTC, datetime
from itertools import count
from uuid import UUID

from sqlmodel.ext.asyncio.session import AsyncSession

from app.modules.content import article_html, article_images, cache, models, schemas
from app.modules.content.errors import ContentError
from app.modules.content.repository import articles as article_repository
from app.modules.content.services import _common
from app.shared.formatting import group_thousands
from app.shared.slugs import slugify


def _now() -> datetime:
    return datetime.now(UTC)


# UC-45 Quản lý bài viết Góc SOBIE — Main 1 (specs/use-cases/content/UC-45-manage-articles.md)
async def list_articles(session_factory: Callable[[], AsyncSession]) -> list[schemas.Article]:
    async with _common._read_session(session_factory) as db:
        return [schemas.Article.model_validate(article) for article in await article_repository.read_articles(db)]


async def get_article(session_factory: Callable[[], AsyncSession], key: UUID) -> schemas.Article:
    async with _common._read_session(session_factory) as db:
        return schemas.Article.model_validate(await _require_article(db, key))


# UC-45 Quản lý bài viết Góc SOBIE — Main 2–7; E2, E3, E5, E6 (specs/use-cases/content/UC-45-manage-articles.md)
async def create_article(session_factory: Callable[[], AsyncSession], form: schemas.ArticleForm) -> UUID:
    body, attempted = await _prepare(session_factory, form, current_cover=None)
    async with _common._write_transaction(session_factory, attempted) as db:
        now = _now()
        article = models.Article(
            **body.model_dump(),
            article_slug=await _unique_slug(db, body.article_title),
            article_status="HIDDEN",
            article_order_no=await article_repository.read_a_article_max_order_no(db) + 1,
            article_created_at=now,
            article_updated_at=now,
        )
        key = article.article_key
        await article_repository.create_a_article(db, article)
    await cache.invalidate()
    return key


# UC-45 Quản lý bài viết Góc SOBIE — 2a, 7a; E2, E3, E5, E6 (specs/use-cases/content/UC-45-manage-articles.md)
async def update_article(session_factory: Callable[[], AsyncSession], key: UUID, form: schemas.ArticleForm) -> None:
    current = await get_article(session_factory, key)
    body, attempted = await _prepare(session_factory, form, current_cover=current.article_cover_image_url)
    async with _common._write_transaction(session_factory, attempted) as db:
        article = await _require_article(db, key)
        old_urls = _image_urls(article)
        values = body.model_dump()
        if body.article_title != article.article_title:
            values["article_slug"] = await _unique_slug(db, body.article_title, exclude_key=key)
        article.sqlmodel_update({**values, "article_updated_at": _now()})
        await article_repository.update_a_article(db, article)
        unused_urls = old_urls - _image_urls(article)
    await cache.invalidate()
    await _common._remove_unused_images(session_factory, dict.fromkeys(unused_urls))


# UC-45 Quản lý bài viết Góc SOBIE — 2b; E5, E6 (specs/use-cases/content/UC-45-manage-articles.md)
async def set_article_status(
    session_factory: Callable[[], AsyncSession], key: UUID, status: schemas.ArticleStatus,
) -> None:
    async with _common._write_transaction(session_factory) as db:
        article = await _require_article(db, key)
        if article.article_status != status:
            article.article_status = status
            if status == "VISIBLE":
                article.article_order_no = await article_repository.read_a_article_max_order_no(db) + 1
            await article_repository.update_a_article(db, article)
    await cache.invalidate()


# UC-45 Quản lý bài viết Góc SOBIE — 2d; E4, E5, E6 (specs/use-cases/content/UC-45-manage-articles.md)
async def set_article_order(session_factory: Callable[[], AsyncSession], keys: list[UUID]) -> None:
    async with _common._write_transaction(session_factory) as db:
        articles = {article.article_key: article for article in await article_repository.read_articles(db)}
        if len(keys) != len(articles) or set(keys) != articles.keys():
            raise ContentError(
                "Danh sách bài viết đã thay đổi nên thứ tự chưa được lưu. Vui lòng tải lại trang rồi sắp xếp lại.", 409,
            )
        await article_repository.update_articles_order(db, [articles[key] for key in keys])
    await cache.invalidate()


# UC-45 Quản lý bài viết Góc SOBIE — 2c, 7a; E5, E6 (specs/use-cases/content/UC-45-manage-articles.md)
async def delete_article(session_factory: Callable[[], AsyncSession], key: UUID) -> None:
    async with _common._write_transaction(session_factory) as db:
        article = await _require_article(db, key)
        unused_urls = _image_urls(article)
        await article_repository.delete_a_article(db, article)
    await cache.invalidate()
    await _common._remove_unused_images(session_factory, dict.fromkeys(unused_urls))


def clean_content(content: str) -> str:
    """Nội dung vừa nhập sau khi lọc, để điền lại form khi lưu lỗi."""
    return article_html.clean(content).html


async def _require_article(db: AsyncSession, key: UUID) -> models.Article:
    article = await article_repository.read_a_article(db, key)
    if article is None:
        raise ContentError("Không tìm thấy bài viết.", 404)
    return article


def _image_urls(article: models.Article) -> set[str]:
    urls = set(article_html.clean(article.article_content).image_urls)
    if article.article_cover_image_url:
        urls.add(article.article_cover_image_url)
    return urls


async def _unique_slug(db: AsyncSession, title: str, *, exclude_key: UUID | None = None) -> str:
    base = slugify(title)
    used = await article_repository.read_articles_slugs(db, base, exclude_key=exclude_key)
    if base not in used:
        return base
    return next(slug for number in count(2) if (slug := f"{base}-{number}") not in used)


async def _prepare(
    session_factory: Callable[[], AsyncSession], form: schemas.ArticleForm, *, current_cover: str | None,
) -> tuple[schemas.ArticleCreate, dict[str, str]]:
    """Kiểm tra form rồi tải ảnh mới lên R2. Trả dữ liệu để lưu và ảnh đã tải (URL, write-id)."""
    title = article_html.clean_text(form.title).strip()
    # Địa chỉ tạm của ảnh vừa chọn: upload:0 là tệp đầu tiên của content_image.
    placeholders = [f"upload:{index}" for index in range(len(form.content_image))]
    draft = article_html.clean(form.content, dict(zip(placeholders, placeholders, strict=True)))
    errors = {}
    if not title:
        errors["title"] = "Vui lòng nhập tiêu đề."
    elif len(title) > schemas.MAX_TITLE_LENGTH:
        errors["title"] = f"Tiêu đề tối đa {schemas.MAX_TITLE_LENGTH} ký tự."
    elif not slugify(title):
        errors["title"] = "Tiêu đề cần có ít nhất một chữ cái hoặc chữ số."
    if not draft.has_content:
        errors["content"] = "Vui lòng nhập nội dung có chữ hoặc ảnh."
    elif draft.text_length > schemas.MAX_CONTENT_LENGTH:
        limit, length = group_thousands(schemas.MAX_CONTENT_LENGTH), group_thousands(draft.text_length)
        errors["content"] = f"Nội dung tối đa {limit} ký tự, hiện có {length} ký tự."
    if errors:
        raise ContentError("Bài viết chưa được lưu.", errors=errors)

    # Kiểm tra mọi tệp trước khi tải tệp đầu tiên lên R2.
    images = []
    if form.cover_image is not None:
        images.append(await article_images.validate_image(form.cover_image, "cover_image"))
    used = []
    for placeholder, upload in zip(placeholders, form.content_image, strict=True):
        image = await article_images.validate_image(upload, "content")
        if placeholder in draft.image_urls:
            used.append(placeholder)
            images.append(image)

    attempted: dict[str, str] = {}
    try:
        urls = await article_images.upload_images(title, images, attempted)
    except BaseException:
        await _common._remove_unused_images(session_factory, attempted)
        raise
    cover_url = None if form.remove_cover else current_cover
    if form.cover_image is not None:
        cover_url = urls.pop(0)
    body = schemas.ArticleCreate(
        article_title=title,
        article_content=article_html.clean(form.content, dict(zip(used, urls, strict=True))).html,
        article_cover_image_url=cover_url,
    )
    return body, attempted

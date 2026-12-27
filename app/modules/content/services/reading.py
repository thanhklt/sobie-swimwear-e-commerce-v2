"""Đọc bài Hiển thị cho module khác, luôn đọc thẳng PostgreSQL."""

from collections.abc import Callable

from sqlmodel.ext.asyncio.session import AsyncSession

from app.config.settings import Config
from app.modules.content import models, schemas
from app.modules.content.repository import articles as article_repository
from app.modules.content.services import _common


def _visible_article(article: models.Article) -> schemas.VisibleArticle:
    return schemas.VisibleArticle(
        title=article.article_title,
        slug=article.article_slug,
        content=article.article_content,
        cover_image_url=article.article_cover_image_url
        or f"{Config.R2_PUBLIC_BASE_URL.rstrip('/')}/default-image.webp",
        created_at=article.article_created_at,
    )


async def list_visible_articles(
    session_factory: Callable[[], AsyncSession], *, limit: int | None = None,
) -> list[schemas.VisibleArticle]:
    async with _common._read_session(session_factory) as db:
        articles = await article_repository.read_articles(db, status="VISIBLE", limit=limit)
        return [_visible_article(article) for article in articles]


async def get_visible_article(session_factory: Callable[[], AsyncSession], slug: str) -> schemas.VisibleArticle | None:
    async with _common._read_session(session_factory) as db:
        article = await article_repository.read_a_article_by_slug(db, slug, status="VISIBLE")
        return _visible_article(article) if article is not None else None

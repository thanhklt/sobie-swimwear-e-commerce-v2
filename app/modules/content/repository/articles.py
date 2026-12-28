"""Truy vấn bảng content.article."""

from collections.abc import Iterable
from uuid import UUID

from sqlalchemy import func, or_
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.modules.content.models import Article


async def create_a_article_lock(db: AsyncSession) -> None:
    await db.exec(select(func.pg_advisory_xact_lock(func.hashtextextended("content.article", 0))))


async def read_articles(db: AsyncSession, *, status: str | None = None, limit: int | None = None) -> list[Article]:
    query = select(Article).order_by(Article.article_order_no).limit(limit)
    if status is not None:
        query = query.where(Article.article_status == status)
    return list(await db.exec(query))


async def read_a_article(db: AsyncSession, key: UUID) -> Article | None:
    return await db.get(Article, key)


async def read_a_article_by_slug(db: AsyncSession, slug: str, *, status: str) -> Article | None:
    return (await db.exec(
        select(Article).where(Article.article_slug == slug, Article.article_status == status)
    )).one_or_none()


async def read_articles_slugs(db: AsyncSession, base: str, *, exclude_key: UUID | None = None) -> set[str]:
    query = select(Article.article_slug).where(
        or_(Article.article_slug == base, Article.article_slug.startswith(f"{base}-", autoescape=True))
    )
    if exclude_key is not None:
        query = query.where(Article.article_key != exclude_key)
    return set(await db.exec(query))


async def read_a_article_max_order_no(db: AsyncSession) -> int:
    return (await db.exec(select(func.coalesce(func.max(Article.article_order_no), 0)))).one()


async def read_articles_referenced_image_urls(db: AsyncSession, urls: Iterable[str]) -> set[str]:
    urls = set(urls)
    rows = (await db.exec(
        select(Article.article_cover_image_url, Article.article_content).where(or_(
            Article.article_cover_image_url.in_(urls),
            *(Article.article_content.contains(url, autoescape=True) for url in urls),
        ))
    )).all()
    return {url for url in urls if any(url == cover or url in content for cover, content in rows)}


async def create_a_article(db: AsyncSession, article: Article) -> None:
    db.add(article)
    await db.flush()


async def update_a_article(db: AsyncSession, article: Article) -> None:
    db.add(article)
    await db.flush()


async def update_articles_order(db: AsyncSession, articles: Iterable[Article]) -> None:
    for order_no, article in enumerate(articles, 1):
        article.article_order_no = order_no
        db.add(article)
    await db.flush()


async def delete_a_article(db: AsyncSession, article: Article) -> None:
    await db.delete(article)
    await db.flush()

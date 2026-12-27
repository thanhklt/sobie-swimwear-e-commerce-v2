"""Hàm công khai của module content cho module khác."""

from collections.abc import Callable

from sqlmodel.ext.asyncio.session import AsyncSession

from app.modules.content.schemas import VisibleArticle
from app.modules.content.services import reading

__all__ = ("VisibleArticle", "visible_article", "visible_articles")


async def visible_articles(
    session_factory: Callable[[], AsyncSession], *, limit: int | None = None,
) -> list[VisibleArticle]:
    """Bài Hiển thị theo thứ tự Nhân viên đã lưu."""
    return await reading.list_visible_articles(session_factory, limit=limit)


async def visible_article(session_factory: Callable[[], AsyncSession], slug: str) -> VisibleArticle | None:
    """Bài Hiển thị theo địa chỉ hiện tại; bài Ẩn, đã xóa và địa chỉ cũ trả None."""
    return await reading.get_visible_article(session_factory, slug)

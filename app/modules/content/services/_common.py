"""Session, transaction và dọn ảnh dùng chung cho service của content."""

import logging
from collections.abc import AsyncIterator, Callable, Mapping
from contextlib import asynccontextmanager

from sqlalchemy.exc import SQLAlchemyError
from sqlmodel.ext.asyncio.session import AsyncSession

from app.database.transaction import transaction
from app.modules.content import article_images
from app.modules.content.errors import ContentError
from app.modules.content.repository import articles as article_repository

_logger = logging.getLogger(__name__)


@asynccontextmanager
async def _read_session(session_factory: Callable[[], AsyncSession]) -> AsyncIterator[AsyncSession]:
    try:
        async with session_factory() as db:
            yield db
    except (SQLAlchemyError, OSError):
        _logger.exception("Content database read failed")
        raise ContentError("Không tải được bài viết, vui lòng thử lại.", 503) from None


def _is_commit_rejected(exc: BaseException) -> bool:
    """PostgreSQL trả lời đã từ chối commit. Lớp 08 và 57 là mất kết nối, kết quả chưa rõ."""
    sqlstate = getattr(getattr(exc, "orig", None), "sqlstate", None)
    return bool(sqlstate) and sqlstate[:2] not in ("08", "57")


@asynccontextmanager
async def _write_transaction(
    session_factory: Callable[[], AsyncSession], attempted: Mapping[str, str] | None = None,
) -> AsyncIterator[AsyncSession]:
    """Transaction ghi bài viết, giữ khóa chung tới khi commit.

    `attempted` là ảnh vừa tải lên cho lần ghi này: rollback thì dọn, chưa rõ kết quả commit thì giữ.
    """
    attempted = attempted or {}
    committing = False
    try:
        async with session_factory() as db, transaction(db):
            await article_repository.create_a_article_lock(db)
            yield db
            committing = True
    except BaseException as exc:
        is_database_error = isinstance(exc, (SQLAlchemyError, OSError))
        if committing and not _is_commit_rejected(exc):
            _logger.error("Chưa rõ kết quả commit bài viết, giữ ảnh vừa tải: %s", list(attempted), exc_info=exc)
            if is_database_error:
                raise ContentError(
                    "Chưa xác nhận được bài viết đã lưu hay chưa. Mở lại danh sách để kiểm tra trước khi lưu lần nữa.",
                    503,
                ) from None
            raise
        await _remove_unused_images(session_factory, attempted)
        if is_database_error:
            _logger.exception("Content database write failed")
            raise ContentError("Không thể lưu dữ liệu, vui lòng thử lại.", 503) from None
        raise


async def _remove_unused_images(
    session_factory: Callable[[], AsyncSession], candidates: Mapping[str, str | None],
) -> None:
    """Dọn ảnh do bài viết quản lý khi không còn bài nào dùng. `candidates` là URL và write-id (nếu biết)."""
    managed = {url: write_id for url, write_id in candidates.items() if article_images.is_managed_url(url)}
    if not managed:
        return
    try:
        async with _read_session(session_factory) as db:
            referenced = await article_repository.read_articles_referenced_image_urls(db, managed)
    except ContentError:
        _logger.warning("Chưa xác minh được tham chiếu, giữ %d ảnh bài viết trên R2", len(managed))
        return
    for url in managed.keys() - referenced:
        await article_images.delete_owned_image(url, managed[url])

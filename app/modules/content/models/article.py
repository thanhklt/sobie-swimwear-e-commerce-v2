"""Bảng bài viết content.article, khớp infra/postgres/init.sql."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, Text, UniqueConstraint, func, text
from sqlmodel import Field, SQLModel


class Article(SQLModel, table=True):
    __tablename__ = "article"
    __table_args__ = (
        CheckConstraint("btrim(article_title) <> ''"),
        CheckConstraint("article_slug ~ '^[a-z0-9-]+$'"),
        CheckConstraint("article_status IN ('HIDDEN', 'VISIBLE')"),
        CheckConstraint("article_order_no > 0"),
        UniqueConstraint("article_order_no", name="article_order_no_uq", deferrable=True, initially="DEFERRED"),
        {"schema": "content"},
    )

    article_key: UUID = Field(
        default_factory=uuid4,
        primary_key=True,
        sa_column_kwargs={"server_default": func.gen_random_uuid()},
    )
    article_title: str = Field(max_length=255)
    article_slug: str = Field(max_length=300, unique=True)
    article_content: str = Field(sa_type=Text)
    article_cover_image_url: str | None = Field(default=None, max_length=500)
    article_status: str = Field(default="HIDDEN", max_length=20, sa_column_kwargs={"server_default": text("'HIDDEN'")})
    article_order_no: int
    article_created_at: datetime = Field(
        sa_type=DateTime(timezone=True), sa_column_kwargs={"server_default": func.now()},
    )
    article_updated_at: datetime = Field(
        sa_type=DateTime(timezone=True), sa_column_kwargs={"server_default": func.now()},
    )

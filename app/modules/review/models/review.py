from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, Index, SmallInteger, UniqueConstraint, func
from sqlmodel import Field, SQLModel


class Review(SQLModel, table=True):
    __tablename__ = "review"
    __table_args__ = {"schema": "review"}

    review_key: UUID | None = Field(
        default=None, primary_key=True, sa_column_kwargs={"server_default": func.gen_random_uuid()},
    )
    review_account_key: UUID = Field(foreign_key="identity.account.account_key", ondelete="RESTRICT")
    review_product_key: UUID = Field(foreign_key="catalog.product.product_key", ondelete="RESTRICT")
    review_order_key: UUID = Field(foreign_key="ordering.order.order_key", ondelete="RESTRICT")
    review_rating: int = Field(
        sa_type=SmallInteger, sa_column_args=(CheckConstraint("review_rating BETWEEN 1 AND 5"),),
    )
    review_comment: str | None = Field(default=None, max_length=1000)
    review_status: str = Field(
        max_length=20, sa_column_kwargs={"server_default": "VISIBLE"},
        sa_column_args=(CheckConstraint("review_status IN ('VISIBLE', 'HIDDEN')"),),
    )
    review_created_at: datetime = Field(
        sa_type=DateTime(timezone=True), sa_column_kwargs={"server_default": func.now()},
    )


Review.__table__.append_constraint(
    UniqueConstraint("review_account_key", "review_product_key", name="review_account_product_uq"),
)
Index("review_product_created_idx", Review.review_product_key, Review.review_created_at.desc())

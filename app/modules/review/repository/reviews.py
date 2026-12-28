from uuid import UUID

from sqlalchemy import func
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.modules.review import models


async def create_a_review(db: AsyncSession, account_key, product_key, order_key, rating, comment):
    row = models.Review(
        review_account_key=account_key, review_product_key=product_key, review_order_key=order_key,
        review_rating=rating, review_comment=comment, review_status="VISIBLE",
    )
    db.add(row)
    await db.flush()
    return row


async def read_a_review_exists(db: AsyncSession, account_key: UUID, product_key: UUID) -> bool:
    review = models.Review
    query = select(review.review_key).where(
        review.review_account_key == account_key, review.review_product_key == product_key,
    )
    return (await db.exec(query)).first() is not None


async def read_reviews_product_keys(db: AsyncSession, account_key: UUID, product_keys) -> set[UUID]:
    review = models.Review
    query = select(review.review_product_key).where(
        review.review_account_key == account_key, review.review_product_key.in_(product_keys),
    )
    return set(await db.exec(query))


async def read_a_review_rating_totals(db: AsyncSession, product_key: UUID):
    review = models.Review
    query = select(func.count(), func.sum(review.review_rating)).where(
        review.review_product_key == product_key, review.review_status == "VISIBLE",
    )
    return (await db.exec(query)).one()


async def read_reviews_for_product(db: AsyncSession, product_key: UUID):
    review = models.Review
    query = select(review).where(
        review.review_product_key == product_key, review.review_status == "VISIBLE",
    ).order_by(review.review_created_at.desc(), review.review_key.desc()).limit(3)
    return (await db.exec(query)).all()

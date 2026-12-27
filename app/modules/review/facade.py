from uuid import UUID

from .schemas import ProductReviews
from .services import product_reviews


async def reviewed_product_keys(db, account_key, product_keys) -> set[UUID]:
    return await product_reviews.reviewed_product_keys(db, account_key, product_keys)


async def public_product_reviews(db, product_key) -> ProductReviews:
    return await product_reviews.public_product_reviews(db, product_key)

from uuid import UUID

from app.modules.review import schemas
from app.modules.review.repository import reviews


# UC-46 Đánh giá sản phẩm — Main 1; Alternative 1a (specs/use-cases/review/UC-46-review-product.md)
async def reviewed_product_keys(db, account_key, product_keys) -> set[UUID]:
    return await reviews.read_reviews_product_keys(db, account_key, product_keys)


# UC-46 Đánh giá sản phẩm — Main 6; điểm đánh giá dùng chung (specs/use-cases/review/UC-46-review-product.md)
async def public_product_reviews(db, product_key) -> schemas.ProductReviews:
    count, _ = await reviews.read_a_review_rating_totals(db, product_key)
    rows = await reviews.read_reviews_for_product(db, product_key) if count else ()
    return schemas.ProductReviews(count, tuple(
        schemas.PublicReview(str(row.review_account_key)[:8], row.review_rating,
                             row.review_comment, row.review_created_at)
        for row in rows
    ))

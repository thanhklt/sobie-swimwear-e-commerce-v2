from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.modules.catalog import facade as catalog
from app.modules.ordering import facade as ordering
from app.modules.review import errors, schemas
from app.modules.review.repository import reviews

_DUPLICATE = "Bạn đã đánh giá sản phẩm này."


async def _eligible_product(db, account_key, params):
    product = await ordering.get_customer_order_product(db, account_key, params.order_code, params.product_id)
    if product is None:
        raise errors.ProductNotFound
    if product.order_status != "DELIVERED":
        raise errors.ReviewDenied(
            f"Đơn đang ở trạng thái {product.status_label}. Chỉ đánh giá được khi đơn đã giao thành công."
        )
    return product


async def _check_duplicate(db, account_key, product_key):
    if await reviews.read_a_review_exists(db, account_key, product_key):
        raise errors.ReviewDenied(_DUPLICATE)


async def get_review_product(session_factory, account_key, params: schemas.ReviewParams):
    async with session_factory() as db:
        product = await _eligible_product(db, account_key, params)
        await _check_duplicate(db, account_key, product.product_key)
        return product


# UC-46 Đánh giá sản phẩm — Main 2, 4–6; Alternative 1a; E2–E5 (specs/use-cases/review/UC-46-review-product.md)
async def submit_review(session_factory, account_key, params: schemas.ReviewParams, form: schemas.ReviewForm):
    product = None
    try:
        async with session_factory() as db, db.begin():
            product = await _eligible_product(db, account_key, params)
            messages = form.errors()
            if messages:
                raise errors.ReviewFormError(product, messages)
            key = product.product_key
            await catalog.lock_product_for_review(db, key)
            await _check_duplicate(db, account_key, key)
            comment = form.normalized_comment
            await reviews.create_a_review(
                db, account_key, key, product.order_key, int(form.rating), comment if comment.strip() else None,
            )
            count, total = await reviews.read_a_review_rating_totals(db, key)
            score = (Decimal(total) / count).quantize(Decimal("0.1"), ROUND_HALF_UP) if count else Decimal(0)
            await catalog.set_product_review_score(db, key, score)
    except SQLAlchemyError as exc:
        if isinstance(exc, IntegrityError) and getattr(exc.orig.__cause__, "constraint_name", None) == "review_account_product_uq":
            raise errors.ReviewDenied(_DUPLICATE) from exc
        raise errors.ReviewSaveError(product) from exc

    await catalog.invalidate_storefront_caches(products=True, offers_page=True, home_reviews=True)

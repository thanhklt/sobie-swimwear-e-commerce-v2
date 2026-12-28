from decimal import Decimal
from uuid import UUID

from app.modules.catalog.repository import products


async def lock_product_for_review(db, product_key: UUID) -> None:
    await products.read_a_product_by_key(db, product_key, lock=True)


async def set_product_review_score(db, product_key: UUID, score: Decimal) -> None:
    await products.update_a_product_review_score(db, product_key, score)

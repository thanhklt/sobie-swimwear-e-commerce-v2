from fastapi import APIRouter

from . import storefront_reviews

router = APIRouter()
router.include_router(storefront_reviews.router)

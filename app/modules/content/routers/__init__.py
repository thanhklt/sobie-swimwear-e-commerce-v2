"""Gom router của module content cho app.main."""

from fastapi import APIRouter

from . import portal_articles

router = APIRouter()
router.include_router(portal_articles.router)

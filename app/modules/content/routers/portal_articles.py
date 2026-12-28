"""Trang portal quản lý bài viết Góc SOBIE (UC-45)."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Form, Path, Query, Request
from fastapi.responses import HTMLResponse, Response

from app.database.dependencies import SessionFactoryDep
from app.modules.content import schemas
from app.modules.content.errors import ContentError
from app.modules.content.services import articles as article_service

from ._portal import _ArticleRoute, _employee, _error_page, _redirect, _render

router = APIRouter(
    prefix="/portal/content/articles",
    tags=["content"],
    dependencies=[Depends(_employee)],
    route_class=_ArticleRoute,
    default_response_class=HTMLResponse,
)


def _list_url(request: Request, notice: schemas.ArticleNotice) -> str:
    return f"{request.url_for('staff_articles').path}?notice={notice}"


# UC-45 Quản lý bài viết Góc SOBIE — Main 1; E1 (specs/use-cases/content/UC-45-manage-articles.md)
@router.get("", name="staff_articles")
async def staff_articles(
    session_factory: SessionFactoryDep, request: Request, query: Annotated[schemas.ArticleListQuery, Query()],
) -> Response:
    try:
        articles = await article_service.list_articles(session_factory)
    except ContentError as exc:
        return _error_page(request, exc)
    return _render(request, "list", {"articles": articles, "notice": query.notice})


# UC-45 Quản lý bài viết Góc SOBIE — 2d; E1, E4 (specs/use-cases/content/UC-45-manage-articles.md)
@router.post("/order", name="staff_article_order")
async def staff_article_order(
    session_factory: SessionFactoryDep, request: Request, form: Annotated[schemas.ArticleOrderForm, Form()],
) -> Response:
    try:
        await article_service.set_article_order(session_factory, form.article_key)
    except ContentError as exc:
        if exc.status != 409:
            return _error_page(request, exc)
        try:
            articles = await article_service.list_articles(session_factory)
        except ContentError:
            return _error_page(request, exc)
        return _render(request, "list", {"articles": articles, "order_error": exc.message}, exc.status)
    return _redirect(request, _list_url(request, "ordered"))


# UC-45 Quản lý bài viết Góc SOBIE — Main 2; E1 (specs/use-cases/content/UC-45-manage-articles.md)
@router.get("/new", name="staff_article_new")
async def staff_article_new(request: Request) -> Response:
    return _render(request, "form", {"article": None, "title": "", "content": "", "errors": {}})


# UC-45 Quản lý bài viết Góc SOBIE — Main 2–7; E1, E2, E3, E5 (specs/use-cases/content/UC-45-manage-articles.md)
@router.post("/new", name="staff_article_create")
async def staff_article_create(
    session_factory: SessionFactoryDep, request: Request, form: Annotated[schemas.ArticleForm, Form()],
) -> Response:
    try:
        await article_service.create_article(session_factory, form)
    except ContentError as exc:
        return await _failed_form(session_factory, request, form, exc)
    return _redirect(request, _list_url(request, "created"))


# UC-45 Quản lý bài viết Góc SOBIE — 2a; E1 (specs/use-cases/content/UC-45-manage-articles.md)
@router.get("/{article_key}/edit", name="staff_article_edit")
async def staff_article_edit(
    session_factory: SessionFactoryDep, request: Request, path: Annotated[schemas.ArticlePath, Path()],
) -> Response:
    try:
        article = await article_service.get_article(session_factory, path.article_key)
    except ContentError as exc:
        return _error_page(request, exc)
    return _render(request, "form", {
        "article": article, "title": article.article_title, "content": article.article_content, "errors": {},
    })


# UC-45 Quản lý bài viết Góc SOBIE — 2a; E1, E2, E3, E5 (specs/use-cases/content/UC-45-manage-articles.md)
@router.post("/{article_key}/edit", name="staff_article_update")
async def staff_article_update(
    session_factory: SessionFactoryDep, request: Request, path: Annotated[schemas.ArticlePath, Path()],
    form: Annotated[schemas.ArticleForm, Form()],
) -> Response:
    try:
        await article_service.update_article(session_factory, path.article_key, form)
    except ContentError as exc:
        return await _failed_form(session_factory, request, form, exc, path.article_key)
    return _redirect(request, _list_url(request, "updated"))


# UC-45 Quản lý bài viết Góc SOBIE — 2b; E1 (specs/use-cases/content/UC-45-manage-articles.md)
@router.post("/{article_key}/status", name="staff_article_status")
async def staff_article_status(
    session_factory: SessionFactoryDep, request: Request, path: Annotated[schemas.ArticlePath, Path()],
    form: Annotated[schemas.ArticleStatusForm, Form()],
) -> Response:
    try:
        await article_service.set_article_status(session_factory, path.article_key, form.status)
    except ContentError as exc:
        return _error_page(request, exc)
    return _redirect(request, _list_url(request, "visible" if form.status == "VISIBLE" else "hidden"))


# UC-45 Quản lý bài viết Góc SOBIE — 2c; E1 (specs/use-cases/content/UC-45-manage-articles.md)
@router.post("/{article_key}/delete", name="staff_article_delete")
async def staff_article_delete(
    session_factory: SessionFactoryDep, request: Request, path: Annotated[schemas.ArticlePath, Path()],
    form: Annotated[schemas.ArticleDeleteForm, Form()],
) -> Response:
    try:
        await article_service.delete_article(session_factory, path.article_key)
    except ContentError as exc:
        return _error_page(request, exc)
    return _redirect(request, _list_url(request, "deleted"))


async def _failed_form(
    session_factory: SessionFactoryDep, request: Request, form: schemas.ArticleForm, exc: ContentError,
    key: UUID | None = None,
) -> Response:
    """Trả lại form kèm tiêu đề và nội dung vừa nhập."""
    article = None
    if key is not None:
        try:
            article = await article_service.get_article(session_factory, key)
        except ContentError as missing:
            if missing.status == 404:
                return _error_page(request, missing)
    return _render(request, "form", {
        "article": article, "title": form.title, "content": article_service.clean_content(form.content),
        "message": exc.message, "errors": exc.errors,
        "select_images_again": form.cover_image is not None or bool(form.content_image),
    }, exc.status)

"""Phần dùng chung của trang portal trong module content."""

from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import RedirectResponse, Response
from fastapi.routing import APIRoute
from starlette.exceptions import HTTPException

from app.modules.content.errors import ContentError
from app.modules.identity.facade import Role
from app.security.session import require_roles
from app.shared.web.rendering import templates

_HEADERS = {"Cache-Control": "no-store", "Vary": "HX-Request", "Referrer-Policy": "strict-origin"}
_employee = require_roles(Role.EMPLOYEE, login_route="portal_login")


def _render(request: Request, page: str, context: dict[str, Any], status: int = 200) -> Response:
    return templates.TemplateResponse(
        request, f"content/portal/articles/{page}.html", {"active_nav": "articles", **context},
        status_code=status, headers=_HEADERS,
    )


def _error_page(request: Request, exc: ContentError) -> Response:
    return _render(request, "error", {"message": exc.message, "errors": exc.errors}, exc.status)


def _redirect(request: Request, destination: str) -> Response:
    if request.headers.get("HX-Request") == "true":
        return Response(headers={**_HEADERS, "HX-Redirect": destination})
    return RedirectResponse(destination, status_code=303, headers=_HEADERS)


class _ArticleRoute(APIRoute):
    """Trả lỗi đường dẫn và biểu mẫu bằng trang portal thay cho JSON."""

    def get_route_handler(self) -> Callable[[Request], Awaitable[Response]]:
        handler = super().get_route_handler()

        async def respond(request: Request) -> Response:
            try:
                return await handler(request)
            except RequestValidationError as exc:
                if any(error["loc"][0] == "path" for error in exc.errors()):
                    return _error_page(request, ContentError("Không tìm thấy bài viết.", 404))
                return _error_page(request, ContentError("Dữ liệu biểu mẫu không hợp lệ."))
            except HTTPException as exc:
                if exc.status_code != 400:
                    raise
                # FastAPI đọc form trước khi kiểm tra quyền, nên phải kiểm tra quyền rồi mới trả trang lỗi.
                await _employee(request)
                return _error_page(request, ContentError(
                    "Không đọc được biểu mẫu. Hãy bỏ bớt định dạng hoặc ảnh dán kèm trong nội dung rồi lưu lại.",
                ))

        return respond

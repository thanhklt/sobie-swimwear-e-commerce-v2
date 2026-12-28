import logging
from secrets import token_urlsafe
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Form, Query, Request
from fastapi.responses import HTMLResponse, Response

from app.database.dependencies import SessionFactoryDep
from app.shared.web.rendering import templates

from .. import schemas
from ..services import password_resets
from ._web import _NO_STORE, _ORIGIN_FORM_HEADERS, _browser_cookie, _home, _redirect, _set_browser_cookie

router = APIRouter(prefix="/password-resets", tags=["identity:password-resets"])
logger = logging.getLogger(__name__)


def _leave(request: Request, response: Response) -> Response:
    if request.headers.get("HX-Request") == "true":
        return Response(headers=_NO_STORE | {"HX-Redirect": response.headers["location"]})
    return response


async def _run(request: Request, action) -> Response:
    if request.state.auth_session is not None:
        return _leave(request, _home(request))
    browser = _browser_cookie(request) or token_urlsafe(32)
    try:
        result = await action(browser)
    except Exception as exc:
        logger.warning("Password reset request failed (%s)", type(exc).__name__)
        result = schemas.RegistrationResult(
            message="Dịch vụ xác minh tạm thời không khả dụng. Vui lòng thử lại.", status=503
        )
    if result.stage == "reset":
        return _leave(request, _redirect(request.url_for("storefront_login").path + "?password_reset=1"))
    response = templates.TemplateResponse(
        request, "identity/storefront/password_resets/page.html", {"result": result},
        status_code=result.status, headers=_ORIGIN_FORM_HEADERS,
    )
    _set_browser_cookie(response, browser)
    return response


@router.get("/new", response_class=HTMLResponse)
# UC-42 Quên mật khẩu — Main 1, 4, 6; 1a (specs/use-cases/identity/UC-42-reset-forgotten-password.md)
async def password_reset_form(request: Request, options: Annotated[schemas.PasswordResetQuery, Query()]) -> Response:
    return await _run(request, lambda browser: password_resets.get_reset_stage(browser, options.restart == "1"))


@router.post("/new", response_class=HTMLResponse)
# UC-42 Quên mật khẩu — Main 2–4; 3a; E1–E3 (specs/use-cases/identity/UC-42-reset-forgotten-password.md)
async def request_password_reset_otp(
    request: Request, body: Annotated[schemas.EmailForm, Form()],
    session_factory: SessionFactoryDep, tasks: BackgroundTasks,
) -> Response:
    return await _run(request, lambda browser: password_resets.start_password_reset(
        session_factory, browser, body.email, tasks.add_task
    ))


@router.post("/otp", response_class=HTMLResponse)
# UC-42 Quên mật khẩu — Main 5–6; E4–E5 (specs/use-cases/identity/UC-42-reset-forgotten-password.md)
async def verify_password_reset_otp(request: Request, body: Annotated[schemas.OtpForm, Form()]) -> Response:
    return await _run(request, lambda browser: password_resets.verify_reset_otp(browser, body.otp))


@router.post("/otp/resend", response_class=HTMLResponse)
# UC-42 Quên mật khẩu — Main 3–4; 3a, 4a; E2–E3 (specs/use-cases/identity/UC-42-reset-forgotten-password.md)
async def resend_password_reset_otp(
    request: Request, session_factory: SessionFactoryDep, tasks: BackgroundTasks,
) -> Response:
    return await _run(request, lambda browser: password_resets.resend_reset_challenge(
        session_factory, browser, tasks.add_task
    ))


@router.post("/password", response_class=HTMLResponse)
# UC-42 Quên mật khẩu — Main 7–9; 7a; E6–E10 (specs/use-cases/identity/UC-42-reset-forgotten-password.md)
async def save_password_reset(
    request: Request, body: Annotated[schemas.RegistrationPasswordForm, Form()], session_factory: SessionFactoryDep,
) -> Response:
    return await _run(request, lambda browser: password_resets.complete_password_reset(
        session_factory, browser, body.password, body.password_confirmation
    ))

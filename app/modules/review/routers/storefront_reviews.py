from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, Path, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.database.dependencies import SessionFactoryDep
from app.error.exceptions import SessionAccessError
from app.error.handlers import register_validation_page, render_not_found_page
from app.modules.catalog import facade as catalog
from app.modules.identity import facade as identity
from app.modules.review import errors, schemas
from app.modules.review.services import submission
from app.modules.shopping import facade as shopping
from app.shared.web.rendering import templates

_PATH = "/account/orders/{order_code}/products/{product_id}/reviews/new"
_NO_STORE = {"Cache-Control": "no-store"}
_MISSING = "Không tìm thấy sản phẩm trong đơn hàng"
Params = Annotated[schemas.ReviewParams, Path()]
router = APIRouter(tags=["review"], dependencies=[
    Depends(catalog.load_promo_bar), Depends(shopping.load_header_counts), Depends(identity.load_account_summary),
])
for name in ("customer_review_form", "customer_review_create"):
    register_validation_page(name, _MISSING, _MISSING)


@router.get(_PATH, response_class=HTMLResponse, name="customer_review_form")
# UC-46 Đánh giá sản phẩm — Main 1–3; E1–E5 (specs/use-cases/review/UC-46-review-product.md)
async def customer_review_form(request: Request, session_factory: SessionFactoryDep, params: Params):
    return await _review_page(request, session_factory, params)


@router.post(_PATH, response_class=HTMLResponse, name="customer_review_create")
# UC-46 Đánh giá sản phẩm — Main 4–6; Alternative 1a; E1–E5 (specs/use-cases/review/UC-46-review-product.md)
async def customer_review_create(
    request: Request, session_factory: SessionFactoryDep, params: Params, form: Annotated[schemas.ReviewForm, Form()],
):
    return await _review_page(request, session_factory, params, form)


async def _review_page(request, session_factory, params, form=None):
    actor = request.state.auth_session
    order_url = request.url_for("customer_order_detail", order_code=params.order_code).path
    if actor is None:
        login = request.url_for("storefront_login").path
        return RedirectResponse(f"{login}?{urlencode({'return_url': order_url})}", 303, headers=_NO_STORE)
    if actor.role != identity.Role.CUSTOMER:
        raise SessionAccessError(status_code=403)

    messages = {}
    status = 200
    try:
        if form is not None:
            await submission.submit_review(session_factory, actor.account_key, params, form)
            return RedirectResponse(f"{order_url}?reviewed=1", 303, headers=_NO_STORE)
        product = await submission.get_review_product(session_factory, actor.account_key, params)
    except errors.ProductNotFound:
        return await render_not_found_page(request, _MISSING, _MISSING)
    except errors.ReviewDenied as exc:
        return templates.TemplateResponse(
            request, "review/storefront/reviews/error.html", {"message": str(exc), "order_url": order_url},
            status_code=409, headers=_NO_STORE,
        )
    except errors.ReviewFormError as exc:
        product, messages, status = exc.product, exc.messages, 400
    except errors.ReviewSaveError as exc:
        product, status = exc.product, 500
        messages["form"] = "Không lưu được đánh giá. Vui lòng thử lại."
    return templates.TemplateResponse(
        request, "review/storefront/reviews/form.html",
        {"product": product, "order_url": order_url, "form": form or schemas.ReviewForm(), "errors": messages},
        status_code=status, headers=_NO_STORE,
    )

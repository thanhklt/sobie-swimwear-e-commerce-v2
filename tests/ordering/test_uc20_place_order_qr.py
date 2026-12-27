"""Nghiệm thu UC-20 đặt đơn chuyển khoản QR và các tiêu chí dùng chung với UC-19."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from html import unescape
import os
import re
from time import monotonic
from urllib.parse import parse_qs, urlparse
from uuid import uuid4
from zoneinfo import ZoneInfo
from types import SimpleNamespace

import asyncpg
import pytest
from playwright.sync_api import Page, expect, sync_playwright

from app.config.settings import Config
from app.modules.catalog import cache as catalog_cache
from app.modules.ordering import errors as ordering_errors
from app.modules.ordering.services import checkout as checkout_service
from app.modules.ordering.services import customer_orders as customer_orders_service
from app.modules.promotion.repository import campaigns as campaign_repository
from app.modules.promotion.repository import promotions as promotion_repository
from app.modules.shopping import facade as shopping_facade


_SHIPPING = {
    "name": "Khách UC-20",
    "phone": "0901234567",
    "house_number": "20 Đường Kiểm thử",
    "ward": "Phường Bến Thành",
    "city": "Thành phố Hồ Chí Minh",
}
_QUOTE_FIELDS = {"quote_token", "quoted_subtotal", "quoted_discount", "quoted_source"}


@pytest.fixture
def qr_enabled(monkeypatch):
    monkeypatch.setattr(Config, "QR_PAYMENT_ENABLED", True)


@pytest.fixture
def fake_vietqr(monkeypatch):
    monkeypatch.setattr(Config, "VIETQR_BANK_ID", "TESTBANK")
    monkeypatch.setattr(Config, "VIETQR_ACCOUNT_NO", "1234567890")
    monkeypatch.setattr(Config, "VIETQR_ACCOUNT_NAME", "TEST ACCOUNT")


@pytest.fixture
def cleanup_uc20_rows(request, pr25):
    account_keys = set()
    campaign_keys = set()

    def account(key):
        account_keys.add(key)

    def campaign(key):
        campaign_keys.add(key)

    def cleanup():
        for key in account_keys:
            pr25.sql('DELETE FROM ordering."order" WHERE order_account_key = $1', key)
        for key in campaign_keys:
            pr25.sql("DELETE FROM promotion.promotion WHERE promotion_campaign_key = $1", key)
            pr25.sql("DELETE FROM promotion.campaign WHERE campaign_key = $1", key)

    request.addfinalizer(cleanup)
    return SimpleNamespace(account=account, campaign=campaign)


@pytest.fixture
def open_chrome(browser_type_launch_args):
    @contextmanager
    def open_page():
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(**(browser_type_launch_args | {"channel": "chrome"}))
            try:
                yield browser.new_context().new_page()
            finally:
                browser.close()

    return open_page


def _beside_browser(call, *args):
    """Playwright sync giữ event loop của luồng chính, nên lệnh asyncio của fixture chạy ở luồng khác."""
    with ThreadPoolExecutor(1) as pool:
        return pool.submit(call, *args).result()


def _assert_no_more_polls(page: Page, requests: list, expected: int):
    page.clock.fast_forward(15_000)
    page.wait_for_timeout(200)
    assert len(requests) == expected


def _freeze_clock(page: Page):
    """Dừng đồng hồ của trang để số lần hỏi chỉ phụ thuộc vào lệnh tua, không phụ thuộc tốc độ máy."""
    page.wait_for_load_state("networkidle")  # Request lúc tải trang có gia hạn phiên, phải xong trước.
    page.clock.pause_at(datetime.fromtimestamp(page.evaluate("Date.now()") / 1000 + 0.5, UTC))


def _add_cart(pr25, account, *items):
    for variant_key, quantity in items:
        pr25.sql(
            """
            INSERT INTO shopping.cart_item (
                cart_item_cart_key, cart_item_variant_key, cart_item_quantity
            )
            SELECT cart_key, $2, $3 FROM shopping.cart WHERE cart_account_key = $1
            """,
            account.key,
            variant_key,
            quantity,
        )


def _quote_fields(response, *, expected_status=200):
    assert response.status_code == expected_status, response.text
    values = dict(re.findall(
        r'name="(quote_token|quoted_subtotal|quoted_discount|quoted_source)" value="([^"]*)"', response.text,
    ))
    assert set(values) == _QUOTE_FIELDS
    assert values["quote_token"]
    return values


def _place_qr(client, pr25, *, voucher_code=None):
    path = "/checkout" if not voucher_code else f"/checkout?voucher={voucher_code}"
    quote = _quote_fields(client.get(path))
    response = client.post(
        "/checkout/qr",
        headers=pr25.origin,
        data=_SHIPPING | quote | {"voucher_code": voucher_code or ""},
    )
    return response, quote


def _new_campaign(pr25, cleanup, *, name=None, budget=1_000_000):
    campaign_name = name or f"UC-20 {uuid4().hex[:12]}"

    async def create():
        async with pr25.sessions() as db:
            async with db.begin():
                return await campaign_repository.create_a_campaign(db, {
                    "campaign_name": campaign_name,
                    "campaign_description": "Dữ liệu kiểm thử UC-20",
                    "budget_amount": budget,
                    "start_date": datetime.now(UTC) - timedelta(days=1),
                    "end_date": datetime.now(UTC) + timedelta(days=2),
                })

    created = asyncio.run(create())
    cleanup.campaign(created["campaign_key"])
    return created


def _new_promotion(pr25, campaign, kind, *, percentage, quantity=20, threshold=0, code=None, product_key=None):
    data = {
        "campaign_key": campaign["campaign_key"],
        "promotion_type": kind,
        "discount_percentage": Decimal(str(percentage)),
        "quantity": quantity if kind != "PRODUCT" else None,
    }
    if kind == "PRODUCT":
        data["product_key"] = product_key
    else:
        data["threshold_price"] = threshold
    if kind == "CODE":
        data["code"] = code or f"U20{uuid4().hex[:8].upper()}"

    async def create():
        async with pr25.sessions() as db:
            async with db.begin():
                return await promotion_repository.create_a_promotion(db, data)

    return asyncio.run(create())


def _browser_cookie(pr25, account, origin):
    client = pr25.client(account)
    return {
        "name": "storefront_session",
        "value": client.cookies["storefront_session"],
        "url": origin,
        "httpOnly": True,
        "sameSite": "Lax",
    }


def _create_pending_qr_order(pr25, cleanup, account, variant_key):
    cleanup.account(account.key)
    _add_cart(pr25, account, (variant_key, 1))
    shopper = pr25.client(account)
    response, _quote = _place_qr(shopper, pr25)
    return _order_code(response), shopper.cookies["storefront_session"]


def _open_order_page(page: Page, origin: str, code: str, token: str, *, placed=False):
    page.context.add_cookies([{
        "name": "storefront_session", "value": token, "url": origin,
        "httpOnly": True, "sameSite": "Lax",
    }])
    path = f"/account/orders/{code}/placed" if placed else f"/account/orders/{code}"
    response = page.goto(origin + path, wait_until="domcontentloaded")
    assert response is not None and response.status == 200
    expect(page.locator("#order-payment-qr")).to_be_visible()


def _status_request_recorder(page: Page, code: str):
    requests = []
    suffix = f"/account/orders/{code}/payment-status"
    page.on("request", lambda request: requests.append(request.url) if request.url.endswith(suffix) else None)
    return requests


def _block_vietqr(page: Page):
    page.route("https://img.vietqr.io/**", lambda route: route.abort())


def _poll_once(page: Page, code: str):
    suffix = f"/account/orders/{code}/payment-status"
    # Bắt theo request để không nhầm với phản hồi của lần hỏi trước.
    with page.expect_request(lambda request: request.url.endswith(suffix), timeout=5000) as pending:
        page.clock.fast_forward(5000)
    return pending.value.response()


def _order_code(response):
    assert response.status_code == 303, response.text
    match = re.search(r"/account/orders/([0-9A-HJKMNP-TV-Z]{8})", response.headers["location"])
    assert match is not None
    return match.group(1)


# UC-20 AC-1: Đặt hàng QR thành công
def test_uc20_ac1_qr_order_commits_pending_payment_stock_and_history(pr25, cleanup_uc20_rows, qr_enabled):
    product = pr25.product(variants=(("M", 300_000, 5),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    _add_cart(pr25, account, (product.sizes["M"], 1))
    shopper = pr25.client(account)

    response, _quote = _place_qr(shopper, pr25)

    code = _order_code(response)
    order = pr25.sql(
        'SELECT order_status, order_payment_status, order_created_date, payment_name '
        'FROM ordering."order" JOIN ordering.payment ON payment_key = order_payment_key '
        'WHERE order_code = $1 AND order_account_key = $2',
        code,
        account.key,
    )[0]
    assert (order["order_status"], order["order_payment_status"], order["payment_name"]) == (
        "PENDING", "UNPAID", "QR",
    )
    displayed = asyncio.run(customer_orders_service.get_customer_order(pr25.sessions, account.key, code))
    deadline = order["order_created_date"] + timedelta(hours=24)
    assert displayed["payment_deadline"] == deadline.astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%d/%m/%Y %H:%M")
    assert pr25.sql("SELECT variant_quantity FROM catalog.variant WHERE variant_key = $1", product.sizes["M"])[0][0] == 4
    assert pr25.sql(
        "SELECT order_status_history_to_value FROM ordering.order_status_history "
        "JOIN ordering.\"order\" ON order_key = order_status_history_order_key WHERE order_code = $1",
        code,
    ) == [("PENDING",)]
    assert pr25.sql(
        "SELECT 1 FROM shopping.cart_item JOIN shopping.cart ON cart_key = cart_item_cart_key "
        "WHERE cart_account_key = $1 AND cart_item_variant_key = $2",
        account.key,
        product.sizes["M"],
    ) == []


# UC-20 AC-2: Nội dung mã QR
def test_uc20_ac2_qr_url_has_exact_total_and_transfer_content(
    pr25, cleanup_uc20_rows, qr_enabled, fake_vietqr,
):
    product = pr25.product(variants=(("M", 500_000, 4),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    campaign = _new_campaign(pr25, cleanup_uc20_rows)
    voucher = _new_promotion(pr25, campaign, "CODE", percentage=10, code=f"U20{uuid4().hex[:8].upper()}")
    code = pr25.sql(
        "SELECT code_promotion_code FROM promotion.code_promotion WHERE promotion_key = $1", voucher["promotion_key"],
    )[0][0]
    _add_cart(pr25, account, (product.sizes["M"], 1))
    shopper = pr25.client(account)
    response, _quote = _place_qr(shopper, pr25, voucher_code=code)
    order_code = _order_code(response)

    detail = shopper.get(f"/account/orders/{order_code}")

    assert detail.status_code == 200
    image_match = re.search(r'<img src="([^"]+)" alt="Mã VietQR thanh toán đơn ([^"]+)"', detail.text)
    assert image_match is not None
    assert image_match.group(2) == order_code
    image_url = urlparse(unescape(image_match.group(1)))
    assert image_url.netloc == "img.vietqr.io"
    assert image_url.path == "/image/TESTBANK-1234567890-compact2.png"
    assert parse_qs(image_url.query) == {
        "amount": ["462000"], "addInfo": [f"SOBIE{order_code}"], "accountName": ["TEST ACCOUNT"],
    }
    assert "462.000₫" in detail.text
    assert "1234567890" in detail.text
    assert "SOBIE" + order_code in detail.text
    assert "Hạn thanh toán" in detail.text
    assert pr25.sql(
        'SELECT order_discount_amount, order_shipping_fee, order_total_price FROM ordering."order" WHERE order_code=$1',
        order_code,
    ) == [(Decimal(50_000), Decimal(12_000), Decimal(462_000))]


# UC-20 AC-3: Mã đơn đúng định dạng và không trùng
def test_uc20_ac3_duplicate_generated_code_retries_with_crockford_code(
    pr25, cleanup_uc20_rows, monkeypatch, qr_enabled,
):
    products = [pr25.product(variants=(("M", 100_000, 4),)) for _ in range(2)]
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    _add_cart(pr25, account, (products[0].sizes["M"], 1))
    shopper = pr25.client(account)
    generated = iter(("0123ABCD", "0123ABCD", "1AB23CD4"))
    monkeypatch.setattr(checkout_service, "_new_order_code", lambda: next(generated))

    first, _ = _place_qr(shopper, pr25)
    _order_code(first)
    _add_cart(pr25, account, (products[1].sizes["M"], 1))
    second, _ = _place_qr(shopper, pr25)

    assert _order_code(second) == "1AB23CD4"
    assert pr25.sql('SELECT order_code FROM ordering."order" WHERE order_account_key=$1 ORDER BY order_code', account.key) == [
        ("0123ABCD",), ("1AB23CD4",),
    ]


# UC-20 AC-4: Xem lại mã QR
def test_uc20_ac4_pending_order_detail_shows_qr_and_deadline(pr25, cleanup_uc20_rows, qr_enabled, fake_vietqr):
    product = pr25.product(variants=(("M", 300_000, 4),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    _add_cart(pr25, account, (product.sizes["M"], 1))
    shopper = pr25.client(account)
    response, _ = _place_qr(shopper, pr25)
    code = _order_code(response)

    detail = shopper.get(f"/account/orders/{code}")

    assert detail.status_code == 200
    assert detail.headers["cache-control"] == "no-store"
    assert f"Mã VietQR thanh toán đơn {code}" in detail.text
    assert "Hạn thanh toán" in detail.text
    assert f"SOBIE{code}" in detail.text
    assert "Chờ thanh toán" in detail.text


# UC-20 AC-5: Không hiện QR khi đơn đã thanh toán
def test_uc20_ac5_paid_order_detail_hides_qr(pr25, cleanup_uc20_rows, qr_enabled):
    product = pr25.product(variants=(("M", 300_000, 4),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    _add_cart(pr25, account, (product.sizes["M"], 1))
    shopper = pr25.client(account)
    response, _ = _place_qr(shopper, pr25)
    code = _order_code(response)
    pr25.sql('UPDATE ordering."order" SET order_payment_status = \'PAID\' WHERE order_code = $1', code)

    detail = shopper.get(f"/account/orders/{code}")

    assert detail.status_code == 200
    assert "Mã VietQR thanh toán đơn" not in detail.text
    assert "Đã thanh toán" in detail.text
    assert "SOBIE" + code not in detail.text


# UC-20 AC-6: Hết hàng lúc xác nhận
def test_uc20_ac6_stock_shortage_keeps_cart_and_creates_no_qr_order(pr25, cleanup_uc20_rows, qr_enabled):
    product = pr25.product(variants=(("M", 300_000, 2),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    campaign = _new_campaign(pr25, cleanup_uc20_rows)
    code = f"U20{uuid4().hex[:8].upper()}"
    voucher = _new_promotion(pr25, campaign, "CODE", percentage=10, code=code)
    _add_cart(pr25, account, (product.sizes["M"], 2))
    shopper = pr25.client(account)
    quote = _quote_fields(shopper.get(f"/checkout?voucher={code}"))
    pr25.sql("UPDATE catalog.variant SET variant_quantity = 1 WHERE variant_key = $1", product.sizes["M"])

    rejected = shopper.post("/checkout/qr", headers=pr25.origin, data=_SHIPPING | quote | {"voucher_code": code})

    assert rejected.status_code == 409
    assert "Chỉ còn 1" in rejected.text
    assert pr25.sql('SELECT 1 FROM ordering."order" WHERE order_account_key=$1', account.key) == []
    assert pr25.sql("SELECT variant_quantity FROM catalog.variant WHERE variant_key=$1", product.sizes["M"]) == [(1,)]
    assert pr25.sql(
        "SELECT cart_item_quantity FROM shopping.cart_item JOIN shopping.cart ON cart_key=cart_item_cart_key "
        "WHERE cart_account_key=$1 AND cart_item_variant_key=$2", account.key, product.sizes["M"],
    ) == [(2,)]
    assert pr25.sql(
        "SELECT promotion_used_amount FROM promotion.promotion WHERE promotion_key=$1", voucher["promotion_key"],
    ) == [(0,)]
    assert pr25.sql(
        "SELECT campaign_used_amount FROM promotion.campaign WHERE campaign_key=$1", campaign["campaign_key"],
    ) == [(Decimal(0),)]


# UC-20 AC-7: Đơn QR chỉ gắn 1 khuyến mãi, tiền giảm theo phần trăm
def test_uc20_ac7_voucher_beats_order_promotion_and_qr_total_is_exact(
    pr25, cleanup_uc20_rows, qr_enabled, fake_vietqr,
):
    product = pr25.product(variants=(("M", 400_000, 4),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    campaign = _new_campaign(pr25, cleanup_uc20_rows)
    order_promotion = _new_promotion(pr25, campaign, "ORDER", percentage=5)
    voucher = _new_promotion(pr25, campaign, "CODE", percentage=10, code=f"U20{uuid4().hex[:8].upper()}")
    code = pr25.sql(
        "SELECT code_promotion_code FROM promotion.code_promotion WHERE promotion_key=$1", voucher["promotion_key"],
    )[0][0]
    _add_cart(pr25, account, (product.sizes["M"], 1))
    shopper = pr25.client(account)

    placed, _quote = _place_qr(shopper, pr25, voucher_code=code)
    order_code = _order_code(placed)
    row = pr25.sql(
        'SELECT order_order_promotion_key, order_code_promotion_key, order_discount_amount, order_total_price '
        'FROM ordering."order" WHERE order_code=$1', order_code,
    )[0]

    assert row == (None, voucher["promotion_key"], Decimal(40_000), Decimal(372_000))
    assert "amount=372000&" in unescape(shopper.get(f"/account/orders/{order_code}").text)
    assert pr25.sql(
        "SELECT promotion_used_amount FROM promotion.promotion WHERE promotion_key=$1", voucher["promotion_key"],
    ) == [(1,)]
    assert pr25.sql(
        "SELECT promotion_used_amount FROM promotion.promotion WHERE promotion_key=$1", order_promotion["promotion_key"],
    ) == [(0,)]


# UC-20 AC-8: Kiểm tra lại giá và khuyến mãi
def test_uc20_ac8_line_price_changes_with_same_subtotal_require_qr_reconfirmation(
    pr25, cleanup_uc20_rows, qr_enabled,
):
    first = pr25.product(variants=(("M", 300_000, 4),))
    second = pr25.product(variants=(("L", 200_000, 4),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    _add_cart(pr25, account, (first.sizes["M"], 1), (second.sizes["L"], 1))
    shopper = pr25.client(account)
    old = _quote_fields(shopper.get("/checkout"))
    pr25.sql("UPDATE catalog.variant SET variant_sell_price = variant_sell_price + 20_000 WHERE variant_key=$1", first.sizes["M"])
    pr25.sql("UPDATE catalog.variant SET variant_sell_price = variant_sell_price - 20_000 WHERE variant_key=$1", second.sizes["L"])

    rejected = shopper.post("/checkout/qr", headers=pr25.origin, data=_SHIPPING | old)

    fresh = _quote_fields(rejected, expected_status=409)
    assert rejected.status_code == 409
    assert "xác nhận lại tổng thanh toán" in rejected.text
    assert fresh["quoted_subtotal"] == old["quoted_subtotal"] == "500000"
    assert fresh["quote_token"] != old["quote_token"]
    assert pr25.sql('SELECT 1 FROM ordering."order" WHERE order_account_key=$1', account.key) == []
    assert pr25.sql(
        "SELECT variant_quantity FROM catalog.variant WHERE variant_key IN ($1, $2) ORDER BY variant_key",
        first.sizes["M"], second.sizes["L"],
    ) == [(4,), (4,)]


# UC-20 AC-8: Kiểm tra lại giá và khuyến mãi
@pytest.mark.parametrize("change", [
    "UPDATE promotion.code_promotion SET code_promotion_discount_percentage=5 WHERE promotion_key=$1",
    "UPDATE promotion.code_promotion SET code_promotion_thresh_price=500000 WHERE promotion_key=$1",
], ids=["discount", "condition"])
def test_uc20_ac8_changed_voucher_requires_qr_reconfirmation(pr25, cleanup_uc20_rows, qr_enabled, change):
    product = pr25.product(variants=(("M", 400_000, 4),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    campaign = _new_campaign(pr25, cleanup_uc20_rows)
    code = f"U20{uuid4().hex[:8].upper()}"
    voucher = _new_promotion(pr25, campaign, "CODE", percentage=10, code=code)
    _add_cart(pr25, account, (product.sizes["M"], 1))
    shopper = pr25.client(account)
    old = _quote_fields(shopper.get(f"/checkout?voucher={code}"))
    assert old["quoted_discount"] == "40000"
    pr25.sql(change, voucher["promotion_key"])

    rejected = shopper.post("/checkout/qr", headers=pr25.origin, data=_SHIPPING | old | {"voucher_code": code})

    fresh = _quote_fields(rejected, expected_status=409)
    assert fresh["quoted_discount"] != old["quoted_discount"]
    assert fresh["quote_token"] != old["quote_token"]
    assert pr25.sql('SELECT 1 FROM ordering."order" WHERE order_account_key=$1', account.key) == []
    assert pr25.sql("SELECT variant_quantity FROM catalog.variant WHERE variant_key=$1", product.sizes["M"]) == [(4,)]
    assert pr25.sql(
        "SELECT promotion_used_amount FROM promotion.promotion WHERE promotion_key=$1", voucher["promotion_key"],
    ) == [(0,)]


# UC-20 AC-9: Không hiện QR khi đơn đã hủy nhưng còn hạn
def test_uc20_ac9_cancelled_unpaid_order_shows_cancelled_note_without_qr(
    pr25, cleanup_uc20_rows, qr_enabled,
):
    product = pr25.product(variants=(("M", 300_000, 4),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    _add_cart(pr25, account, (product.sizes["M"], 1))
    shopper = pr25.client(account)
    response, _ = _place_qr(shopper, pr25)
    code = _order_code(response)
    pr25.sql('UPDATE ordering."order" SET order_status = \'CANCELLED\' WHERE order_code = $1', code)

    detail = shopper.get(f"/account/orders/{code}")

    assert detail.status_code == 200
    assert "Mã VietQR thanh toán đơn" not in detail.text
    assert detail.text.count("Đơn hàng đã hủy.") == 1
    assert "Chờ xác nhận chuyển khoản." not in detail.text


# UC-20 AC-10: Lượt giảm nhưng khuyến mãi vẫn hợp lệ
def test_uc20_ac10_usage_drop_does_not_change_qr_quote(pr25, cleanup_uc20_rows, qr_enabled):
    product = pr25.product(variants=(("M", 400_000, 4),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    campaign = _new_campaign(pr25, cleanup_uc20_rows)
    voucher = _new_promotion(pr25, campaign, "CODE", percentage=10, quantity=10, code=f"U20{uuid4().hex[:8].upper()}")
    code = pr25.sql(
        "SELECT code_promotion_code FROM promotion.code_promotion WHERE promotion_key=$1", voucher["promotion_key"],
    )[0][0]
    _add_cart(pr25, account, (product.sizes["M"], 1))
    shopper = pr25.client(account)
    quote = _quote_fields(shopper.get(f"/checkout?voucher={code}"))
    pr25.sql("UPDATE promotion.promotion SET promotion_used_amount=1 WHERE promotion_key=$1", voucher["promotion_key"])

    placed = shopper.post("/checkout/qr", headers=pr25.origin, data=_SHIPPING | quote | {"voucher_code": code})

    order_code = _order_code(placed)
    assert pr25.sql(
        'SELECT order_discount_amount, order_total_price FROM ordering."order" WHERE order_code=$1', order_code,
    ) == [(Decimal(40_000), Decimal(372_000))]
    assert pr25.sql(
        "SELECT promotion_used_amount FROM promotion.promotion WHERE promotion_key=$1", voucher["promotion_key"],
    ) == [(2,)]


# UC-20 AC-11: Chặn đặt QR khi size không có giá hợp lệ
def test_uc20_ac11_missing_current_size_price_rejects_stale_qr_quote(pr25, cleanup_uc20_rows, qr_enabled):
    product = pr25.product(variants=(("M", 300_000, 4),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    _add_cart(pr25, account, (product.sizes["M"], 1))
    shopper = pr25.client(account)
    quote = _quote_fields(shopper.get("/checkout"))
    pr25.sql("UPDATE catalog.variant SET variant_sell_price = NULL WHERE variant_key=$1", product.sizes["M"])

    rejected = shopper.post("/checkout/qr", headers=pr25.origin, data=_SHIPPING | quote)

    assert rejected.status_code == 409
    assert "không còn bán" in rejected.text or "không còn được bán" in rejected.text
    assert pr25.sql('SELECT 1 FROM ordering."order" WHERE order_account_key=$1', account.key) == []
    assert pr25.sql("SELECT variant_quantity FROM catalog.variant WHERE variant_key=$1", product.sizes["M"]) == [(4,)]
    assert pr25.sql(
        "SELECT cart_item_quantity FROM shopping.cart_item JOIN shopping.cart ON cart_key=cart_item_cart_key "
        "WHERE cart_account_key=$1 AND cart_item_variant_key=$2", account.key, product.sizes["M"],
    ) == [(1,)]


# UC-20 AC-12: Đọc lại trạng thái sau khi chờ khóa sản phẩm cha
def test_uc20_ac12_waits_for_real_product_row_lock_then_reads_inactive_status(
    pr25, cleanup_uc20_rows, qr_enabled,
):
    product = pr25.product(variants=(("M", 300_000, 4),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    _add_cart(pr25, account, (product.sizes["M"], 1))
    shopper = pr25.client(account)
    quote = _quote_fields(shopper.get("/checkout"))

    async def place_after_lock_waits():
        lock_connection = await asyncpg.connect(
            os.environ["UC01_TEST_DATABASE_URL"],
        )
        # Trong transaction, pg_stat_activity chỉ được đọc một lần, nên cần kết nối riêng để quan sát.
        observer = await asyncpg.connect(os.environ["UC01_TEST_DATABASE_URL"])
        task = None
        try:
            await lock_connection.execute("BEGIN")
            await lock_connection.execute(
                "UPDATE catalog.product SET product_status='INACTIVE' WHERE product_key=$1", product.key,
            )
            task = asyncio.create_task(checkout_service.place_qr_order(
                pr25.sessions,
                account_key=account.key,
                shipping=_SHIPPING,
                previous_quote={
                    "subtotal": int(quote["quoted_subtotal"]),
                    "selected_discount": int(quote["quoted_discount"]),
                    "selected_source": quote["quoted_source"],
                    "quote_token": quote["quote_token"],
                },
            ))
            deadline = monotonic() + 10
            waiting = False
            while monotonic() < deadline:
                waiting = await observer.fetchval(
                    "SELECT EXISTS (SELECT 1 FROM pg_stat_activity WHERE $1 = ANY(pg_blocking_pids(pid)))",
                    lock_connection.get_server_pid(),
                )
                if waiting:
                    break
                await asyncio.sleep(0.01)
            assert waiting, "Checkout did not wait for the held product row lock."
            await lock_connection.execute("COMMIT")
            with pytest.raises(ordering_errors.InsufficientStockError, match="không còn được bán"):
                await task
        finally:
            await observer.close()
            await lock_connection.close()
            if task is not None and not task.done():
                task.cancel()

    asyncio.run(place_after_lock_waits())
    assert pr25.sql('SELECT 1 FROM ordering."order" WHERE order_account_key=$1', account.key) == []
    assert pr25.sql("SELECT variant_quantity FROM catalog.variant WHERE variant_key=$1", product.sizes["M"]) == [(4,)]
    assert pr25.sql(
        "SELECT cart_item_quantity FROM shopping.cart_item JOIN shopping.cart ON cart_key=cart_item_cart_key "
        "WHERE cart_account_key=$1 AND cart_item_variant_key=$2", account.key, product.sizes["M"],
    ) == [(1,)]


# UC-20 AC-13: Chặn đặt QR từ báo giá cũ khi sản phẩm cha ngừng bán
def test_uc20_ac13_inactive_product_rejects_old_quote_for_all_sizes(pr25, cleanup_uc20_rows, qr_enabled):
    product = pr25.product(variants=(("M", 300_000, 4), ("L", 320_000, 3)))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    _add_cart(pr25, account, (product.sizes["M"], 1), (product.sizes["L"], 1))
    shopper = pr25.client(account)
    quote = _quote_fields(shopper.get("/checkout"))
    pr25.sql("UPDATE catalog.product SET product_status='INACTIVE' WHERE product_key=$1", product.key)

    rejected = shopper.post("/checkout/qr", headers=pr25.origin, data=_SHIPPING | quote)

    assert rejected.status_code == 409
    assert "không còn được bán" in rejected.text
    assert pr25.sql('SELECT 1 FROM ordering."order" WHERE order_account_key=$1', account.key) == []
    assert dict(pr25.sql(
        "SELECT variant_key, variant_quantity FROM catalog.variant WHERE variant_product_key=$1", product.key,
    )) == {product.sizes["M"]: 4, product.sizes["L"]: 3}
    assert pr25.sql(
        "SELECT cart_item_quantity FROM shopping.cart_item JOIN shopping.cart ON cart_key=cart_item_cart_key "
        "WHERE cart_account_key=$1 ORDER BY cart_item_variant_key", account.key,
    ) == [(1,), (1,)]


# UC-20 AC-14: Tự cập nhật khi tiền về
def test_uc20_ac14_paid_status_refreshes_placed_and_detail_pages(
    pr25, cleanup_uc20_rows, qr_enabled, fake_vietqr, live_server, open_chrome,
):
    product = pr25.product(variants=(("M", 300_000, 4),))
    account = pr25.customer()
    code, token = _create_pending_qr_order(pr25, cleanup_uc20_rows, account, product.sizes["M"])

    with open_chrome() as placed_page:
        # Đồng hồ giả thuộc về context, nên một lần tua áp dụng cho cả hai trang.
        detail_page = placed_page.context.new_page()
        placed_page.clock.install()
        pages = (placed_page, detail_page)
        for page in pages:
            _block_vietqr(page)
            _open_order_page(page, live_server, code, token, placed=page is placed_page)
        for page in pages:
            page.wait_for_load_state("networkidle")
        _freeze_clock(placed_page)
        requests = [_status_request_recorder(page, code) for page in pages]
        for page in pages:
            expect(page.locator("#order-payment-qr img")).to_have_count(1)

        suffix = f"/account/orders/{code}/payment-status"

        def poll_both():
            with detail_page.expect_request(lambda item: item.url.endswith(suffix), timeout=5000) as detail_request:
                placed_response = _poll_once(placed_page, code)
            return placed_response, detail_request.value.response()

        for response in poll_both():
            assert response.status == 204
            assert "hx-refresh" not in response.headers
        _beside_browser(
            pr25.sql, 'UPDATE ordering."order" SET order_payment_status=\'PAID\' WHERE order_code=$1', code,
        )
        for response in poll_both():
            assert response.status == 204
            assert response.headers.get("hx-refresh") == "true"

        for page, seen in zip(pages, requests):
            expect(page.get_by_role("heading", name="Đã thanh toán", exact=True)).to_be_visible()
            expect(page.locator("#order-payment-qr img")).to_have_count(0)
            _assert_no_more_polls(page, seen, 2)


# UC-20 AC-15: Ngừng hỏi trạng thái
@pytest.mark.parametrize("transition", ["paid", "cancelled", "expired"])
def test_uc20_ac15_terminal_payment_state_stops_status_requests(
    pr25, cleanup_uc20_rows, qr_enabled, live_server, open_chrome, transition,
):
    product = pr25.product(variants=(("M", 300_000, 4),))
    account = pr25.customer()
    code, token = _create_pending_qr_order(pr25, cleanup_uc20_rows, account, product.sizes["M"])

    with open_chrome() as page:
        page.clock.install()
        _block_vietqr(page)
        _open_order_page(page, live_server, code, token)
        requests = _status_request_recorder(page, code)
        _freeze_clock(page)
        requests.clear()
        change = {
            "paid": "order_payment_status='PAID'",
            "cancelled": "order_status='CANCELLED'",
            "expired": "order_created_date=now() - interval '25 hours'",
        }[transition]
        _beside_browser(pr25.sql, f'UPDATE ordering."order" SET {change} WHERE order_code=$1', code)
        response = _poll_once(page, code)

        assert response.status == 204
        assert response.headers.get("hx-refresh") == "true"
        expect(page.locator("#order-payment-qr[hx-get]")).to_have_count(0)
        expect(page.locator("#order-payment-qr img")).to_have_count(0)
        if transition == "paid":
            expect(page.get_by_role("heading", name="Đã thanh toán", exact=True)).to_be_visible()
        elif transition == "cancelled":
            expect(page.get_by_text("Đơn hàng đã hủy.", exact=True)).to_be_visible()
        else:
            expect(page.get_by_text("Đơn hàng đã hết hạn thanh toán.", exact=True)).to_be_visible()
        _assert_no_more_polls(page, requests, 1)


# UC-20 AC-16: Trừ ưu đãi và xóa dòng giỏ ngay khi tạo đơn
def test_uc20_ac16_consumes_selected_voucher_and_both_campaign_budgets(
    pr25, cleanup_uc20_rows, qr_enabled,
):
    product = pr25.product(variants=(("M", 320_000, 5),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    product_campaign = _new_campaign(pr25, cleanup_uc20_rows, budget=100_000)
    voucher_campaign = _new_campaign(pr25, cleanup_uc20_rows, budget=100_000)
    _new_promotion(pr25, product_campaign, "PRODUCT", percentage="6.25", product_key=product.key)
    voucher = _new_promotion(
        pr25, voucher_campaign, "CODE", percentage=10, code=f"U20{uuid4().hex[:8].upper()}",
    )
    code = pr25.sql(
        "SELECT code_promotion_code FROM promotion.code_promotion WHERE promotion_key=$1", voucher["promotion_key"],
    )[0][0]
    _add_cart(pr25, account, (product.sizes["M"], 1))
    shopper = pr25.client(account)

    response, _quote = _place_qr(shopper, pr25, voucher_code=code)
    order_code = _order_code(response)

    assert pr25.sql(
        "SELECT campaign_used_amount FROM promotion.campaign WHERE campaign_key=$1", product_campaign["campaign_key"],
    ) == [(Decimal(20_000),)]
    assert pr25.sql(
        "SELECT campaign_used_amount FROM promotion.campaign WHERE campaign_key=$1", voucher_campaign["campaign_key"],
    ) == [(Decimal(30_000),)]
    assert pr25.sql(
        "SELECT promotion_used_amount FROM promotion.promotion WHERE promotion_key=$1", voucher["promotion_key"],
    ) == [(1,)]
    assert pr25.sql(
        "SELECT 1 FROM shopping.cart_item JOIN shopping.cart ON cart_key=cart_item_cart_key "
        "WHERE cart_account_key=$1 AND cart_item_variant_key=$2", account.key, product.sizes["M"],
    ) == []
    assert pr25.sql(
        'SELECT order_discount_amount, order_total_price FROM ordering."order" WHERE order_code=$1', order_code,
    ) == [(Decimal(30_000), Decimal(282_000))]


# UC-20 AC-17: Hết hạn đúng 24 giờ
def test_uc20_ac17_deadline_trigger_hides_qr_at_exact_24_hour_boundary(
    pr25, cleanup_uc20_rows, qr_enabled, live_server, open_chrome,
):
    product = pr25.product(variants=(("M", 300_000, 4),))
    account = pr25.customer()
    code, token = _create_pending_qr_order(pr25, cleanup_uc20_rows, account, product.sizes["M"])
    set_age = 'UPDATE ordering."order" SET order_created_date=now() - $2::interval WHERE order_code=$1'
    pr25.sql(set_age, code, timedelta(hours=23, minutes=59))

    with open_chrome() as page:
        page.clock.install()
        _block_vietqr(page)
        _open_order_page(page, live_server, code, token)

        # Còn 3 giây thì chỉ hẹn giờ hết hạn chạy trước lần hỏi 5 giây đầu tiên.
        _beside_browser(pr25.sql, set_age, code, timedelta(hours=23, minutes=59, seconds=57))
        requests = _status_request_recorder(page, code)
        _open_order_page(page, live_server, code, token)
        trigger = page.locator("#order-payment-qr").get_attribute("hx-trigger")
        remaining_ms = int(re.fullmatch(r"every 5s, load delay:(\d+)ms", trigger).group(1))
        assert 0 < remaining_ms <= 3_000
        assert requests == []
        _beside_browser(pr25.sql, set_age, code, timedelta(hours=24))
        suffix = f"/account/orders/{code}/payment-status"
        with page.expect_response(lambda item: item.url.endswith(suffix), timeout=5000) as pending:
            page.clock.fast_forward(remaining_ms)

        assert pending.value.headers.get("hx-refresh") == "true"
        expect(page.locator("#order-payment-qr")).to_have_count(0)
        expect(page.get_by_text("Đơn hàng đã hết hạn thanh toán.", exact=True)).to_be_visible()
        _assert_no_more_polls(page, requests, 1)

    created = datetime(2026, 11, 20, 3, 0, tzinfo=UTC)
    order = {
        "payment_name": "QR", "order_status": "PENDING", "order_payment_status": "UNPAID", "order_created_date": created,
    }
    deadline = created + timedelta(hours=24)
    assert customer_orders_service._is_awaiting_qr_payment(order, deadline - timedelta(microseconds=1))
    assert not customer_orders_service._is_awaiting_qr_payment(order, deadline)


# UC-20 AC-18: Lỗi tải ảnh VietQR
def test_uc20_ac18_vietqr_image_failure_keeps_manual_transfer_details(
    pr25, cleanup_uc20_rows, qr_enabled, fake_vietqr, live_server, open_chrome,
):
    product = pr25.product(variants=(("M", 300_000, 4),))
    account = pr25.customer()
    code, token = _create_pending_qr_order(pr25, cleanup_uc20_rows, account, product.sizes["M"])
    failed_images = []

    with open_chrome() as page:
        page.clock.install()
        def fail_vietqr(route):
            failed_images.append(route.request.url)
            route.abort()

        page.route("https://img.vietqr.io/**", fail_vietqr)
        _open_order_page(page, live_server, code, token)
        image = page.get_by_alt_text(f"Mã VietQR thanh toán đơn {code}")
        expect(image).to_be_attached()
        page.wait_for_function(
            "() => { const img = document.querySelector('#order-payment-qr img');"
            " return img.complete && img.naturalWidth === 0; }",
        )

        assert len(failed_images) == 1
        qr_card = page.locator("#order-payment-qr")
        expect(qr_card.get_by_text("312.000₫", exact=True)).to_be_visible()
        expect(qr_card.get_by_text(f"SOBIE{code}", exact=True)).to_be_visible()
        expect(qr_card.get_by_text("1234567890", exact=True)).to_be_visible()
    assert pr25.sql(
        'SELECT order_status, order_payment_status FROM ordering."order" WHERE order_code=$1', code,
    ) == [("PENDING", "UNPAID")]


# UC-20 AC-19: Rollback khi không cập nhật được giỏ
def test_uc20_ac19_cart_delete_failure_rolls_back_order_stock_voucher_and_budget(
    pr25, cleanup_uc20_rows, monkeypatch, qr_enabled,
):
    product = pr25.product(variants=(("M", 400_000, 4),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    campaign = _new_campaign(pr25, cleanup_uc20_rows)
    voucher = _new_promotion(pr25, campaign, "CODE", percentage=10, code=f"U20{uuid4().hex[:8].upper()}")
    code = pr25.sql(
        "SELECT code_promotion_code FROM promotion.code_promotion WHERE promotion_key=$1", voucher["promotion_key"],
    )[0][0]
    _add_cart(pr25, account, (product.sizes["M"], 1))
    shopper = pr25.client(account)
    quote = _quote_fields(shopper.get(f"/checkout?voucher={code}"))

    async def fail_cart_delete(*_args, **_kwargs):
        raise RuntimeError("UC-20 simulated cart delete failure")

    monkeypatch.setattr(shopping_facade, "remove_ordered_variants", fail_cart_delete)
    rejected = shopper.post("/checkout/qr", headers=pr25.origin, data=_SHIPPING | quote | {"voucher_code": code})

    assert rejected.status_code == 409
    assert pr25.sql('SELECT 1 FROM ordering."order" WHERE order_account_key=$1', account.key) == []
    assert pr25.sql("SELECT variant_quantity FROM catalog.variant WHERE variant_key=$1", product.sizes["M"]) == [(4,)]
    assert pr25.sql(
        "SELECT promotion_used_amount FROM promotion.promotion WHERE promotion_key=$1", voucher["promotion_key"],
    ) == [(0,)]
    assert pr25.sql(
        "SELECT campaign_used_amount FROM promotion.campaign WHERE campaign_key=$1", campaign["campaign_key"],
    ) == [(Decimal(0),)]
    assert pr25.sql(
        "SELECT cart_item_quantity FROM shopping.cart_item JOIN shopping.cart ON cart_key=cart_item_cart_key "
        "WHERE cart_account_key=$1 AND cart_item_variant_key=$2", account.key, product.sizes["M"],
    ) == [(1,)]


# UC-20 AC-20: Tự hỏi trạng thái QR không gia hạn phiên
def test_uc20_ac20_status_poll_keeps_session_deadline_and_stops_after_expiration(
    pr25, cleanup_uc20_rows, qr_enabled, fake_vietqr, live_server, open_chrome,
):
    product = pr25.product(variants=(("M", 300_000, 4),))
    account = pr25.customer()
    code, token = _create_pending_qr_order(pr25, cleanup_uc20_rows, account, product.sizes["M"])
    token_hash = sha256(token.encode()).hexdigest()

    with open_chrome() as page:
        page.clock.install()
        _block_vietqr(page)
        _open_order_page(page, live_server, code, token)
        requests = _status_request_recorder(page, code)
        _freeze_clock(page)
        requests.clear()
        session_deadline = datetime.now(UTC) + timedelta(seconds=60)
        _beside_browser(
            pr25.sql,
            "UPDATE identity.session SET session_expires_at=$2 WHERE session_token_hash=$1", token_hash, session_deadline,
        )

        assert _poll_once(page, code).status == 204
        assert _poll_once(page, code).status == 204
        assert len(requests) == 2
        state = _beside_browser(
            pr25.sql, "SELECT session_expires_at FROM identity.session WHERE session_token_hash=$1", token_hash,
        )
        assert state == [(session_deadline,)]
        expired_at = datetime.now(UTC) - timedelta(seconds=1)
        _beside_browser(
            pr25.sql,
            "UPDATE identity.session SET session_expires_at=$2 WHERE session_token_hash=$1", token_hash, expired_at,
        )
        assert _poll_once(page, code).status == 200
        expect(page.locator("#order-payment-qr")).to_contain_text("Phiên đăng nhập đã hết hạn")
        link = page.get_by_role("link", name="Đăng nhập lại", exact=True)
        expect(link).to_have_attribute("href", f"/login?return_url=%2Faccount%2Forders%2F{code}")
        _assert_no_more_polls(page, requests, 3)

        _beside_browser(
            pr25.sql,
            'UPDATE ordering."order" SET order_created_date=now() - interval \'1 hour\' WHERE order_code=$1', code,
        )
        fresh_token = _beside_browser(pr25.client, account).cookies["storefront_session"]
        page.context.add_cookies([{
            "name": "storefront_session", "value": fresh_token, "url": live_server,
            "httpOnly": True, "sameSite": "Lax",
        }])
        reopened = page.goto(f"{live_server}/account/orders/{code}", wait_until="domcontentloaded")
        assert reopened is not None and reopened.status == 200
        expect(page.locator("#order-payment-qr img")).to_be_attached()


# UC-20 AC-21: Xóa cache lỗi sau khi đặt đơn
def test_uc20_ac21_cache_del_retries_three_times_without_rolling_back_committed_order(
    pr25, cleanup_uc20_rows, monkeypatch, caplog, qr_enabled,
):
    product = pr25.product(variants=(("M", 400_000, 4),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    campaign = _new_campaign(pr25, cleanup_uc20_rows)
    voucher = _new_promotion(pr25, campaign, "CODE", percentage=10, code=f"U20{uuid4().hex[:8].upper()}")
    code = pr25.sql(
        "SELECT code_promotion_code FROM promotion.code_promotion WHERE promotion_key=$1", voucher["promotion_key"],
    )[0][0]
    _add_cart(pr25, account, (product.sizes["M"], 1))
    shopper = pr25.client(account)
    quote = _quote_fields(shopper.get(f"/checkout?voucher={code}"))

    class RedisWithoutDeleteResponse:
        def __init__(self):
            self.calls = []

        async def get(self, _key):
            return None

        async def delete(self, *keys):
            self.calls.append(keys)
            await asyncio.sleep(60)

    limits = []

    def short_timeout(seconds):
        limits.append(seconds)
        return asyncio.timeout(0.01)

    redis = RedisWithoutDeleteResponse()
    monkeypatch.setattr(catalog_cache, "timeout", short_timeout)
    monkeypatch.setattr(catalog_cache, "get_redis", lambda: redis)
    caplog.set_level("WARNING", logger="app.modules.catalog.cache")

    placed = shopper.post("/checkout/qr", headers=pr25.origin, data=_SHIPPING | quote | {"voucher_code": code})

    order_code = _order_code(placed)
    expected_keys = {
        "catalog:products", "catalog:home_vouchers", "promotion:offers_page", "promotion:promo_bar",
    }
    assert len(redis.calls) == 4
    assert limits == [1, 1, 1, 1]
    assert all(set(keys) == expected_keys for keys in redis.calls)
    assert any("failed after 4 attempts" in record.message for record in caplog.records)
    assert pr25.sql('SELECT order_payment_status FROM ordering."order" WHERE order_code=$1', order_code) == [("UNPAID",)]
    assert pr25.sql(
        "SELECT promotion_used_amount FROM promotion.promotion WHERE promotion_key=$1", voucher["promotion_key"],
    ) == [(1,)]


# UC-20 AC-22: Bán hết size thì xóa cache sản phẩm
def test_uc20_ac22_stock_zero_deletes_product_and_offer_page_keys(
    pr25, cleanup_uc20_rows, monkeypatch, qr_enabled,
):
    product = pr25.product(variants=(("M", 300_000, 1),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    _add_cart(pr25, account, (product.sizes["M"], 1))
    shopper = pr25.client(account)

    class RedisDeleteRecorder:
        def __init__(self):
            self.calls = []

        async def get(self, _key):
            return None

        async def delete(self, *keys):
            self.calls.append(keys)
            return len(keys)

    redis = RedisDeleteRecorder()
    monkeypatch.setattr(catalog_cache, "get_redis", lambda: redis)

    response, _quote = _place_qr(shopper, pr25)
    _order_code(response)

    assert len(redis.calls) == 1
    assert set(redis.calls[0]) == {"catalog:products", "promotion:offers_page"}
    assert pr25.sql("SELECT variant_quantity FROM catalog.variant WHERE variant_key=$1", product.sizes["M"]) == [(0,)]


# UC-19 AC-7: Đơn QR vẫn báo thiếu thông tin nhận hàng
def test_uc20_uc19_ac7_qr_rejects_missing_recipient_phone(pr25, cleanup_uc20_rows, qr_enabled):
    product = pr25.product(variants=(("M", 300_000, 4),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    _add_cart(pr25, account, (product.sizes["M"], 1))
    shopper = pr25.client(account)
    quote = _quote_fields(shopper.get("/checkout"))

    rejected = shopper.post(
        "/checkout/qr", headers=pr25.origin,
        data=_SHIPPING | quote | {"phone": "", "voucher_code": ""},
    )

    assert rejected.status_code == 400
    assert "số điện thoại nhận hàng" in rejected.text
    assert pr25.sql('SELECT 1 FROM ordering."order" WHERE order_account_key=$1', account.key) == []
    assert pr25.sql("SELECT variant_quantity FROM catalog.variant WHERE variant_key=$1", product.sizes["M"]) == [(4,)]
    assert pr25.sql(
        "SELECT cart_item_quantity FROM shopping.cart_item JOIN shopping.cart ON cart_key=cart_item_cart_key "
        "WHERE cart_account_key=$1 AND cart_item_variant_key=$2", account.key, product.sizes["M"],
    ) == [(1,)]


# UC-19 AC-15: Sao chép thông tin nhận hàng từ hồ sơ khi khách yêu cầu
def test_uc20_uc19_ac15_qr_checkout_waits_for_profile_copy_click(
    pr25, cleanup_uc20_rows, qr_enabled, live_server, open_chrome,
):
    product = pr25.product(variants=(("M", 300_000, 4),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    _add_cart(pr25, account, (product.sizes["M"], 1))
    pr25.sql(
        "UPDATE identity.account SET account_name=$2, account_phone_number=$3, account_house_number=$4, "
        "account_ward=$5, account_city=$6, account_date_of_birth=DATE '1990-01-01' WHERE account_key=$1",
        account.key, _SHIPPING["name"], _SHIPPING["phone"], _SHIPPING["house_number"], _SHIPPING["ward"], _SHIPPING["city"],
    )
    token = _browser_cookie(pr25, account, live_server)["value"]

    with open_chrome() as page:
        page.clock.install()
        page.context.add_cookies([{
            "name": "storefront_session", "value": token, "url": live_server,
            "httpOnly": True, "sameSite": "Lax",
        }])
        response = page.goto(f"{live_server}/checkout", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        receiver_name = page.locator('input[name="name"][form="place-form"]')
        receiver_phone = page.locator('input[name="phone"][form="place-form"]')
        expect(page.get_by_role("button", name="Sử dụng thông tin hồ sơ", exact=True)).to_be_visible()
        expect(receiver_name).to_have_value("")
        expect(receiver_phone).to_have_value("")
        page.get_by_role("button", name="Sử dụng thông tin hồ sơ", exact=True).click()
        expect(receiver_name).to_have_value(_SHIPPING["name"])
        expect(receiver_phone).to_have_value(_SHIPPING["phone"])
        expect(page.locator('input[name="house_number"][form="place-form"]')).to_have_value(_SHIPPING["house_number"])


# UC-19 AC-16: Dùng thông tin nhận hàng khác với hồ sơ
def test_uc20_uc19_ac16_qr_order_saves_edits_without_overwriting_customer_profile(
    pr25, cleanup_uc20_rows, qr_enabled,
):
    product = pr25.product(variants=(("M", 300_000, 4),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    pr25.sql(
        "UPDATE identity.account SET account_name=$2, account_phone_number=$3, account_house_number=$4, "
        "account_ward=$5, account_city=$6, account_date_of_birth=DATE '1990-01-01' WHERE account_key=$1",
        account.key, "Hồ sơ UC-19", "0901111111", "1 Đường Hồ sơ", "Phường Hồ sơ", "Thành phố Hồ sơ",
    )
    _add_cart(pr25, account, (product.sizes["M"], 1))
    shopper = pr25.client(account)
    quote = _quote_fields(shopper.get("/checkout"))
    recipient = _SHIPPING | {"name": "Người nhận khác", "phone": "0902222222", "ward": "Phường Khác"}

    placed = shopper.post("/checkout/qr", headers=pr25.origin, data=recipient | quote)

    code = _order_code(placed)
    assert pr25.sql(
        'SELECT order_customer_name, order_customer_phone_number, order_customer_house_number, '
        'order_customer_ward, order_customer_city FROM ordering."order" WHERE order_code=$1', code,
    ) == [("Người nhận khác", "0902222222", _SHIPPING["house_number"], "Phường Khác", _SHIPPING["city"])]
    assert pr25.sql(
        "SELECT account_name, account_phone_number, account_house_number, account_ward, account_city "
        "FROM identity.account WHERE account_key=$1", account.key,
    ) == [("Hồ sơ UC-19", "0901111111", "1 Đường Hồ sơ", "Phường Hồ sơ", "Thành phố Hồ sơ")]


# UC-19 AC-17: Hồ sơ chưa đầy đủ vẫn đặt hàng bằng cách nhập tay
def test_uc20_uc19_ac17_incomplete_profile_still_allows_manual_qr_shipping(
    pr25, cleanup_uc20_rows, qr_enabled,
):
    product = pr25.product(variants=(("M", 300_000, 4),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    pr25.sql(
        "UPDATE identity.account SET account_name=$2, account_phone_number=$3, account_house_number=$4, "
        "account_ward=$5, account_city=$6, account_date_of_birth=NULL WHERE account_key=$1",
        account.key, "Hồ sơ chưa đủ", "0903333333", "3 Đường Hồ sơ", "Phường Hồ sơ", "Thành phố Hồ sơ",
    )
    _add_cart(pr25, account, (product.sizes["M"], 1))
    shopper = pr25.client(account)
    checkout = shopper.get("/checkout")
    quote = _quote_fields(checkout)
    assert 'id="checkout-use-profile"' in checkout.text

    placed = shopper.post("/checkout/qr", headers=pr25.origin, data=_SHIPPING | quote)

    code = _order_code(placed)
    assert pr25.sql(
        'SELECT order_customer_name, order_customer_phone_number FROM ordering."order" WHERE order_code=$1', code,
    ) == [(_SHIPPING["name"], _SHIPPING["phone"])]
    assert pr25.sql("SELECT account_date_of_birth FROM identity.account WHERE account_key=$1", account.key) == [(None,)]


# UC-19 AC-18: Mở biểu mẫu hồ sơ và tự điền sau khi lưu
def test_uc20_uc19_ac18_qr_checkout_profile_save_returns_and_autofills(
    pr25, cleanup_uc20_rows, qr_enabled, live_server, open_chrome,
):
    product = pr25.product(variants=(("M", 300_000, 4),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    _add_cart(pr25, account, (product.sizes["M"], 1))
    token = _browser_cookie(pr25, account, live_server)["value"]

    with open_chrome() as page:
        page.clock.install()
        page.context.add_cookies([{
            "name": "storefront_session", "value": token, "url": live_server,
            "httpOnly": True, "sameSite": "Lax",
        }])
        response = page.goto(f"{live_server}/checkout", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        page.get_by_role("button", name="Sử dụng thông tin hồ sơ", exact=True).click()
        dialog = page.locator("#checkout-profile-dialog")
        expect(dialog).to_be_visible()
        fields = {
            "name": _SHIPPING["name"],
            "date_of_birth": "1990-01-01",
            "phone_number": _SHIPPING["phone"],
            "house_number": _SHIPPING["house_number"],
            "ward": _SHIPPING["ward"],
            "city": _SHIPPING["city"],
        }
        for name, value in fields.items():
            dialog.locator(f'input[name="{name}"]').fill(value)
        with page.expect_response(
            lambda item: item.request.method == "POST" and "/account/profile?checkout=1" in item.url,
            timeout=5000,
        ) as pending:
            dialog.get_by_role("button", name="Lưu hồ sơ", exact=True).click()
        assert pending.value.status == 200
        expect(dialog).not_to_be_visible()
        expect(page.locator('input[name="name"][form="place-form"]')).to_have_value(_SHIPPING["name"])
        expect(page.locator('input[name="phone"][form="place-form"]')).to_have_value(_SHIPPING["phone"])
        expect(page.locator('input[name="city"][form="place-form"]')).to_have_value(_SHIPPING["city"])


# UC-19 AC-19: Quay lại nhập tay khi chưa cập nhật hồ sơ
def test_uc20_uc19_ac19_qr_checkout_can_close_profile_form_and_type_manually(
    pr25, cleanup_uc20_rows, qr_enabled, live_server, open_chrome,
):
    product = pr25.product(variants=(("M", 300_000, 4),))
    account = pr25.customer()
    cleanup_uc20_rows.account(account.key)
    _add_cart(pr25, account, (product.sizes["M"], 1))
    token = _browser_cookie(pr25, account, live_server)["value"]

    with open_chrome() as page:
        page.clock.install()
        page.context.add_cookies([{
            "name": "storefront_session", "value": token, "url": live_server,
            "httpOnly": True, "sameSite": "Lax",
        }])
        response = page.goto(f"{live_server}/checkout", wait_until="domcontentloaded")
        assert response is not None and response.status == 200
        page.get_by_role("button", name="Sử dụng thông tin hồ sơ", exact=True).click()
        dialog = page.locator("#checkout-profile-dialog")
        expect(dialog).to_be_visible()
        dialog.get_by_role("button", name="Tiếp tục nhập tay", exact=True).click()
        expect(dialog).not_to_be_visible()
        receiver = page.locator('input[name="name"][form="place-form"]')
        receiver.fill("Khách tự nhập UC-19")
        expect(receiver).to_have_value("Khách tự nhập UC-19")

"""UC-28 AC-11, AC-12. Kiểm tra tạo theo nhóm và kết thúc độc lập."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
import re
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock
from urllib.parse import urlencode

import pytest
from playwright.sync_api import expect, sync_playwright

from app.modules.catalog import cache
from app.modules.promotion.repository import promotions as promotion_repository
from app.modules.promotion.routers import _portal
from app.modules.promotion.services import management
from app.main import app

_URLS = {
    "validate": "/api/v1/portal/promotion/promotions/validate",
    "create": "/portal/promotion/promotions/new",
}


# UC-28 AC-11: Tạo nhiều chương trình với cùng mức giảm
def test_uc28_ac11_batch(pr25, monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, _portal._employee_only, lambda: None)
    client = pr25.client()
    invalidate = AsyncMock()
    monkeypatch.setattr(management.catalog, "invalidate_storefront_caches", invalidate)
    variants = [("M", 199_999, 3), ("L", 300_000, 1)]
    a = pr25.product(variants=variants, images=[(2, "/extra.jpg"), (1, "/cover.jpg")])
    b, c = pr25.product(variants=variants), pr25.product(variants=variants)
    campaign_key, campaign_id = pr25.sql("""
        INSERT INTO promotion.campaign (
            campaign_id, campaign_name, campaign_budget_amount, campaign_start_date, campaign_end_date,
            campaign_display_order_no
        )
        SELECT 'CD-' || suffix, 'Chiến dịch kiểm thử UC-28 Batch', 20000000,
               now() - interval '1 day', now() + interval '7 days',
               (SELECT COALESCE(MAX(campaign_display_order_no), 0) + 1 FROM promotion.campaign)
        FROM generate_series(9999, 9000, -1) AS suffix
        WHERE NOT EXISTS (SELECT 1 FROM promotion.campaign WHERE campaign_id = 'CD-' || suffix)
        LIMIT 1 RETURNING campaign_key, campaign_id
    """)[0]

    def request(path, *ids, ajax=False):
        return client.post(
            _URLS.get(path, "/portal/promotion/promotions/" + path),
            headers={**pr25.origin, "Accept": "application/json" if ajax else "text/html", "Content-Type": "application/x-www-form-urlencoded"},
            content=urlencode({"campaign_id": campaign_id, "promotion_type": "PRODUCT", "product_batch": "1", "product_id": ids,
                               "discount_percentage": "15"}, doseq=True),
        )

    def saved():
        return pr25.sql("""
            SELECT promotion_key, promotion_id, promotion_status, product_promotion_product_key
            FROM promotion.promotion JOIN promotion.product_promotion USING (promotion_key)
            WHERE product_promotion_product_key IN ($1, $2, $3)
        """, a.key, b.key, c.key)

    try:
        html = client.get("/portal/promotion/promotions").text
        assert html.count('src="/cover.jpg"') == 1
        assert 'src="/extra.jpg"' not in html
        assert 'src="/static/images/products/placeholder.svg"' in html
        assert request("validate").status_code == 422
        assert request("validate", a.id, a.id).status_code == 422
        preview = request("validate", a.id, b.id).json()["products"]
        assert [p["product_id"] for p in preview] == [a.id, b.id]
        assert {p["discounted_price"] for p in preview[0]["size_prices"]} == {169999, 255000}
        assert {p["original_price"] - p["discounted_price"] for p in preview[0]["size_prices"]} == {30000, 45000}
        assert not saved()
        # AC-12: a failure after the first insert must roll back both programs.
        create = promotion_repository.create_a_promotion

        async def fail_second(db, data):
            if data["product_id"] == b.id:
                raise ValueError("Lỗi khi tạo chương trình thứ hai")
            return await create(db, data)

        with monkeypatch.context() as patch:
            patch.setattr(promotion_repository, "create_a_promotion", fail_second)
            assert "error=" in request("create", a.id, b.id).headers["location"]
        assert not saved()
        invalidate.assert_not_awaited()
        assert request("validate", c.id, a.id).status_code == 200
        assert "notice=" in request("create", a.id, b.id).headers["location"]
        created = saved()
        assert len({r["promotion_id"] for r in created}) == 2
        assert all(r["promotion_status"] == "ENABLED" for r in created)
        assert "error=" in request("create", c.id, a.id).headers["location"]
        for path in ("validate", "create"):
            conflict = request(path, c.id, a.id, b.id, ajax=True)
            assert conflict.status_code == 409
            assert set(conflict.json()["conflicts"]) == {a.id, b.id}
        assert len(saved()) == 2
        invalidate.assert_awaited_once_with(products=True, offers_page=True)
        assert "data-blocked" in client.get("/portal/promotion/promotions?kind=CODE").text
        assert request(created[0]["promotion_id"] + "/end").status_code == 303
        assert sorted(r["promotion_status"] for r in saved()) == ["DISABLED", "ENABLED"]
        assert "notice=" in request("create", c.id, ajax=True).json()["redirect"]
    finally:
        for row in saved():
            pr25.sql("DELETE FROM promotion.promotion WHERE promotion_key=$1", row["promotion_key"])
        pr25.sql("DELETE FROM promotion.campaign WHERE campaign_key=$1", campaign_key)


ADMIN = "/portal/promotion/promotions"


@contextmanager
def staff_browser(browser_type_launch_args, origin, staff):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(**(browser_type_launch_args | {"channel": "chrome"}))
        try:
            page = browser.new_page()
            page.set_default_timeout(6000)
            page.context.add_cookies([{
                "name": "portal_session", "value": staff.cookies["portal_session"], "url": origin + "/",
            }])
            page.route(re.compile(r"^https://"), lambda route: route.abort())
            page.goto(origin + ADMIN + "?kind=PRODUCT")
            yield page
        finally:
            browser.close()


@contextmanager
def campaign_data(pr25, monkeypatch, *, start=None, end=None, price=300_000):
    redis = AsyncMock()
    redis.get.return_value = None
    monkeypatch.setattr(cache, "get_redis", lambda: redis)
    staff = pr25.staff_client()
    today = datetime.now(UTC).date()
    a = pr25.product(variants=[("M", price, 8), ("L", 300_000, 5)])
    b = pr25.product(variants=[("M", 300_000, 8)])
    name = "UC28 " + uuid4().hex[:8]
    response = staff.post("/portal/promotion/campaigns/new", headers={**pr25.origin, "Accept": "application/json"},
                          data={"campaign_name": name, "budget_amount": "100000",
                                "start_date": start or str(today - timedelta(days=2)),
                                "end_date": end or str(today + timedelta(days=3))})
    cid = response.json()["campaign_id"]

    def saved():
        return pr25.sql("""
            SELECT promotion_id, promotion_status, product_promotion_product_key, promotion_quantity,
                   promotion_used_amount FROM promotion.promotion JOIN promotion.product_promotion USING (promotion_key)
            JOIN promotion.campaign ON campaign_key=promotion_campaign_key WHERE campaign_id=$1
        """, cid)

    def create(*products):
        return staff.post(_URLS["create"], headers={**pr25.origin, "Accept": "application/json"}, data={
            "campaign_id": cid, "promotion_type": "PRODUCT", "product_batch": "1",
            "product_id": [p.id for p in products], "discount_percentage": "10",
        })

    try:
        redis.delete.assert_awaited_once_with("promotion:offers_page", "promotion:promo_bar")
        redis.reset_mock()
        yield SimpleNamespace(staff=staff, a=a, b=b, cid=cid, name=name, saved=saved, create=create, redis=redis)
    finally:
        pr25.sql("""DELETE FROM promotion.promotion WHERE promotion_campaign_key =
                    (SELECT campaign_key FROM promotion.campaign WHERE campaign_id=$1)""", cid)
        pr25.sql("DELETE FROM promotion.campaign WHERE campaign_id=$1", cid)


@pytest.fixture
def picker(pr25, live_server, browser_type_launch_args, monkeypatch):
    with campaign_data(pr25, monkeypatch, price=199_999) as data:
        with staff_browser(browser_type_launch_args, live_server, data.staff) as page:
            page.locator(f'[data-add-to-campaign="{data.cid}"]').click()
            page.locator('[data-pick-kind="PRODUCT"]').click()
            page.locator("#discount-input").fill("15")
            data.page = page
            data.next = page.locator("#create-promotion [type=submit]")
            data.pick = lambda p: page.locator(f'#batch-picker input[value="{p.id}"]')
            yield data


# UC-28 AC-11: Tạo nhiều chương trình với cùng mức giảm
def test_uc28_ac11_batch_picker_keeps_selection_and_confirms_discard(picker):
    page = picker.page
    search = page.locator(".batch-filters input")
    for product in (picker.a, picker.b):
        search.fill(product.id)
        picker.pick(product).check()
    page.locator("#batch-only").check()
    expect(picker.pick(picker.a)).to_be_visible()
    expect(picker.pick(picker.b)).to_be_visible()
    page.locator("#batch-only").uncheck()
    expect(search).to_have_value(picker.b.id)
    expect(picker.pick(picker.a)).to_be_hidden()
    picker.next.click()
    review = page.locator("#batch-review")
    for value in ("169.999", "30.000", "255.000", "45.000"):
        expect(review).to_contain_text(value)
    expect(page.locator("#batch-total")).to_have_text("Đã chọn 2 sản phẩm · Giảm 15%")
    page.locator("#batch-edit").click()
    page.locator("#create-close").click()
    expect(page.locator("#batch-discard")).to_be_visible()
    page.locator("#discard-no").click()
    for product in (picker.a, picker.b):
        expect(picker.pick(product)).to_be_checked()
    expect(page.locator("#discount-input")).to_have_value("15")
    page.locator("#create-close").click()
    page.locator("#discard-yes").click()
    expect(page.locator("#create-promotion")).to_be_hidden()
    for product in (picker.a, picker.b):
        expect(picker.pick(product)).not_to_be_checked()
    with ThreadPoolExecutor() as pool:
        assert not pool.submit(picker.saved).result()


# UC-28 AC-12: Lựa chọn và xung đột
def test_uc28_ac12_conflict_removes_only_invalid_products(picker):
    page = picker.page
    a, b = picker.pick(picker.a), picker.pick(picker.b)
    a.check()
    b.check()
    picker.next.click()
    expect(page.locator("#batch-review")).to_be_visible()
    picker.next.click()
    assert picker.create(picker.a).status_code == 200
    picker.next.click()
    expect(page.locator("#batch-conflicts")).to_contain_text(picker.a.id)
    expect(page.locator("#discount-input")).to_have_value("15")
    expect(a).not_to_be_checked()
    expect(a).to_be_disabled()
    expect(page.locator(".batch-conflict")).to_contain_text("Không còn hợp lệ")
    expect(b).to_be_checked()
    with ThreadPoolExecutor() as pool:
        before = pool.submit(picker.saved).result()
        assert len(before) == 1 and before[0][2] == picker.a.key
        picker.next.click()
        expect(page.locator("#batch-summary")).to_contain_text("15% cho 1 sản phẩm")
        picker.next.click()
        picker.next.click()
        page.wait_for_url("**/*notice=*")
        after = pool.submit(picker.saved).result()
        assert len(after) == 2 and before[0] in after
        assert {row[2] for row in after} == {picker.a.key, picker.b.key}


# UC-28 AC-12: Lựa chọn và xung đột
def test_uc28_ac12_rejects_invalid_batch_at_save(pr25, monkeypatch):
    with campaign_data(pr25, monkeypatch) as data:
        for products in ((), (data.a, data.a)):
            assert data.create(*products).status_code == 422
        pr25.sql("UPDATE catalog.product SET product_status='INACTIVE' WHERE product_key=$1", data.b.key)
        assert data.create(data.a, data.b).status_code == 409
        assert not data.saved()
        data.redis.delete.assert_not_awaited()

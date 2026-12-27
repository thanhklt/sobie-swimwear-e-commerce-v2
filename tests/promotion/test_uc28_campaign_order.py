from concurrent.futures import ThreadPoolExecutor
from unittest.mock import AsyncMock
from urllib.parse import unquote
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from playwright.sync_api import expect

from app.modules.catalog import cache
from .test_uc28_batch import ADMIN, staff_browser

ORDER = "/portal/promotion/campaigns/display-order"
STALE = "Thứ tự chiến dịch đã thay đổi. Vui lòng tải lại danh sách trước khi lưu."


@pytest.fixture
def redis(monkeypatch):
    fake = AsyncMock()
    fake.get.return_value = None
    monkeypatch.setattr(cache, "get_redis", lambda: fake)
    return fake


# UC-28 AC-15: Chiến dịch mới nằm cuối
def test_uc28_ac15_new_campaign_is_last(pr25, redis):
    suffix = uuid4().hex
    names = {label: f"UC-28 AC-15 {suffix} {label}" for label in "ABCD"}
    client = pr25.staff_client()
    try:
        for label, order_no, start_days in (("A", 2, 1), ("B", 3, 2), ("C", 1, 3)):
            pr25.sql("""
                INSERT INTO promotion.campaign (
                    campaign_id, campaign_name, campaign_budget_amount,
                    campaign_start_date, campaign_end_date, campaign_display_order_no
                )
                SELECT 'CD-' || suffix, $1, 10000000,
                       now() - make_interval(days => $2), now() + interval '10 days', $3
                FROM generate_series(9000, 9990) AS suffix
                WHERE NOT EXISTS (SELECT 1 FROM promotion.campaign WHERE campaign_id = 'CD-' || suffix)
                LIMIT 1 RETURNING campaign_key
            """, names[label], start_days, order_no)[0]
        today = datetime.now(UTC).astimezone().date()
        response = client.post(
            "/portal/promotion/campaigns/new",
            headers=pr25.origin,
            data={
                "campaign_name": names["D"],
                "budget_amount": "10000000",
                "start_date": (today - timedelta(days=30)).isoformat(),
                "end_date": (today + timedelta(days=10)).isoformat(),
            },
        )
        assert response.status_code == 303
        redis.delete.assert_awaited_once_with("promotion:offers_page", "promotion:promo_bar")
        ordered = pr25.sql("""
            SELECT campaign_name FROM promotion.campaign
            WHERE campaign_name = ANY($1::text[]) ORDER BY campaign_display_order_no
        """, list(names.values()))
        assert [row[0] for row in ordered] == [names[label] for label in "CABD"]
    finally:
        pr25.sql("DELETE FROM promotion.campaign WHERE campaign_name = ANY($1::text[])", list(names.values()))


def _positions(pr25):
    return dict(pr25.sql("""
        SELECT campaign_id, campaign_display_order_no FROM promotion.campaign
        WHERE campaign_status='ENABLED' ORDER BY campaign_display_order_no, campaign_id
    """))


@pytest.fixture
def order_data(pr25):
    seed = _positions(pr25)
    staff = pr25.staff_client()
    ids = []
    try:
        for offset in (-5, -1, 3):
            today = datetime.now(UTC).date()
            response = staff.post("/portal/promotion/campaigns/new", headers={**pr25.origin, "Accept": "application/json"},
                                  data={"campaign_name": "UC28 <b>Thử</b> " + uuid4().hex, "budget_amount": "100000",
                                        "start_date": str(today + timedelta(days=offset)),
                                        "end_date": str(today + timedelta(days=offset + 3))})
            ids.append(response.json()["campaign_id"])
        pr25.sql("UPDATE promotion.campaign SET campaign_used_amount=campaign_budget_amount WHERE campaign_id=$1", ids[1])
        assert list(_positions(pr25)) == [*seed, *ids]
        yield staff, ids
    finally:
        pr25.sql("DELETE FROM promotion.campaign WHERE campaign_id=ANY($1::text[])", ids)
        for code, position in seed.items():
            pr25.sql("UPDATE promotion.campaign SET campaign_display_order_no=$2 WHERE campaign_id=$1", code, position)
        assert _positions(pr25) == seed


def _version(client):
    return client.get(ADMIN, headers={"Accept": "application/json"}).json()["campaign_order_version"]


def _save(client, ids, version, headers):
    return client.post(ORDER, headers=headers, data={"campaign_id": ids, "campaign_order_version": version})


# UC-28 AC-14: Sắp thứ tự chiến dịch
def test_uc28_ac14_campaign_order_saves_drag_and_keyboard_moves(pr25, live_server, browser_type_launch_args,
                                                                order_data, redis):
    staff, (a, b, c) = order_data
    original = list(_positions(pr25))
    version = _version(staff)
    redis.reset_mock()
    assert _save(staff, original[::-1], version, {"Origin": "https://invalid.example"}).status_code == 403
    customer = pr25.client(pr25.customer())
    customer.cookies.set("portal_session", customer.cookies["storefront_session"])
    denied = _save(customer, original[::-1], version, pr25.origin)
    assert denied.status_code in (302, 303, 403) and "notice=" not in denied.headers.get("location", "")
    redis.delete.assert_not_awaited()
    assert list(_positions(pr25)) == original
    with staff_browser(browser_type_launch_args, live_server, staff) as page:
        page.locator("#open-campaign-order").click()
        page.keyboard.press("Escape")
        expect(page.locator("#campaign-order-modal")).to_be_hidden()
        page.locator("#open-campaign-order").click()
        rows = page.locator("#campaign-order-list li")
        expect(rows).to_have_count(len(original))
        save = page.locator("#campaign-order-save")
        expect(save).to_be_disabled()
        expect(rows.nth(-3)).to_contain_text("Đã kết thúc")
        expect(rows.nth(-2)).to_contain_text("Đang hiệu lực")
        expect(rows.last).to_contain_text("Sắp diễn ra")
        expect(rows.last).to_contain_text("<b>Thử</b>")
        up = page.get_by_role("button", name="Lên " + c)
        up.press("Enter")
        expect(up).to_be_focused()
        expect(rows.nth(-2)).to_contain_text(c)
        expect(page.locator("#campaign-order-dirty")).to_be_visible()
        page.get_by_role("button", name="Xuống " + c).click()
        expect(up).to_be_focused()
        expect(save).to_be_disabled()
        rows.last.locator(".home-voucher-handle").drag_to(rows.nth(-3))
        expect(rows.nth(-3)).to_contain_text(c)
        rows.nth(-3).locator(".home-voucher-handle").drag_to(rows.last)
        expect(save).to_be_disabled()
        rows.last.locator(".home-voucher-handle").drag_to(rows.nth(-3))
        redis.delete.assert_not_awaited()
        save.click()
        expect(page.get_by_text("Đã lưu thứ tự chiến dịch.", exact=False)).to_be_visible()
    assert list(_positions(pr25)) == original[:-3] + [c, a, b]
    redis.delete.assert_awaited_once_with("promotion:offers_page")


# UC-28 AC-16: Hai Nhân viên cùng sắp thứ tự
def test_uc28_ac16_second_editor_rejects_stale_campaign_order(pr25, order_data, redis):
    first, _ = order_data
    second = pr25.staff_client()
    original = list(_positions(pr25))
    version = _version(first)
    assert version == _version(second)
    redis.reset_mock()
    for ids in (original[:-1], original + original[:1], original[:-1] + original[:1], original + ["CD-0000"]):
        assert STALE in unquote(_save(first, ids, version, pr25.origin).headers["location"])
    redis.delete.assert_not_awaited()
    changed = original[::-1]
    assert "notice=" in _save(first, changed, version, pr25.origin).headers["location"]
    assert STALE in unquote(_save(second, original, version, pr25.origin).headers["location"])
    assert list(_positions(pr25)) == changed
    redis.delete.assert_awaited_once_with("promotion:offers_page")
    version = _version(first)
    redis.reset_mock()
    choices = [original, original[1:] + original[:1]]
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(_save, client, ids, version, pr25.origin)
                   for client, ids in zip((first, second), choices)]
        results = [unquote(f.result().headers["location"]) for f in futures]
    assert sum(STALE in result for result in results) == 1
    assert sum("notice=" in result for result in results) == 1
    assert list(_positions(pr25)) == choices[next(i for i, result in enumerate(results) if "notice=" in result)]
    redis.delete.assert_awaited_once_with("promotion:offers_page")

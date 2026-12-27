import asyncio
import json
import re
from contextlib import ExitStack
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from html import unescape
from types import SimpleNamespace
from unittest.mock import AsyncMock
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from redis.exceptions import RedisError
from sqlalchemy.exc import OperationalError

from app.main import app
from app.modules.catalog import cache as catalog_cache, schemas
from app.modules.catalog.services import _common, home
from app.database.dependencies import get_session_factory
from app.modules.reporting.services import top_sellers as reporting
from tests.promotion.test_uc30_home_order import (
    isolated_home_promotions as isolated_home_promotions,
    promotions as promotions,
)


HOME_HEADERS = {"Accept": "text/html"}
SEARCH = "/products"
SOLD_OUT_VARIANT = (("M", 300_000, 0),)
STOCKED_VARIANT = (("M", 300_000, 5),)
BANNER_IMAGE = "https://images.sobie.test/sobie-collections/he-2026/trang-chu__pc.webp"


@pytest.fixture
def home_db(pr25, monkeypatch):
    redis = SimpleNamespace(get=AsyncMock(return_value="[]"), set=AsyncMock())
    monkeypatch.setattr(reporting, "get_redis", lambda: redis)
    client = pr25.client()

    def home():
        response = client.get("/", headers=HOME_HEADERS)
        assert response.status_code == 200
        return response

    def cache(products):
        redis.get.return_value = json.dumps([
            {"product_id": product.id, "quantity": 100 - index}
            for index, product in enumerate(products)
        ])

    return SimpleNamespace(client=client, home=home, cache=cache, redis=redis)


@pytest.fixture
def no_active_seed_products(pr25):
    existing = pr25.sql("""
        UPDATE catalog.product SET product_status = 'INACTIVE'
        WHERE product_status = 'ACTIVE' RETURNING product_key
    """)
    try:
        yield
    finally:
        pr25.sql("""
            UPDATE catalog.product SET product_status = 'ACTIVE'
            WHERE product_key = ANY($1::uuid[])
        """, [row["product_key"] for row in existing])


@pytest.fixture
def deliveries(pr25):
    customer = pr25.customer()
    now = datetime.now(UTC)
    with ExitStack() as cleanup:
        def record(variant_key, quantity, *, age=1, placed=200, status="DELIVERED"):
            order_key = pr25.sql("""
                INSERT INTO ordering."order" (
                    order_code, order_account_key, order_payment_key, order_customer_name,
                    order_customer_phone_number, order_customer_house_number, order_customer_ward,
                    order_customer_city, order_shipping_fee, order_total_price, order_status, order_created_date
                ) SELECT $1, $2, payment_key, 'Test', '0900000000', '1', 'Test', 'Test', 0, 300000, $3, $4
                  FROM ordering.payment WHERE payment_name = 'COD'
                RETURNING order_key
            """, uuid4().hex[:8].upper(), customer.key, status, now - timedelta(hours=placed))[0][0]
            cleanup.callback(pr25.sql, 'DELETE FROM ordering."order" WHERE order_key = $1', order_key)
            pr25.sql("""
                INSERT INTO ordering.order_detail (
                    order_detail_order_key, order_detail_variant_key, order_detail_quantity,
                    order_detail_unit_price, order_detail_cost_price, order_detail_net_amount
                ) VALUES ($1, $2, $3, 300000, 100000, 300000 * $3::int)
            """, order_key, variant_key, quantity)
            pr25.sql("""
                INSERT INTO ordering.order_status_history (
                    order_status_history_order_key, order_status_history_to_value,
                    order_status_history_source, order_status_history_changed_time
                ) VALUES ($1, $2, 'SYSTEM', $3)
            """, order_key, status, now - timedelta(hours=age))

        async def refresh(redis):
            await reporting.refresh_top_sellers_cache(pr25.sessions, redis)
            redis.get.return_value = redis.set.await_args.args[1]

        yield SimpleNamespace(record=record, refresh=refresh)


def card_for(preview, product):
    return next(card for card in preview.context["home"].best_sellers if card.product_id == product.id)


# UC-09 AC-1: Hiển thị sản phẩm đang bán
def test_uc09_ac1_active_product_with_first_gallery(pr25, home_db):
    product = pr25.product(variants=SOLD_OUT_VARIANT, images=((1, "/first.jpg"), (2, "/second.jpg")))
    inactive = pr25.product(status="INACTIVE", variants=SOLD_OUT_VARIANT)
    home_db.cache([inactive, product])
    card, = home_db.home().context["home"].best_sellers
    assert (card.product_id, card.name, card.price, card.image_url) == (
        product.id, product.name, 300_000, "/first.jpg",
    )


# UC-09 AC-2: Hiển thị giá khuyến mãi theo sản phẩm
def test_uc09_ac2_product_promotion_price(pr25, home_db):
    product = pr25.product(variants=SOLD_OUT_VARIANT)
    campaign_key = pr25.sql("""
        INSERT INTO promotion.campaign (
            campaign_id, campaign_name, campaign_budget_amount, campaign_start_date, campaign_end_date,
            campaign_display_order_no
        )
        SELECT 'CD-' || suffix, 'Chiến dịch kiểm thử UC-09', 10000000,
               now() - interval '1 day', now() + interval '7 days',
               (SELECT COALESCE(MAX(campaign_display_order_no), 0) + 1 FROM promotion.campaign)
        FROM generate_series(9999, 9000, -1) AS suffix
        WHERE NOT EXISTS (SELECT 1 FROM promotion.campaign WHERE campaign_id = 'CD-' || suffix)
        LIMIT 1 RETURNING campaign_key
    """)[0][0]
    promotion_key = None
    try:
        promotion_key = pr25.sql("""
            INSERT INTO promotion.promotion (promotion_id, promotion_campaign_key, promotion_type)
            SELECT 'KM-' || suffix, $1, 'PRODUCT' FROM generate_series(9999, 9000, -1) AS suffix
            WHERE NOT EXISTS (SELECT 1 FROM promotion.promotion WHERE promotion_id = 'KM-' || suffix)
            LIMIT 1 RETURNING promotion_key
        """, campaign_key)[0][0]
        pr25.sql("""
            INSERT INTO promotion.product_promotion (
                promotion_key, product_promotion_product_key, product_promotion_discount_percentage
            ) VALUES ($1, $2, 10)
        """, promotion_key, product.key)
        home_db.cache([product])
        card = card_for(home_db.home(), product)
        assert (card.price, card.sale_price, card.discount_percent) == (300_000, 270_000, Decimal(10))
        assert card.out_of_stock and not card.quick_add
    finally:
        if promotion_key is not None:
            pr25.sql("DELETE FROM promotion.promotion WHERE promotion_key = $1", promotion_key)
        pr25.sql("DELETE FROM promotion.campaign WHERE campaign_key = $1", campaign_key)


# UC-09 AC-3: Nhãn hết hàng khi mọi biến thể ACTIVE hết tồn kho
def test_uc09_ac3_out_of_stock_keeps_detail_link(pr25, home_db):
    product = pr25.product(variants=SOLD_OUT_VARIANT)
    home_db.cache([product])
    response = home_db.home()
    assert card_for(response, product).out_of_stock
    assert f'href="{product.url}"' in response.text and "Hết hàng" in response.text


# UC-09 AC-4: Không hiển thị nhãn hết hàng khi còn ít nhất một biến thể ACTIVE còn hàng
def test_uc09_ac4_at_least_one_variant_has_stock(pr25, home_db):
    product = pr25.product(variants=(*SOLD_OUT_VARIANT, ("L", 320_000, 2)))
    home_db.cache([product])
    assert not card_for(home_db.home(), product).out_of_stock


# UC-09 AC-7: Lỗi tải dữ liệu sản phẩm
def test_uc09_ac7_home_shows_error_when_db_fails(monkeypatch):
    def unavailable():
        raise OperationalError(None, None, OSError("unavailable"))

    monkeypatch.setitem(app.dependency_overrides, get_session_factory, lambda: unavailable)
    response = TestClient(app).get("/", headers=HOME_HEADERS)
    assert response.status_code == 200
    assert "<header" in response.text and "<footer" in response.text
    assert "Không tải được sản phẩm, vui lòng thử lại" in response.text


# UC-09 AC-8: Khối bán chạy xếp theo tổng số lượng bán trong 168 giờ
def test_uc09_ac8_delivered_quantities_determine_rank(pr25, home_db, deliveries):
    a = pr25.product(variants=(*SOLD_OUT_VARIANT, ("L", 310_000, 0)))
    b = pr25.product(variants=SOLD_OUT_VARIANT)
    deliveries.record(a.sizes["M"], 3)
    deliveries.record(a.sizes["L"], 2)
    deliveries.record(b.sizes["M"], 1)
    deliveries.record(b.sizes["M"], 1, age=2)
    asyncio.run(deliveries.refresh(home_db.redis))
    result = json.loads(home_db.redis.get.return_value)
    assert [row for row in result if row["product_id"] in {a.id, b.id}] == [
        {"product_id": a.id, "quantity": 5}, {"product_id": b.id, "quantity": 2},
    ]


# UC-09 AC-9: Chỉ tính đơn chuyển sang Giao thành công trong 168 giờ gần nhất (UTC)
def test_uc09_ac9_uses_delivery_time_not_placement_time(pr25, home_db, deliveries):
    a, b = [pr25.product(variants=SOLD_OUT_VARIANT) for _ in range(2)]
    deliveries.record(a.sizes["M"], 5, age=2, placed=180)
    deliveries.record(b.sizes["M"], 50, age=169)
    asyncio.run(deliveries.refresh(home_db.redis))
    ranked = {row["product_id"] for row in json.loads(home_db.redis.get.return_value)}
    assert a.id in ranked and b.id not in ranked


# UC-09 AC-10: Tối đa 10 sản phẩm cho khối bán chạy
def test_uc09_ac10_limits_best_seller_cards(pr25, home_db):
    products = [pr25.product(variants=STOCKED_VARIANT) for _ in range(15)]
    home_db.cache(products)
    assert [card.product_id for card in home_db.home().context["home"].best_sellers] == [
        product.id for product in products[:10]
    ]


# UC-09 AC-11: Sản phẩm ngừng bán biến mất ngay khỏi khối bán chạy mà không chờ tác vụ 10 phút
def test_uc09_ac11_rechecks_current_eligibility(pr25, home_db):
    a, b = [pr25.product(variants=SOLD_OUT_VARIANT) for _ in range(2)]
    home_db.cache([a, b])
    assert card_for(home_db.home(), a)
    pr25.sql("UPDATE catalog.product SET product_status = 'INACTIVE' WHERE product_key = $1", a.key)
    only, = home_db.home().context["home"].best_sellers
    assert only.product_id == b.id


# UC-09 AC-12: Trạng thái đơn được tính vào khối bán chạy
def test_uc09_ac12_only_delivered_status_counts(pr25, home_db, deliveries):
    product = pr25.product(variants=SOLD_OUT_VARIANT)
    deliveries.record(product.sizes["M"], 3)
    for status in ("PENDING", "CONFIRMED", "AWAITING_PICKUP", "SHIPPING", "DELIVERY_FAILED", "CANCELLED"):
        deliveries.record(product.sizes["M"], 100, status=status)
    asyncio.run(deliveries.refresh(home_db.redis))
    assert {"product_id": product.id, "quantity": 3} in json.loads(home_db.redis.get.return_value)


# UC-09 AC-13: Tiêu chí phụ khi hòa số lượng bán trong khối bán chạy (Tie-breaker)
def test_uc09_ac13_tie_breaker(pr25, home_db, deliveries):
    a, b, c = sorted([pr25.product(variants=SOLD_OUT_VARIANT) for _ in range(3)], key=lambda item: item.id)
    for product, age in [(a, 4), (b, 2), (c, 2)]:
        deliveries.record(product.sizes["M"], 5, age=age)
    asyncio.run(deliveries.refresh(home_db.redis))
    ranked = [row["product_id"] for row in json.loads(home_db.redis.get.return_value)]
    assert [product_id for product_id in ranked if product_id in {a.id, b.id, c.id}] == [b.id, c.id, a.id]


# UC-09 AC-14: Khối bán chạy hiển thị số lượng thực tế khi còn từ 1 đến 9 sản phẩm
@pytest.mark.parametrize("count", [1, 3, 9])
def test_uc09_ac14_shows_eligible_cards(pr25, home_db, count):
    products = [pr25.product(variants=SOLD_OUT_VARIANT) for _ in range(count)]
    ineligible = pr25.product()
    home_db.cache([ineligible, *products])
    assert [card.product_id for card in home_db.home().context["home"].best_sellers] == [
        product.id for product in products
    ]


# UC-09 AC-17: Thẻ sản phẩm hiển thị giá bán thấp nhất từ các biến thể có giá > 0
def test_uc09_ac17_minimum_positive_price(pr25, home_db):
    product = pr25.product(variants=(
        ("S", None, 5), ("M", 200_000, 0), ("L", 300_000, 2),
    ))
    home_db.cache([product])
    assert card_for(home_db.home(), product).price == 200_000


# UC-09 AC-18: Hiển thị ảnh mặc định khi sản phẩm chưa có ảnh
def test_uc09_ac18_uses_placeholder_without_primary_image(pr25, home_db):
    product = pr25.product(variants=SOLD_OUT_VARIANT)
    home_db.cache([product])
    assert card_for(home_db.home(), product).image_url == "/static/images/products/placeholder.svg"


# UC-09 AC-19: Fallback khi Redis mất dữ liệu hoặc lỗi kết nối cache
def test_uc09_ac19_fallback_when_cache_empty(
    home_db, deliveries, monkeypatch, caplog, no_active_seed_products, selected_collection, isolated_home_promotions,
):
    products = [selected_collection.add(age=i) for i in range(11)]
    for index, product in enumerate(products):
        deliveries.record(product.sizes["M"], 999 - index)
    codes = [isolated_home_promotions(order=i)[1] for i in range(1, 5)]

    def assert_content(response):
        page = response.context["home"]
        assert [card.product_id for card in page.best_sellers] == [p.id for p in products[:10]]
        assert [banner.name for banner in page.collections] == [selected_collection.name]
        assert [coupon.code for coupon in page.coupons] == codes[:3]
        assert response.text.count("data-copy-code=") == 3

    catalog_redis = SimpleNamespace(get=AsyncMock(return_value=None), set=AsyncMock())
    monkeypatch.setattr(catalog_cache, "get_redis", lambda: catalog_redis)
    home_db.redis.get.return_value = None
    response = home_db.home()
    assert_content(response)
    writes = {call.args[0]: call.kwargs["ex"] for call in catalog_redis.set.await_args_list}
    assert writes.keys() == {
        catalog_cache.PRODUCTS, catalog_cache.TAXA, catalog_cache.HOME_VOUCHERS,
    }
    assert all(ttl > 0 for ttl in writes.values())
    home_db.redis.get.side_effect = RedisError("offline")
    catalog_redis.get.side_effect = RedisError("offline")
    catalog_redis.set.side_effect = RedisError("offline")
    response = home_db.home()
    assert_content(response)
    home_db.redis.set.assert_not_called()
    assert "Could not read top sellers from Redis" in caplog.text
    assert "Redis GET catalog:products failed" in caplog.text
    assert "Redis SET catalog:home_vouchers failed" in caplog.text


# UC-09 AC-23: Tồn của size chưa có giá không làm thay đổi nhãn Hết hàng
def test_uc09_ac23_unpriced_stock_does_not_remove_sold_out_label(pr25, home_db):
    product = pr25.product(variants=(*SOLD_OUT_VARIANT, ("L", None, 3)))
    home_db.cache([product])
    assert card_for(home_db.home(), product).out_of_stock


@pytest.fixture
def selected_collection(pr25, empty_home_collection_slots):
    name = f"Hè 2026 {uuid4().hex}"
    key = pr25.sql("""
        INSERT INTO catalog.collection (collection_name, collection_banner_image_url,
            collection_banner_description, collection_home_order_no)
        VALUES ($1, $2, 'Mẫu hè', 1) RETURNING collection_key
    """, name, BANNER_IMAGE)[0][0]

    def add(variants=STOCKED_VARIANT, age=0):
        product = pr25.product(variants=variants)
        pr25.sql("INSERT INTO catalog.product_collection VALUES ($1, $2)", product.key, key)
        pr25.sql("UPDATE catalog.product SET product_created_at = $2 WHERE product_key = $1",
                 product.key, datetime(2026, 1, 1, tzinfo=UTC) - timedelta(days=age))
        return product

    try:
        yield SimpleNamespace(name=name, add=add)
    finally:
        pr25.sql("DELETE FROM catalog.collection WHERE collection_key = $1", key)


def test_uc09_ac24_collection_backfills_eligible_products(pr25, home_db, selected_collection):
    invalid = selected_collection.add((("L", None, 0),))
    eligible = [selected_collection.add((("M", 200_000, 5),), age=i) for i in range(1, 5)]
    banner, = home_db.home().context["home"].collections
    assert [card.product_id for card in banner.products] == [product.id for product in eligible]
    assert pr25.sql("SELECT product_status FROM catalog.product WHERE product_key = $1", invalid.key)[0][0] == "ACTIVE"


def test_uc09_ac24_only_banner_without_valid_products(home_db, selected_collection):
    selected_collection.add(())
    block = home_db.home().text.split('id="bo-suu-tap"')[1].split("</section>")[0]
    assert f'alt="{selected_collection.name}"' in block
    assert "<article" not in block and "<a " not in block and "<button" not in block


# UC-09 AC-25: Kiểm tra trạng thái hiện hành từ Database khi render khối Bán chạy và giới hạn Top 15
def test_uc09_ac25_backfills_only_within_top_fifteen(pr25, home_db):
    top = [pr25.product(variants=STOCKED_VARIANT) for _ in range(15)]
    outside = pr25.product(variants=SOLD_OUT_VARIANT)
    home_db.cache(top)
    pr25.sql("UPDATE catalog.product SET product_status = 'INACTIVE' WHERE product_key = $1", top[0].key)
    assert [card.product_id for card in home_db.home().context["home"].best_sellers] == [
        product.id for product in top[1:11]
    ]
    pr25.sql("UPDATE catalog.product SET product_status = 'INACTIVE' WHERE product_key = ANY($1::uuid[])",
             [product.key for product in top])
    response = home_db.home()
    assert outside.id not in [card.product_id for card in response.context["home"].best_sellers]
    assert 'id="ban-chay"' not in response.text


def test_uc09_ac16_all_selected_collections_in_order(home_db, monkeypatch):
    collections = [
        catalog_cache.Collection(key=uuid4(), name=f"B{i}", banner_image=BANNER_IMAGE,
                                 banner_description=None, home_order_no=7 - i)
        for i in range(1, 7)
    ]
    monkeypatch.setattr(_common, "_storefront_taxa", AsyncMock(return_value=SimpleNamespace(collections=collections)))
    response = home_db.home()
    block = response.text.split('id="bo-suu-tap"')[1].split('<ul class="home-benefits"')[0]
    names = [item.name for item in reversed(collections)]
    assert re.findall(r'<img [^>]*alt="([^"]+)"', block) == names
    assert [parse_qs(urlsplit(item.url).query) for item in response.context["home"].collections] == [
        {"collection": [name]} for name in names
    ]
    assert "hidden" not in block and "data-carousel" not in block


# UC-09 AC-26: Bộ sưu tập không được chọn không hiển thị banner
def test_uc09_ac26_only_selected_collections_have_banners(pr25, home_db, catalog_product, empty_home_collection_slots):
    suffix = uuid4().hex
    banner, unselected = f"Hè & biển {suffix}", f"Demo {suffix}"
    catalog_product(suffix, "Bikini", "Nữ", collections=(unselected,))
    catalog_product("Demo " + suffix, "Bikini", "Nữ", collections=(unselected,))
    key = pr25.sql("""
        INSERT INTO catalog.collection (collection_name, collection_banner_image_url, collection_home_order_no)
        VALUES ($1, $2, 1) RETURNING collection_key
    """, banner, "https://images.sobie.test/sobie-collections/he-2026/he-2026.webp")[0][0]
    try:
        response = home_db.home()
        only, = response.context["home"].collections
        assert only.name == banner
        visual = response.text.split('class="home-collection__visual"')[1].split("</picture>")[0]
        assert '<source' not in visual and 'src="https://images.sobie.test/sobie-collections/he-2026/he-2026.webp"' in visual
        assert parse_qs(urlsplit(only.url).query) == {"collection": [banner]}
        assert not only.products and unselected not in response.text
        assert response.text.count('class="home-collection"') == 1

        pr25.sql("UPDATE catalog.collection SET collection_home_order_no = NULL WHERE collection_key = $1", key)
        response = home_db.home()
        assert not response.context["home"].collections
        assert 'id="bo-suu-tap"' not in response.text
    finally:
        pr25.sql("DELETE FROM catalog.collection WHERE collection_key = $1", key)


# UC-09 AC-28: Xem tất cả sản phẩm bán chạy trong tuần
def test_uc09_ac28_links_to_weekly_best_sellers(pr25, home_db):
    home_db.cache([pr25.product(variants=STOCKED_VARIANT) for _ in range(15)])
    assert f'href="{SEARCH}?best_sellers=week">Xem thêm' in unescape(home_db.home().text)
    assert home_db.client.get(f"{SEARCH}?best_sellers=week").context["total"] == 15


def test_uc09_ac29_best_sellers_prioritize_stock_within_top_fifteen(pr25, home_db):
    stocked = {2, 7, 15}
    ranked = [pr25.product(variants=STOCKED_VARIANT if i in stocked else SOLD_OUT_VARIANT) for i in range(1, 16)]
    home_db.cache(ranked)
    cards = home_db.home().context["home"].best_sellers
    assert [(card.product_id, card.out_of_stock) for card in cards] == [
        (ranked[i - 1].id, i not in stocked) for i in [2, 7, 15, 1, 3, 4, 5, 6, 8, 9]
    ]


def test_uc09_ac37_zero_threshold_on_ticket_and_bar(home_db, monkeypatch):
    coupon = schemas.HomeCoupon("HE", Decimal("10.00"), 0)
    monkeypatch.setattr(home, "get_home_coupons", AsyncMock(return_value=(coupon,)))
    html = home_db.home().text
    for block in (html.split("<header")[0], html.split('id="uu-dai"')[1].split("</aside>")[0]):
        assert "HE" in block and "Giảm 10%" in block and "cho đơn từ" not in block


def test_uc09_ac45_gender_only(home_db):
    html = home_db.home().text
    tiles = html.split('id="danh-muc"')[1].split("</nav>")[0]
    for slug in ("nu", "nam", "tre-em"):
        assert f'/sobie-hinh-danh-muc/trang-chu-{slug}.webp"' in tiles
    for links in (re.findall(r'href="([^"]+)"', tiles), re.findall(r'href="([^"]+)" data-gender=', html)):
        assert [(urlsplit(url).path, parse_qs(unescape(urlsplit(url).query))) for url in links] == [
            (SEARCH, {"gender": [gender]}) for gender in ("Nữ", "Nam", "Trẻ em")
        ]


def test_uc09_ac51_single_scrollable_track(pr25, home_db):
    home_db.cache([pr25.product(variants=STOCKED_VARIANT) for _ in range(10)])
    block = home_db.home().text.split('id="best-sellers"')[1].split("</section>")[0]
    assert 'tabindex="0"' in block and block.count('<article class="home-card ') == 10
    assert "data-carousel-prev" in block and "data-carousel-next" in block


def test_uc09_ac53_two_cards_and_link(home_db, selected_collection):
    products = [selected_collection.add(age=i) for i in range(2)]
    response = home_db.home()
    banner, = response.context["home"].collections
    block = response.text.split('id="bo-suu-tap"')[1].split("</section>")[0]
    assert f'href="{banner.url}">Xem bộ sưu tập' in block
    assert parse_qs(urlsplit(banner.url).query) == {"collection": [selected_collection.name]}
    assert block.count("<article") == 2 and all(item.url in block for item in products)


def test_uc09_ac55_collection_rank(home_db, selected_collection):
    selected_collection.add(SOLD_OUT_VARIANT)
    products = [selected_collection.add(age=i) for i in [1, 1, 2, 3]]
    banner, = home_db.home().context["home"].collections
    assert [card.product_id for card in banner.products] == [
        *sorted(item.id for item in products[:2]), products[2].id, products[3].id
    ]


def test_uc09_ac56_banner_alt_only(home_db, selected_collection):
    selected_collection.add()
    block = home_db.home().text.split('class="home-collection__visual"')[1].split("</div>")[0]
    assert f'alt="{selected_collection.name}"' in block
    assert f'src="{BANNER_IMAGE}"' in block
    mobile = BANNER_IMAGE.replace("__pc.webp", "__mobile.webp")
    assert f'<source media="(max-width: 760px)" srcset="{mobile}"' in block
    assert selected_collection.name not in re.sub("<[^>]+>", "", block) and "Mẫu hè" not in block


def test_uc09_ac57_four_benefits(home_db):
    block = home_db.home().text.split('class="home-benefits"')[1].split("</ul>")[0]
    assert re.findall("<strong>(.*?)</strong>(.*?)</span>", block) == [
        ("Giao hàng toàn quốc", "Nhanh chóng, an toàn"), ("Chính hãng SOBIE", "Chất lượng đảm bảo"),
        ("Đổi trả linh hoạt", "Trong 7 ngày"), ("Thanh toán tiện lợi", "Nhiều hình thức"),
    ]


def _assert_weekly_pages(home_db, expected, **filters):
    for page, offset in enumerate(range(0, len(expected), 12), start=1):
        params = {"best_sellers": "week", **filters}
        if page > 1:
            params["page"] = page
        response = home_db.client.get(SEARCH, params=params)
        assert response.status_code == 200
        assert response.context["total"] == len(expected)
        assert [item.product_id for item in response.context["items"]] == [
            product.id for product in expected[offset:offset + 12]
        ]
        assert 'name="best_sellers" value="week"' in response.text


# UC-11 AC-25: Lọc sản phẩm bán chạy trong tuần
def test_uc11_ac25_best_sellers_week_top15(pr25, home_db, deliveries):
    ranked = [pr25.product(variants=STOCKED_VARIANT) for _ in range(16)]
    for index, product in enumerate(ranked):
        deliveries.record(product.sizes["M"], 999 - index)
    asyncio.run(deliveries.refresh(home_db.redis))
    _assert_weekly_pages(home_db, ranked[:15])

    pr25.sql("UPDATE catalog.product SET product_status = 'INACTIVE' WHERE product_key = $1", ranked[1].key)
    pr25.sql("UPDATE catalog.variant SET variant_sell_price = NULL WHERE variant_product_key = $1", ranked[3].key)
    _assert_weekly_pages(home_db, [ranked[0], ranked[2], *ranked[4:15]])
    pr25.sql("UPDATE catalog.product SET product_description = 'weeklymatch' WHERE product_key = ANY($1::uuid[])",
             [ranked[2].key, ranked[15].key])
    _assert_weekly_pages(home_db, [ranked[2]], q="weeklymatch", sort="name_asc")
    excluded = home_db.client.get(SEARCH, params={"best_sellers": "week", "q": ranked[15].name, "sort": "name_asc"})
    assert excluded.context["total"] == 0
    assert 'name="best_sellers" value="week"' in excluded.text


# UC-11 AC-30: Bán chạy trong tuần ưu tiên còn hàng trong top 15
def test_uc11_ac30_weekly_stock_order_stays_within_top_fifteen(pr25, home_db):
    ranked = [pr25.product(variants=(("M", 100_000, 0),))]
    ranked.extend(pr25.product(variants=(("M", price, 5),)) for price in range(240_000, 100_000, -10_000))
    home_db.cache(ranked)
    _assert_weekly_pages(home_db, [*ranked[1:], ranked[0]])
    _assert_weekly_pages(home_db, [*reversed(ranked[1:]), ranked[0]], sort="price_asc")

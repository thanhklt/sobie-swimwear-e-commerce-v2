from contextlib import asynccontextmanager
from datetime import UTC, datetime
from io import BytesIO
from unittest.mock import AsyncMock, call
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from redis.exceptions import RedisError
from sqlmodel import select

from app.main import app
from app.modules.catalog import cache, models
from app.modules.catalog.services import products
from app.database.dependencies import get_session_factory
from app.modules.reporting import facade as reporting
from app.modules.reporting.schemas import TopSeller


SEARCH = "/products"
STAFF = "/portal/catalog"
HTML = {"Accept": "text/html"}


class CatalogRedis:
    def __init__(self):
        self.data = {}
        self.ttls = {}

    async def get(self, key):
        return self.data.get(key)

    async def set(self, key, value, *, ex):
        self.data[key] = value
        self.ttls[key] = ex

    async def delete(self, *keys):
        for key in keys:
            self.data.pop(key, None)
            self.ttls.pop(key, None)


@pytest.fixture
def redis(monkeypatch):
    fake = CatalogRedis()
    monkeypatch.setattr(cache, "get_redis", lambda: fake)
    return fake


# UC-11 AC-14: Tìm kiếm từ danh sách Redis và giữ HTTP header
@pytest.mark.parametrize("hx", [False, True])
def test_uc11_ac14_search_reads_product_list_from_cache(redis, monkeypatch, hx):
    @asynccontextmanager
    async def session():
        yield None

    category = cache.Taxon(key=uuid4(), name="Bikini")
    gender = cache.Taxon(key=uuid4(), name="Nữ")
    size = cache.Taxon(key=uuid4(), name="M")
    product = cache.Product(
        product_key=uuid4(), product_id="SP-0100", product_name="Bikini hoa nhí", product_description=None,
        product_created_at=datetime.now(UTC), image=None, categories=[category], gender=gender, collections=[],
        size_keys={size.key}, sellable_size_keys={size.key}, min_price=300_000, max_price=300_000,
        discount_percent=None, out_of_stock=False,
        variants=[cache.CardVariant(variant_key=uuid4(), size_name=size.name, in_stock=True)],
    )
    redis.data[cache.PRODUCTS] = cache.PRODUCT_LIST.dump_json([product])
    redis.data[cache.TAXA] = cache.TAXONOMIES.dump_json(cache.Taxa(
        categories=[category], genders=[gender], sizes=[size], collections=[], navigation=(),
    ))
    monkeypatch.setitem(app.dependency_overrides, get_session_factory, lambda: session)
    headers = HTML | ({"HX-Request": "true"} if hx else {})
    with TestClient(app, base_url="https://testserver") as client:
        response = client.get(SEARCH, params={"q": "bikini"}, headers=headers)
    assert response.status_code == 200
    assert product.product_name in response.text
    assert response.headers["Cache-Control"] == "private, no-cache"
    assert "ETag" not in response.headers


# UC-11 AC-27: Nhân viên thay đổi sản phẩm làm mới danh sách cache
def test_uc11_ac27_staff_change_deletes_cache(pr25, redis, monkeypatch):
    # Mô phỏng kiểm tra phiếu nhập chưa triển khai: sản phẩm chưa có phiếu CONFIRMED.
    monkeypatch.setattr(products, "_require_editable", AsyncMock())
    product = pr25.product(variants=(("M", 300_000, 1),))
    gender = pr25.sql("""
        SELECT product_gender_key FROM catalog.product WHERE product_key = $1
    """, product.key)[0][0]
    client = pr25.staff_client()
    before = client.get(SEARCH, params={"q": product.name}, headers=HTML)
    assert before.status_code == 200 and product.name in before.text
    assert redis.ttls[cache.PRODUCTS] == 3600

    new_name = f"Tên mới {uuid4().hex}"
    written = client.post(f"{STAFF}/products/{product.key}/edit", headers=pr25.origin, data={
        "name": new_name, "description": product.description, "gender_key": str(gender),
        "category_key": str(product.category_key),
    })
    assert written.status_code == 303
    assert cache.PRODUCTS not in redis.data
    after = client.get(SEARCH, params={"q": new_name}, headers=HTML)
    assert after.status_code == 200 and new_name in after.text
    assert redis.ttls[cache.PRODUCTS] == 3600
    cached = cache.PRODUCT_LIST.validate_json(redis.data[cache.PRODUCTS])
    assert next(row for row in cached if row.product_key == product.key).product_name == new_name


# UC-11 AC-28: Tìm kiếm dùng DB khi Redis lỗi
@pytest.mark.parametrize("operation", ["get", "set"])
def test_uc11_ac28_redis_down_falls_back_to_db(pr25, redis, monkeypatch, caplog, operation):
    monkeypatch.setattr(redis, operation, AsyncMock(side_effect=RedisError("offline")))
    product = pr25.product(variants=(("M", 300_000, 1),))
    response = pr25.client().get(SEARCH, params={"q": product.name}, headers=HTML)
    assert response.status_code == 200
    assert product.name in response.text
    assert f"Redis {operation.upper()} catalog:products failed" in caplog.text


# UC-14 AC-26: Xử lý lỗi xóa key Redis sau khi commit DB thành công
def test_uc14_ac26_delete_failure_preserves_committed_status(pr25, redis, monkeypatch, caplog):
    # Mô phỏng sản phẩm chưa có phiếu CONFIRMED trong phần kiểm tra chưa triển khai.
    monkeypatch.setattr(products, "_require_editable", AsyncMock())
    product = pr25.product(variants=(("M", 300_000, 1),))
    monkeypatch.setattr(reporting, "get_top_sellers", AsyncMock(
        return_value=[TopSeller(product_id=product.id, quantity=10)],
    ))
    client = pr25.staff_client()
    assert product.name in client.get(SEARCH, params={"q": product.name}, headers=HTML).text
    original = redis.data[cache.PRODUCTS]
    delete = AsyncMock(side_effect=RedisError("offline"))
    monkeypatch.setattr(redis, "delete", delete)
    response = client.post(f"{STAFF}/products/{product.key}/status", headers=pr25.origin, data={"status": "INACTIVE"})
    assert response.status_code == 303
    assert pr25.sql("SELECT product_status FROM catalog.product WHERE product_key = $1", product.key)[0][0] == "INACTIVE"
    assert delete.await_args_list == [call(cache.PRODUCTS, cache.TAXA)] * 4  # 1 lần đầu, 3 lần thử lại
    assert "Redis DEL catalog:products, catalog:taxa failed" in caplog.text
    assert redis.data[cache.PRODUCTS] == original
    assert product.name in client.get(SEARCH, params={"q": product.name}, headers=HTML).text
    assert client.get(product.url, headers=HTML).status_code == 404
    assert not client.get("/", headers=HTML).context["home"].best_sellers
    redis.data.pop(cache.PRODUCTS)
    refreshed = client.get(SEARCH, params={"q": product.name}, headers=HTML)
    assert refreshed.status_code == 200 and not refreshed.context["items"]


# UC-17 AC-20: Xóa cache storefront sau commit cập nhật phân loại
def test_uc17_ac20_taxonomy_change_deletes_cache_after_commit(pr25, redis, monkeypatch, r2):
    banner = BytesIO()
    Image.new("RGB", (4, 3), "white").save(banner, format="PNG")
    redis.data.update({cache.PRODUCTS: b"[]", cache.TAXA: b"{}"})
    name = f"Bộ sưu tập {uuid4().hex}"
    original_delete = redis.delete

    async def delete_after_commit(*keys):
        async with pr25.sessions() as db:
            key = (await db.exec(select(models.Collection.collection_key).where(
                models.Collection.collection_name == name,
            ))).one()
        assert key
        await original_delete(*keys)

    monkeypatch.setattr(redis, "delete", delete_after_commit)
    try:
        response = pr25.staff_client().post(
            f"{STAFF}/taxonomy/collections", headers=pr25.origin, data={"name": name, "size_type": "APPAREL"},
            files={"banner_image": ("banner.png", banner.getvalue(), "image/png")},
        )
        assert response.status_code == 303
        assert not redis.data
    finally:
        pr25.sql("DELETE FROM catalog.collection WHERE collection_name = $1", name)


# UC-17 AC-24: Xử lý lỗi Redis sau khi cơ sở dữ liệu đã commit thành công
def test_uc17_ac24_redis_delete_failure_preserves_taxonomy(pr25, redis, monkeypatch, caplog):
    delete = AsyncMock(side_effect=RedisError("offline"))
    monkeypatch.setattr(redis, "delete", delete)
    name = f"Kính bơi {uuid4().hex}"
    try:
        response = pr25.staff_client().post(f"{STAFF}/taxonomy/categories", headers=pr25.origin, data={"name": name, "size_type": "APPAREL"})
        assert response.status_code == 303
        assert pr25.sql("SELECT category_key FROM catalog.category WHERE category_name = $1", name)
        assert delete.await_args_list == [call(cache.TAXA, cache.PRODUCTS)] * 4  # 1 lần đầu, 3 lần thử lại
        assert "Redis DEL catalog:taxa, catalog:products failed" in caplog.text
    finally:
        pr25.sql("DELETE FROM catalog.category WHERE category_name = $1", name)


def _weekly_ranking(monkeypatch, ranked):
    monkeypatch.setattr(reporting, "get_top_sellers", AsyncMock(return_value=[
        TopSeller(product_id=item.id, quantity=100 - index) for index, item in enumerate(ranked)
    ]))


def _weekly_page(client, expected, page, **filters):
    params = {"best_sellers": "week", "page": page, **filters}
    response = client.get(SEARCH, params=params, headers=HTML)
    assert response.status_code == 200
    assert response.context["total"] == len(expected)
    offset = (page - 1) * 12
    assert [card.product_id for card in response.context["items"]] == [
        item.id for item in expected[offset:offset + 12]
    ]
    assert 'name="best_sellers" value="week"' in response.text
    if len(expected) > 12:
        assert 'best_sellers=week' in response.text


# UC-11 AC-25: Không bù từ ngoài top 15 khi sản phẩm ngừng bán hoặc mất giá bán.
def test_uc11_ac25_weekly_top_fifteen(pr25, monkeypatch):
    ranked = [
        pr25.product(variants=(("M", 100_000 if rank in (3, 16) else 300_000, 1),))
        for rank in range(1, 17)
    ]
    _weekly_ranking(monkeypatch, ranked)
    client = pr25.client()
    for page in (1, 2):
        _weekly_page(client, ranked[:15], page)

    pr25.sql("UPDATE catalog.product SET product_status = 'INACTIVE' WHERE product_key = $1", ranked[1].key)
    pr25.sql("UPDATE catalog.variant SET variant_sell_price = NULL WHERE variant_key = $1", ranked[3].sizes["M"])
    eligible = [ranked[0], ranked[2], *ranked[4:15]]
    for page in (1, 2):
        _weekly_page(client, eligible, page)
    _weekly_page(client, [ranked[2]], 1, max_price=100_000, sort="name_asc")
    _weekly_page(client, [], 1, q=ranked[15].name)


# UC-11 AC-30: Hạng 1 hết hàng luôn đứng cuối trang 2, kể cả khi rẻ nhất.
def test_uc11_ac30_weekly_stock_before_pagination(pr25, monkeypatch):
    ranked = [pr25.product(variants=(("M", 100_000, 0),))]
    ranked.extend(pr25.product(variants=(("M", price, 1),)) for price in range(340_000, 200_000, -10_000))
    _weekly_ranking(monkeypatch, ranked)
    client = pr25.client()
    for page in (1, 2):
        _weekly_page(client, [*ranked[1:], ranked[0]], page)
        _weekly_page(client, ranked[::-1], page, sort="price_asc")

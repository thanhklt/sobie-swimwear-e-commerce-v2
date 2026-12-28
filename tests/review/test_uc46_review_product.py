import asyncio
import os
import re
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock
from urllib.parse import parse_qs, urlsplit
from uuid import UUID, uuid4

import asyncpg
import pytest

from app.modules.catalog import cache
from app.modules.catalog.repository import products
from app.modules.review.repository import reviews


@pytest.fixture
def shop(pr25):
    a = pr25.product(variants=[("S", 100000, 5), ("M", 100000, 5)])
    x = pr25.customer()
    orders = []
    accounts = []

    def browser(account=None):
        client = pr25.client(account)
        client.headers.update(pr25.origin)
        return client

    def order(owner=x, *, status="DELIVERED", sizes=None, days=0):
        sizes = sizes or [a.sizes["S"]]
        code = uuid4().hex[:8].upper()
        key = pr25.sql("""
            INSERT INTO ordering."order" (order_account_key, order_code, order_status, order_payment_key,
                order_customer_name, order_customer_phone_number, order_customer_house_number,
                order_customer_ward, order_customer_city, order_shipping_fee, order_total_price,
                order_created_date, order_updated_date)
            SELECT $1, $2, $3, payment_key, 'Khách', '0900000000', '12', 'Phường A', 'Hà Nội',
                0, $4, now() - $5::int * interval '1 day', now() - $5::int * interval '1 day'
            FROM ordering.payment WHERE payment_name='COD' RETURNING order_key
        """, owner.key, code, status, 100000 * len(sizes), days)[0][0]
        orders.append(key)
        if days:
            pr25.sql("""
                INSERT INTO ordering.order_status_history (order_status_history_order_key,
                    order_status_history_from_value, order_status_history_to_value,
                    order_status_history_source, order_status_history_changed_time)
                VALUES ($1, 'SHIPPING', 'DELIVERED', 'SHIPPING_SIMULATOR', now() - $2::int * interval '1 day')
            """, key, days)
        for size in sizes:
            pr25.sql("""
                INSERT INTO ordering.order_detail (order_detail_order_key, order_detail_variant_key,
                    order_detail_quantity, order_detail_unit_price, order_detail_net_amount, order_detail_cost_price)
                VALUES ($1, $2, 1, 100000, 100000, 50000)
            """, key, size)
        path = f"/account/orders/{code}"
        return SimpleNamespace(key=key, path=path, url=f"{path}{a.url}/reviews/new", owner=owner)

    def named_customer(prefix, name):
        key = UUID(prefix + uuid4().hex[8:])
        pr25.sql("""
            INSERT INTO identity.account (account_key, account_id, account_name, account_email,
                account_role_key, account_hash_password)
            SELECT $1, $2, $3, $4, account_role_key, account_hash_password
            FROM identity.account WHERE account_key=$5
        """, key, f"KH-20261227-{key.int % 10000:04}", name, f"{key}@example.com", x.key)
        accounts.append(key)
        return SimpleNamespace(key=key)

    try:
        yield SimpleNamespace(a=a, x=x, order=order, named_customer=named_customer, client=browser(x),
                              sql=pr25.sql, customer=pr25.customer, browser=browser)
    finally:
        pr25.sql("DELETE FROM review.review WHERE review_order_key=ANY($1::uuid[])", orders)
        pr25.sql('DELETE FROM ordering."order" WHERE order_key=ANY($1::uuid[])', orders)
        pr25.sql("DELETE FROM identity.account WHERE account_key=ANY($1::uuid[])", accounts)


def _rows(shop):
    return shop.sql("""
        SELECT review_rating, review_comment, review_status, review_order_key, review_account_key,
               review_created_at, review_key FROM review.review WHERE review_product_key=$1 ORDER BY review_rating
    """, shop.a.key)


def _state(shop, ratings, score):
    rows = _rows(shop)
    assert [r[0] for r in rows] == ratings
    assert shop.sql("SELECT product_total_score_review FROM catalog.product WHERE product_key=$1",
                    shop.a.key)[0][0] == Decimal(score)
    return rows


def _public(shop, client=None):
    page = (client or shop.browser()).get(shop.a.url)
    assert page.status_code == 200
    return page.text.split('<section class="product-reviews"', 1)[1].split("</section>", 1)[0]


def _send(client, order, stars, expected=303, comment=""):
    response = client.post(order.url, data={"rating": stars, "comment": comment})
    assert response.status_code == expected
    assert response.headers["cache-control"] == "no-store"
    if expected == 303:
        assert response.headers["location"] == order.path + "?reviewed=1"
    return response


# UC-46 AC-1: Một nút mỗi sản phẩm
def test_uc46_ac1_product_links(shop, pr25):
    b = pr25.product(variants=[("S", 100000, 5)])
    d = shop.order(sizes=[*shop.a.sizes.values(), b.sizes["S"]])
    other = shop.order()
    b_url = f"{d.path}{b.url}/reviews/new"
    page = shop.client.get(d.path)
    assert page.status_code == 200
    assert sorted(re.findall(r'href="([^"]+/reviews/new)"', page.text)) == sorted([d.url, b_url])
    product = shop.client.get(shop.a.url)
    assert product.status_code == 200
    assert "/reviews/new" not in product.text and 'name="rating"' not in product.text
    result = _send(shop.client, d, 4)
    assert "Đã gửi đánh giá." in shop.client.get(result.headers["location"]).text
    for order in (d, other):
        page = shop.client.get(order.path)
        assert page.status_code == 200 and order.url not in page.text
        assert shop.client.get(order.url).status_code == 409
        _send(shop.client, order, 4, 409)
    form = shop.client.get(b_url)
    assert form.status_code == 200 and form.headers["cache-control"] == "no-store"
    assert form.text.count('name="rating"') == 5
    assert not re.search(r'<input[^>]*name="rating"[^>]*checked', form.text)
    assert re.search(r'<textarea[^>]*name="comment"[^>]*>\s*</textarea>', form.text)


# UC-46 AC-2: Hiện ngay, không giới hạn thời gian
def test_uc46_ac2_old_order(shop):
    d = shop.order(days=730)
    _send(shop.client, d, 1)
    assert _state(shop, [1], "1.0")[0][:5] == (1, None, "VISIBLE", d.key, shop.x.key)
    html = _public(shop)
    assert ">1,0<" in html and "1 lượt đánh giá" in html and "review-comment" not in html


# UC-46 AC-3: Kiểm tra đơn tại server
def test_uc46_ac3_order_access(shop, pr25):
    d = shop.order()
    for url in (d.url.replace(d.path, "/account/orders/ZZZZZZZZ"), shop.order(shop.customer()).url,
                d.url.replace(shop.a.url, pr25.product().url)):
        response = shop.client.post(url, data={"rating": 5})
        assert response.status_code == 404 and "Không tìm thấy sản phẩm trong đơn hàng" in response.text
    _state(shop, [], 0)


@pytest.mark.parametrize("status", ["SHIPPING", "DELIVERY_FAILED", "CANCELLED"])
# UC-46 AC-4: Sai trạng thái
def test_uc46_ac4_status(shop, status):
    d = shop.order(status=status)
    page = shop.client.get(d.path)
    assert page.status_code == 200 and "/reviews/new" not in page.text
    assert "Chỉ đánh giá được khi đơn đã giao thành công." in _send(shop.client, d, 5, 409).text
    _state(shop, [], 0)


# UC-46 AC-5: Sao bắt buộc và nguyên
def test_uc46_ac5_rating(shop):
    d = shop.order()
    for value in (None, "0", "1.5", "6", "5.0", " 5"):
        response = shop.client.post(d.url, data={} if value is None else {"rating": value})
        assert response.status_code == 400 and 'id="rating-error"' in response.text
    _state(shop, [], 0)


@pytest.mark.parametrize("comment", [" " + "a"*998 + " ", "a"*998 + "\r\nb"])
# UC-46 AC-6: Giới hạn nhận xét
def test_uc46_ac6_comment(shop, comment):
    d = shop.order()
    invalid = " " + "a"*999 + " "
    assert invalid in _send(shop.client, d, 5, 400, invalid).text
    for field in ("image", "comment", "rating"):
        response = shop.client.post(d.url, data={"rating": "5"}, files={field: ("a.png", b"image", "image/png")})
        assert response.status_code == 400 and "không kèm ảnh" in response.text
    response = shop.client.post(d.url, data={"rating": "5"}, files=[
        ("comment", ("a.png", b"image", "image/png")), ("comment", (None, "Văn bản")),
    ])
    assert response.status_code == 400 and "không kèm ảnh" in response.text
    assert "ký tự không hợp lệ" in _send(shop.client, d, 5, 400, "a\x00b").text
    assert shop.client.post(d.url, data={"rating": "5", "extra": "x"}).status_code == 400
    _state(shop, [], 0)
    _send(shop.client, d, 5, comment=comment)
    assert _state(shop, [5], 5)[0][1] == comment.replace("\r\n", "\n")


# UC-46 AC-7: Không có nhận xét
def test_uc46_ac7_blank(shop):
    _send(shop.client, shop.order(), 3, comment="     ")
    assert _state(shop, [3], 3)[0][1] is None


# UC-46 AC-8: Bảo vệ tên và nội dung
def test_uc46_ac8_public_identity(shop):
    customers = [shop.named_customer("3f9a1c7e", "Nguyệt"), shop.named_customer("ab123456", "Lê Minh Khuê")]
    for person in customers:
        _send(shop.browser(person), shop.order(person), 5, comment="<b>Đẹp</b>")
    for client in (shop.browser(), shop.client):
        page = client.get(shop.a.url)
        assert page.status_code == 200
        html = page.text
        for person in customers:
            assert str(person.key)[:8] in html and str(person.key) not in html
        assert "Nguyệt" not in html and "Lê Minh Khuê" not in html
        assert html.count("&lt;b&gt;Đẹp&lt;/b&gt;") == 2 and "<b>Đẹp" not in html


def _race(shop, first, second):
    # Khởi tạo dialect của engine pr25 trước khi hai event loop cùng truy cập.
    assert shop.client.get(shop.a.url).status_code == 200
    calls = [(shop.browser(d.owner), d.url, stars) for d, stars in (first, second)]

    async def run(pool):
        conn = await asyncpg.connect(os.environ["UC01_TEST_DATABASE_URL"])
        try:
            async with conn.transaction():
                assert await conn.fetchval(
                    "SELECT product_key FROM catalog.product WHERE product_key=$1 FOR UPDATE", shop.a.key
                ) == shop.a.key
                futures = [pool.submit(client.post, url, data={"rating": stars}) for client, url, stars in calls]
                async with asyncio.timeout(10):
                    while True:
                        await conn.execute("SELECT pg_stat_clear_snapshot()")
                        waiting = await conn.fetchval("""
                            SELECT count(*) FROM pg_stat_activity
                            WHERE datname=current_database() AND wait_event_type='Lock'
                              AND query ILIKE '%FROM catalog.product %FOR UPDATE%'
                        """)
                        if waiting == 2:
                            break
                        for future in futures:
                            if future.done():
                                pytest.fail(f"POST kết thúc trước khi khóa: {future.result().status_code}")
            return [future.result().status_code for future in futures]
        finally:
            await conn.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        return asyncio.run(run(pool))


@pytest.mark.parametrize("constraint_only", [False, True])
# UC-46 AC-9: Gửi trùng
def test_uc46_ac9_duplicate(shop, monkeypatch, constraint_only):
    d = shop.order(sizes=list(shop.a.sizes.values()))
    if constraint_only:
        monkeypatch.setattr(reviews, "read_a_review_exists", AsyncMock(return_value=False))
    assert sorted(_race(shop, (d, 5), (d, 5))) == [303, 409]
    _send(shop.client, d, 5, 409)
    _state(shop, [5], 5)


# UC-46 AC-10: Mua lại không được đánh giá thêm
def test_uc46_ac10_repurchase(shop):
    _send(shop.client, shop.order(), 5)
    d = shop.order()
    page = shop.client.get(d.path)
    assert page.status_code == 200 and "/reviews/new" not in page.text
    _send(shop.client, d, 4, 409)
    _state(shop, [5], 5)


def _immutable(client, d, stars, status):
    for method in ("PUT", "PATCH", "DELETE"):
        assert client.request(method, d.url, data={"rating": stars}).status_code == 405
    _send(client, d, stars, status)


# UC-46 AC-11: Không cho sửa hoặc xóa đánh giá đã tạo
def test_uc46_ac11_immutable(shop):
    d = shop.order(days=730)
    _send(shop.client, d, 2)
    shop.sql("UPDATE review.review SET review_created_at=now()-interval '730 days' WHERE review_order_key=$1", d.key)
    before = _rows(shop)
    _immutable(shop.client, d, 5, 409)
    assert _state(shop, [2], 2) == before


# UC-46 AC-12: Quyền sở hữu
def test_uc46_ac12_owner(shop):
    d = shop.order()
    _send(shop.client, d, 4)
    before = _rows(shop)
    _immutable(shop.browser(shop.customer()), d, 1, 404)
    assert _state(shop, [4], 4) == before


# UC-46 AC-15: Không được viết lại khi bị ẩn
def test_uc46_ac15_hidden(shop):
    d = shop.order()
    _send(shop.client, d, 4, comment="Nội dung bị ẩn")
    shop.sql("UPDATE review.review SET review_status='HIDDEN' WHERE review_order_key=$1", d.key)
    shop.sql("UPDATE catalog.product SET product_total_score_review=0 WHERE product_key=$1", shop.a.key)
    for order in (d, shop.order()):
        _send(shop.client, order, 3, 409)
        page = shop.client.get(order.path)
        assert page.status_code == 200 and "/reviews/new" not in page.text
    assert _state(shop, [4], 0)[0][2] == "HIDDEN"
    html = _public(shop)
    assert "Chưa có đánh giá nào" in html and "Nội dung bị ẩn" not in html and "review-summary" not in html


# UC-46 AC-16: Hết phiên
def test_uc46_ac16_expired(shop):
    d = shop.order()
    shop.sql("""UPDATE identity.session SET session_created_at=now()-interval '2 hours',
                session_last_seen_at=now()-interval '2 hours', session_expires_at=now()-interval '1 hour'
                WHERE session_account_key=$1""", shop.x.key)
    response = shop.client.post(d.url, data={"rating": 5})
    assert response.status_code == 303
    location = urlsplit(response.headers["location"])
    assert location.path == "/login" and parse_qs(location.query) == {"return_url": [d.path]}
    _state(shop, [], 0)


def _redis(monkeypatch):
    redis = AsyncMock()
    redis.get.return_value = None
    monkeypatch.setattr(cache, "get_redis", lambda: redis)
    return redis


# UC-46 AC-17: Rollback
def test_uc46_ac17_rollback(shop, monkeypatch):
    _send(shop.client, shop.order(), 4)
    before = _rows(shop)
    redis = _redis(monkeypatch)
    update = products.update_a_product_review_score

    async def overflow(db, product_key, score):
        await update(db, product_key, Decimal("10.0"))

    monkeypatch.setattr(products, "update_a_product_review_score", overflow)
    y = shop.customer()
    response = _send(shop.browser(y), shop.order(y), 2, 500, "Còn nguyên")
    assert "Không lưu được đánh giá. Vui lòng thử lại." in response.text and "Còn nguyên" in response.text
    assert _state(shop, [4], 4) == before
    redis.delete.assert_not_called()


# UC-46 AC-18: Redis lỗi
def test_uc46_ac18_redis(shop, monkeypatch, caplog):
    redis = _redis(monkeypatch)
    redis.delete.side_effect = RuntimeError("DEL failed")
    with caplog.at_level("WARNING", logger=cache.__name__):
        _send(shop.client, shop.order(), 5)
    assert redis.delete.await_count == 4
    for call in redis.delete.await_args_list:
        assert sorted(call.args) == ["catalog:home_reviews", "catalog:products", "promotion:offers_page"]
    warnings = [r for r in caplog.records if r.name == cache.__name__ and r.levelname == "WARNING"]
    assert len(warnings) == 1 and "Redis DEL" in warnings[0].getMessage()
    _state(shop, [5], 5)
    html = _public(shop)
    assert ">5,0<" in html and "1 lượt đánh giá" in html


# UC-46 AC-19: Làm tròn một lần khi lưu
def test_uc46_ac19_rounding(shop):
    for i in range(19):
        owner = shop.customer()
        d = shop.order(owner)
        shop.sql("""
            INSERT INTO review.review (review_order_key, review_account_key, review_product_key,
                review_rating, review_comment, review_created_at)
            VALUES ($1, $2, $3, $4, $5, now() - $6::int * interval '1 minute')
        """, d.key, owner.key, shop.a.key, 5 if i == 0 else 4, f"Lượt {i}", 19-i)
    _send(shop.client, shop.order(), 4, comment="Lượt 19")
    _state(shop, [4]*19 + [5], "4.1")
    html = _public(shop)
    assert ">4,1<" in html and "20 lượt đánh giá" in html
    assert html.count('class="review-row"') == 3
    assert re.findall(r'Lượt (\d+)', html) == ["19", "18", "17"]
    y = shop.customer()
    _send(shop.browser(y), shop.order(y), 4)
    _state(shop, [4]*20 + [5], "4.0")
    html = _public(shop)
    assert ">4,0<" in html and "21 lượt đánh giá" in html


# UC-46 AC-20: Sản phẩm đã Ngừng bán
def test_uc46_ac20_inactive(shop):
    d = shop.order()
    shop.sql("UPDATE catalog.product SET product_status='INACTIVE' WHERE product_key=$1", shop.a.key)
    assert d.url in shop.client.get(d.path).text
    response = _send(shop.client, d, 4)
    assert shop.client.get(response.headers["location"]).status_code == 200
    _state(shop, [4], 4)
    assert shop.client.get(shop.a.url).status_code == 404


# UC-46 AC-21: Gửi đồng thời từ hai đơn
def test_uc46_ac21_two_orders(shop):
    orders = [shop.order(), shop.order()]
    codes = _race(shop, (orders[0], 5), (orders[1], 4))
    assert sorted(codes) == [303, 409]
    winner = codes.index(303)
    rating = [5, 4][winner]
    assert _state(shop, [rating], rating)[0][3] == orders[winner].key


# UC-46 AC-22: Hai khách đánh giá đồng thời
def test_uc46_ac22_two_customers(shop):
    _send(shop.client, shop.order(), 5)
    y, z = shop.customer(), shop.customer()
    assert _race(shop, (shop.order(y), 4), (shop.order(z), 4)) == [303, 303]
    rows = _state(shop, [4, 4, 5], "4.3")
    assert {row[4] for row in rows} == {shop.x.key, y.key, z.key}
    assert ">4,3<" in _public(shop)

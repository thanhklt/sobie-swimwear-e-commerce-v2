import re
from datetime import UTC, datetime
from io import BytesIO
from tempfile import SpooledTemporaryFile
from types import SimpleNamespace
from unittest.mock import AsyncMock
from urllib.parse import parse_qs, urlencode, urlsplit
from uuid import uuid4

import pytest
from PIL import Image
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import select

from app.modules.catalog import cache, gallery_storage, models
from app.modules.catalog.repository import taxonomy as catalog_repository
from app.modules.catalog.services import taxonomy as service


COLLECTIONS = "/portal/catalog/taxonomy/collections"
HOME_ORDER = f"{COLLECTIONS}/home-order"


def _image(fmt, color):
    data = BytesIO()
    Image.new("RGB", (4, 3), color).save(data, format=fmt)
    return data.getvalue()


PNG = _image("PNG", "white")
JPEG = _image("JPEG", "black")


def _pixels(r2, key):
    with Image.open(BytesIO(r2.objects[key][0])) as image:
        assert image.format == "WEBP" and image.size == (4, 3)
        return image.convert("RGB").tobytes()


# UC-17 AC-3: Chuẩn hóa khoảng trắng đầu/cuối và gom khoảng trắng nội bộ
# UC-17 AC-5: Thêm bộ sưu tập thành công
# UC-17 AC-29: Tạo, thay và giữ ảnh banner bộ sưu tập
@pytest.mark.parametrize("format_name", ["JPEG", "WEBP"])
def test_uc17_ac3_ac5_ac29_collection_banner_create_edit(pr25, monkeypatch, r2, format_name):
    replacement = JPEG if format_name == "JPEG" else _image("WEBP", "black").ljust(5 * 1024 * 1024, b"x")
    monkeypatch.setattr(SpooledTemporaryFile, "rollover", lambda self: pytest.fail("Banner ghi xuống đĩa"))
    suffix = uuid4().hex
    name = f"Banner {suffix}"
    client = pr25.staff_client()
    response = client.post(
        COLLECTIONS, headers=pr25.origin,
        data={"name": f"  Banner   {suffix}  ", "banner_description": "Mô tả mùa hè"},
        files={"banner_image": ("banner.html", PNG, "text/html")},
    )
    assert response.status_code == 303
    key, image_url, description = pr25.sql("""
        SELECT collection_key, collection_banner_image_url, collection_banner_description
        FROM catalog.collection WHERE collection_name = $1
    """, name)[0]
    try:
        first = f"sobie-collections/banner-{suffix}/banner.webp"
        assert image_url == f"{r2.base}/{first}"
        assert _pixels(r2, first) == bytes([255]) * 36
        assert description == "Mô tả mùa hè"
        destination = urlsplit(response.headers["location"])
        assert destination.path == COLLECTIONS
        assert parse_qs(destination.query)["collection_key"] == [str(key)]
        page = client.get(response.headers["location"])
        assert page.status_code == 200 and "Thêm bộ sưu tập thành công" in page.text
        assert page.context["selected_item"]["key"] == key
        assert f'src="{image_url}"' in page.text
        assert 'enctype="multipart/form-data"' in page.text
        dialog = re.search(r'<dialog id="collection-edit"[^>]*>(.*?)</dialog>', page.text, re.S)[1]
        assert 'enctype="multipart/form-data"' in dialog and 'maxlength="300"' in dialog

        edit_url = f"{COLLECTIONS}/{key}/edit"
        for invalid in (b"not an image", JPEG + b"x" * (5 * 1024 * 1024)):
            rejected = client.post(edit_url, headers=pr25.origin, data={"name": name},
                                   files={"banner_image": ("test.jpg", invalid, "image/jpeg")})
            assert rejected.status_code == 400
            assert first in r2.objects

        assert client.post(
            edit_url, headers=pr25.origin, data={"name": name},
            files={"banner_image": ("replacement", replacement, "application/octet-stream")},
        ).status_code == 303
        second_url = pr25.sql("SELECT collection_banner_image_url FROM catalog.collection WHERE collection_key = $1",
                              key)[0][0]
        second = f"sobie-collections/banner-{suffix}/replacement.webp"
        assert second_url == f"{r2.base}/{second}"
        assert first not in r2.objects and _pixels(r2, second) == bytes(36)

        assert client.post(
            edit_url, headers=pr25.origin, data={"name": name, "banner_description": "Mô tả mới\nDòng thứ hai"},
        ).status_code == 303
        saved = pr25.sql("""
            SELECT collection_banner_image_url, collection_banner_description
            FROM catalog.collection WHERE collection_key = $1
        """, key)[0]
        assert tuple(saved) == (second_url, "Mô tả mới\nDòng thứ hai")
        edited = client.get(COLLECTIONS, params={"collection_key": key})
        assert '>Mô tả mới\nDòng thứ hai</textarea>' in edited.text
        assert _pixels(r2, second) == bytes(36)
        assert 'name="remove_banner"' not in page.text
    finally:
        pr25.sql("DELETE FROM catalog.collection WHERE collection_key = $1", key)


# UC-17 AC-17: Xóa mục chưa được sử dụng
# UC-17 AC-29: Tạo, thay và giữ ảnh banner bộ sưu tập
# UC-17 AC-80: Giữ banner còn tham chiếu khi xóa bộ
def test_uc17_ac17_ac29_deletes_empty_collection_and_keeps_shared_banner_until_last_reference(
    pr25, monkeypatch, r2,
):
    banner = "sobie-collections/thu/banner.webp"
    data = _image("WEBP", "white")
    r2.objects[banner] = (data, "image/webp", {"owner": "sobie-product-gallery"})
    image = f"{r2.base}/{banner}"
    suffix = uuid4().hex
    names = [f"{label} {suffix}" for label in ("Thu", "Đông")]
    keys = [pr25.sql("""
        INSERT INTO catalog.collection (collection_name, collection_banner_image_url)
        VALUES ($1, $2) RETURNING collection_key
    """, name, image)[0][0] for name in names]
    try:
        client = pr25.staff_client()
        for index, key in enumerate(keys):
            response = client.post(
                f"{COLLECTIONS}/{key}/delete?q={suffix}", headers=pr25.origin, data={"confirm": "yes"},
            )
            assert response.status_code == 303
            assert not pr25.sql("SELECT collection_key FROM catalog.collection WHERE collection_key = $1", key)
            updated = client.get(response.headers["location"])
            assert updated.status_code == 200 and "Đã xóa bộ sưu tập" in updated.text
            assert names[index] not in updated.text
            if index == 0:
                assert names[1] in updated.text
                assert r2.objects[banner][0] == data
            else:
                assert banner not in r2.objects
    finally:
        pr25.sql("DELETE FROM catalog.collection WHERE collection_key = ANY($1::uuid[])", keys)


# UC-17 AC-30: Đổi tên bộ sưu tập đang được sử dụng
@pytest.mark.parametrize("files", [None, {"banner_image": ("he.png", PNG.ljust(2 * 1024 * 1024, b"x"), "image/png")}])
def test_uc17_ac30_rename_collection_without_constraint(pr25, r2, catalog_product, files):
    old = f"Mùa hè {uuid4().hex}"
    product = catalog_product("Áo bơi", "Bikini", "Nữ", collections=(old,))
    key = pr25.sql("SELECT collection_key FROM catalog.collection WHERE collection_name = $1", old)[0][0]
    new = f"{old} mới"
    response = pr25.staff_client().post(f"{COLLECTIONS}/{key}/edit", data={"name": new}, files=files, headers=pr25.origin)
    assert response.status_code == 303
    assert len(r2.objects) == (1 if files else 0)
    assert tuple(pr25.sql("""
        SELECT c.collection_name, pc.product_collection_product_key
        FROM catalog.collection c JOIN catalog.product_collection pc
          ON pc.product_collection_collection_key = c.collection_key
        WHERE c.collection_key = $1
    """, key)[0]) == (new, product.key)


# UC-17 AC-31: Chặn thêm bộ sưu tập thiếu ảnh banner
def test_uc17_ac31_creation_requires_banner_and_keeps_name(pr25, monkeypatch):
    catalog = SimpleNamespace(
        create_taxonomy=AsyncMock(),
        get_taxonomy_page=AsyncMock(return_value={"kind": "collections", "items": [], "home_collections": [], "q": ""}),
    )
    monkeypatch.setattr(service, "create_taxonomy", catalog.create_taxonomy)
    monkeypatch.setattr(service, "get_taxonomy_page", catalog.get_taxonomy_page)
    response = pr25.staff_client().post(
        COLLECTIONS, headers=pr25.origin, data={"name": "Bộ sưu tập mới"},
    )
    assert response.status_code == 400
    assert 'value="Bộ sưu tập mới"' in response.text
    assert 'aria-describedby="taxonomy-create-image-error"' in response.text
    assert 'id="taxonomy-create-image-error" role="alert">Vui lòng chọn ảnh banner' in response.text
    catalog.create_taxonomy.assert_not_awaited()


# UC-17 AC-54: Popup Bộ sưu tập có banner và các bộ lọc sản phẩm
def test_uc17_ac54_collection_creation_popup(pr25):
    products = [pr25.product(status=status) for status in ("ACTIVE", "INACTIVE")]
    response = pr25.staff_client().get(COLLECTIONS)
    assert response.status_code == 200
    assert re.search(r'<button\b[^>]*data-category-create-open[^>]*>\+ Thêm bộ sưu tập</button>', response.text)
    assert 'collection-create-dialog' in response.text
    assert 'class="collection-banner-upload"' in response.text
    assert 'data-banner-upload' in response.text
    assert 'enctype="multipart/form-data"' in response.text
    assert '<option value="none">Chưa thuộc danh mục nào</option>' not in response.text
    assert '<option value="none">Chưa thuộc bộ sưu tập nào</option>' in response.text
    assert all(f'aria-label="Chọn {product.id}"' in response.text for product in products)


# UC-17 AC-55: Tạo bộ sưu tập cùng sản phẩm, hoặc bộ rỗng
@pytest.mark.parametrize("with_products", [False, True])
def test_uc17_ac55_creates_collection_with_products(pr25, monkeypatch, r2, with_products):
    first, second = pr25.product(), pr25.product(status="INACTIVE")
    name = f"Popup collection {uuid4().hex}"
    delete = AsyncMock()
    monkeypatch.setattr(cache, "get_redis", lambda: SimpleNamespace(delete=delete))
    previous = pr25.sql("SELECT product_key, product_category_key FROM catalog.product WHERE product_key = ANY($1::uuid[]) ORDER BY product_key", [first.key, second.key])
    try:
        response = pr25.staff_client().post(
            COLLECTIONS, headers=pr25.origin,
            data={"name": name, "banner_description": "Bộ sưu tập mới", "product_key": [str(first.key), str(second.key), str(first.key)] if with_products else []},
            files={"banner_image": ("banner.png", PNG, "image/png")},
        )
        assert response.status_code == 303
        key, image, description, home_order = pr25.sql("SELECT collection_key, collection_banner_image_url, collection_banner_description, collection_home_order_no FROM catalog.collection WHERE collection_name = $1", name)[0]
        destination = urlsplit(response.headers["location"])
        assert destination.path == COLLECTIONS and parse_qs(destination.query)["collection_key"] == [str(key)]
        members = {row[0] for row in pr25.sql("SELECT product_collection_product_key FROM catalog.product_collection WHERE product_collection_collection_key = $1", key)}
        assert members == ({first.key, second.key} if with_products else set())
        assert _pixels(r2, image.removeprefix(r2.base + "/")) == bytes([255]) * 36
        assert description == "Bộ sưu tập mới" and home_order is None
        current = pr25.sql("SELECT product_key, product_category_key FROM catalog.product WHERE product_key = ANY($1::uuid[]) ORDER BY product_key", [first.key, second.key])
        assert current == previous
        delete.assert_awaited_once_with(cache.TAXA, cache.PRODUCTS)
    finally:
        pr25.sql("DELETE FROM catalog.product_collection WHERE product_collection_collection_key IN (SELECT collection_key FROM catalog.collection WHERE collection_name = $1)", name)
        pr25.sql("DELETE FROM catalog.collection WHERE collection_name = $1", name)


# UC-17 AC-56: Lỗi liên kết rollback bộ sưu tập và dọn banner mới
@pytest.mark.parametrize("missing_product", [False, True])
def test_uc17_ac56_rolls_back_collection_and_banner(pr25, monkeypatch, r2, missing_product):
    product = pr25.product()
    name = f"Rollback collection {uuid4().hex}"
    delete = AsyncMock()
    monkeypatch.setattr(cache, "get_redis", lambda: SimpleNamespace(delete=delete))
    if not missing_product:
        original = catalog_repository.create_product_collections

        async def fail_after_insert(db, key, keys):
            await original(db, key, keys)
            raise SQLAlchemyError("Simulated membership write failure")

        monkeypatch.setattr(catalog_repository, "create_product_collections", fail_after_insert)
    response = pr25.staff_client().post(
        COLLECTIONS, headers=pr25.origin,
        data={"name": name, "banner_description": "Mô tả giữ lại", "product_key": [str(product.key), str(uuid4())] if missing_product else [str(product.key)]},
        files={"banner_image": ("banner.png", PNG, "image/png")},
    )
    assert response.status_code == (404 if missing_product else 503)
    assert not pr25.sql("SELECT collection_key FROM catalog.collection WHERE collection_name = $1", name)
    assert not r2.objects
    assert 'data-reopen="true"' in response.text
    assert '>Mô tả giữ lại</textarea>' in response.text
    assert f'value="{product.key}" aria-label="Chọn {product.id}" checked' in response.text
    delete.assert_not_awaited()


# UC-17 AC-56: Lỗi tên/ảnh giữ dữ liệu popup, không lưu tệp mới
@pytest.mark.parametrize("invalid", ["missing_banner", "invalid_banner", "duplicate_name"])
def test_uc17_ac56_collection_errors_keep_selection(pr25, monkeypatch, r2, invalid):
    product = pr25.product()
    name = f"Collection error {uuid4().hex}"
    existing = None
    if invalid == "duplicate_name":
        existing = pr25.sql("INSERT INTO catalog.collection (collection_name, collection_banner_image_url) VALUES ($1, 'https://images.sobie.test/sobie-collections/demo/demo.webp') RETURNING collection_key", name)[0][0]
    try:
        files = {} if invalid == "missing_banner" else {"banner_image": ("banner.png", b"invalid image" if invalid == "invalid_banner" else PNG, "image/png")}
        response = pr25.staff_client().post(COLLECTIONS, headers=pr25.origin, data={"name": name, "banner_description": "Giữ mô tả", "product_key": [str(product.key)]}, files=files)
        assert response.status_code == (409 if invalid == "duplicate_name" else 400)
        assert 'data-reopen="true"' in response.text
        assert f'value="{name}"' in response.text and '>Giữ mô tả</textarea>' in response.text
        assert f'value="{product.key}" aria-label="Chọn {product.id}" checked' in response.text
        assert not r2.objects
        assert pr25.sql("SELECT count(*) FROM catalog.collection WHERE collection_name = $1", name)[0][0] == (1 if existing else 0)
    finally:
        if existing:
            pr25.sql("DELETE FROM catalog.collection WHERE collection_key = $1", existing)


@pytest.fixture
def collection_keys(pr25, empty_home_collection_slots):
    keys = []
    try:
        for index in range(6):
            key = pr25.sql("""
                INSERT INTO catalog.collection (
                    collection_name, collection_banner_image_url, collection_home_order_no
                ) VALUES ($1, $2, $3) RETURNING collection_key
            """, f"Bộ sưu tập {uuid4().hex}", "https://images.sobie.test/sobie-collections/he-2026/he-2026.webp",
                index + 1 if index < 5 else None)[0][0]
            keys.append(key)
        yield keys
    finally:
        pr25.sql("DELETE FROM catalog.collection WHERE collection_key = ANY($1::uuid[])", keys)


def saved_home_keys(pr25):
    return [row[0] for row in pr25.sql("""
        SELECT collection_key FROM catalog.collection WHERE collection_home_order_no IS NOT NULL
        ORDER BY collection_home_order_no
    """)]


def submit_home_order(pr25, keys):
    return pr25.staff_client().post(HOME_ORDER, headers=pr25.origin, data={"collection_key": [str(key) for key in keys]})


# UC-17 AC-32: Lưu danh sách và thứ tự bộ sưu tập trên trang chủ
def test_uc17_ac32_home_order_commits_before_taxa_invalidation(pr25, collection_keys, monkeypatch):
    collection = models.Collection
    new_order = [collection_keys[1], collection_keys[0], collection_keys[5]]
    expected = [(key, position) for position, key in enumerate(new_order, 1)]

    async def delete_after_commit(*keys):
        assert keys == (cache.TAXA, cache.PRODUCTS)
        async with pr25.sessions() as db:
            rows = await db.exec(
                select(collection.collection_key, collection.collection_home_order_no)
                .where(collection.collection_home_order_no.is_not(None))
                .order_by(collection.collection_home_order_no)
            )
            assert [tuple(row) for row in rows] == expected

    delete = AsyncMock(side_effect=delete_after_commit)
    monkeypatch.setattr(cache, "get_redis", lambda: SimpleNamespace(delete=delete))
    response = submit_home_order(pr25, new_order)
    assert response.status_code == 303 and response.headers["location"] == f"{COLLECTIONS}?saved=1"
    assert saved_home_keys(pr25) == new_order
    delete.assert_awaited_once_with(cache.TAXA, cache.PRODUCTS)

    expected.clear()
    response = submit_home_order(pr25, [])
    assert response.status_code == 303 and response.headers["location"] == f"{COLLECTIONS}?saved=1"
    assert saved_home_keys(pr25) == []
    assert delete.await_count == 2


# UC-17 AC-33: Từ chối danh sách trang chủ không hợp lệ
def test_uc17_ac33_rejects_invalid_home_order_without_writing(pr25, collection_keys, monkeypatch):
    deleted = collection_keys[-1]
    response = pr25.staff_client().post(f"{COLLECTIONS}/{deleted}/delete", headers=pr25.origin, data={"confirm": "yes"})
    assert response.status_code == 303
    assert not pr25.sql("SELECT collection_key FROM catalog.collection WHERE collection_key = $1", deleted)
    delete = AsyncMock()
    monkeypatch.setattr(cache, "get_redis", lambda: SimpleNamespace(delete=delete))
    client = pr25.staff_client()
    for keys, code, message in [
        ([collection_keys[0], collection_keys[0]], "duplicate", "Không chọn trùng bộ sưu tập"),
        ([collection_keys[1], deleted], "not_found", "Không tìm thấy bộ sưu tập đã chọn"),
    ]:
        response = submit_home_order(pr25, keys)
        location = urlsplit(response.headers["location"])
        assert response.status_code == 303 and location.path == COLLECTIONS
        assert parse_qs(location.query) == {"home_order_error": [code]}
        assert message in client.get(response.headers["location"]).text
        assert saved_home_keys(pr25) == collection_keys[:5]
    delete.assert_not_awaited()


# UC-17 AC-66: Giữ bộ hợp lệ và cập nhật hai khung sau khi ghi
@pytest.mark.parametrize("conflicting", [False, True])
def test_uc17_ac66_opens_new_collection_on_its_left_page(pr25, monkeypatch, r2, conflicting):
    suffix = uuid4().hex
    names = [f"{letter} {suffix}" for letter in "ABCDEFGH"]
    name = f"ZZ {uuid4().hex if conflicting else suffix}"
    try:
        keys = [pr25.sql("""
            INSERT INTO catalog.collection (collection_name, collection_banner_image_url)
            VALUES ($1, 'https://images.sobie.test/sobie-collections/he-2026/he-2026.webp') RETURNING collection_key
        """, item)[0][0] for item in names]
        filters = {
            "q": suffix, "availability": "with_products" if conflicting else "empty",
            "home": "shown" if conflicting else "hidden", "sort": "name_asc",
            "collection_key": keys[0], "product_q": "SP-0001", "product_status": "inactive", "page": 3,
        }
        client = pr25.staff_client()
        response = client.post(
            f"{COLLECTIONS}?{urlencode(filters)}", headers=pr25.origin, data={"name": name},
            files={"banner_image": ("banner.png", PNG, "image/png")},
        )
        assert response.status_code == 303
        key = pr25.sql("SELECT collection_key FROM catalog.collection WHERE collection_name = $1", name)[0][0]
        location = response.headers["location"]
        destination = urlsplit(location)
        assert destination.path == COLLECTIONS
        query = parse_qs(destination.query)
        assert query["collection_key"] == [str(key)]
        for field in ("sort", "product_q", "product_status"):
            assert query[field] == [filters[field]]
        assert query.get("page", ["1"]) == ["1"]
        if conflicting:
            assert "q" not in query
            assert query.get("home", ["all"]) == ["all"]
            assert query.get("availability", ["all"]) == ["all"]
        else:
            assert query["collection_page"] == ["2"]
            for field in ("q", "availability", "home"):
                assert query[field] == [filters[field]]
        page = client.get(location)
        assert page.status_code == 200
        assert page.context["selected_item"]["key"] == key
        assert f'<span class="collection-row-name">{name}</span>' in page.text
        assert page.context["collection_page"] == int(query.get("collection_page", ["1"])[0])
        assert "Bộ sưu tập chưa có sản phẩm" in page.text
    finally:
        pr25.sql("DELETE FROM catalog.collection WHERE collection_name = ANY($1::text[])", [*names, name])


@pytest.fixture
def storefront_cache(monkeypatch):
    """Redis giả giữ dữ liệu, để trang chủ chỉ đổi khi hệ thống thật sự gửi DEL."""
    data = {}

    async def store(key, payload, *, ex):
        data[key] = payload

    async def drop(*keys):
        for key in keys:
            data.pop(key, None)

    redis = SimpleNamespace(get=AsyncMock(side_effect=data.get), set=store, delete=AsyncMock(side_effect=drop))
    monkeypatch.setattr(cache, "get_redis", lambda: redis)
    return redis


@pytest.fixture
def home_collection(pr25, r2, empty_home_collection_slots):
    """Bộ "Biển" đang hiện ở vị trí 1 trên trang chủ, dùng một ảnh do ứng dụng quản lý."""
    name = f"Biển {uuid4().hex}"
    banner = f"sobie-collections/bien-{uuid4().hex}/bien.webp"
    r2.objects[banner] = (_image("WEBP", "white"), "image/webp", {"owner": "sobie-product-gallery"})
    url = f"{r2.base}/{banner}"
    key = pr25.sql("""
        INSERT INTO catalog.collection (
            collection_name, collection_banner_image_url, collection_banner_description, collection_home_order_no
        ) VALUES ($1, $2, 'Mô tả cũ', 1) RETURNING collection_key
    """, name, url)[0][0]

    def saved():
        return tuple(pr25.sql("""
            SELECT collection_name, collection_banner_image_url, collection_banner_description
            FROM catalog.collection WHERE collection_key = $1
        """, key)[0])

    try:
        yield SimpleNamespace(key=key, name=name, url=url, object=banner, saved=saved, page=f"{COLLECTIONS}/{key}")
    finally:
        pr25.sql("DELETE FROM catalog.collection WHERE collection_key = $1", key)


def _home(client):
    response = client.get("/", headers={"Accept": "text/html"})
    assert response.status_code == 200
    block = response.text.split('id="bo-suu-tap"', 1)[1].split('<ul class="home-benefits"', 1)[0]
    banner, = response.context["home"].collections
    return banner, block


# UC-17 AC-73: Đổi tên bộ không thay ảnh
def test_uc17_ac73_rename_keeps_image(pr25, r2, home_collection, storefront_cache):
    client = pr25.staff_client()
    before = dict(r2.objects)
    name = f"Hè 2027 {uuid4().hex}"
    response = client.post(f"{home_collection.page}/edit", headers=pr25.origin,
                           data={"name": name, "banner_description": "Mô tả cũ"})
    assert response.status_code == 303
    assert home_collection.saved() == (name, home_collection.url, "Mô tả cũ")
    assert r2.objects == before and not r2.attempts and not r2.deleted
    storefront_cache.delete.assert_awaited_once_with(cache.TAXA, cache.PRODUCTS)
    page = client.get(response.headers["location"])
    assert name in page.text and 'role="alert"' not in page.text


# UC-17 AC-74: Đổi tên và ảnh của bộ đang hiện trên trang chủ
def test_uc17_ac74_home_uses_new_name_and_image(pr25, r2, home_collection, storefront_cache):
    client = pr25.staff_client()
    assert _home(client)[0].name == home_collection.name
    suffix = uuid4().hex
    response = client.post(
        f"{home_collection.page}/edit", headers=pr25.origin, data={"name": f"Sóng {suffix}"},
        files={"banner_image": ("song.jpg", JPEG.ljust(1024 * 1024, b"x"), "image/jpeg")},
    )
    assert response.status_code == 303
    image = f"{r2.base}/sobie-collections/song-{suffix}/song.webp"
    banner, block = _home(client)
    assert (banner.name, banner.image_url) == (f"Sóng {suffix}", image)
    assert re.search(rf'<img src="{re.escape(image)}" alt="Sóng {suffix}"', block)
    assert home_collection.name not in block and home_collection.url not in block


# UC-17 AC-75: Chỉ sửa mô tả banner. Vị trí mô tả trên trang chủ chờ UC-09.
def test_uc17_ac75_edits_description_only(pr25, r2, home_collection, storefront_cache):
    client = pr25.staff_client()
    assert _home(client)[0].description == "Mô tả cũ"
    response = client.post(
        f"{home_collection.page}/edit", headers=pr25.origin,
        data={"name": home_collection.name, "banner_description": "Mùa hè xanh"},
    )
    assert response.status_code == 303
    assert home_collection.saved() == (home_collection.name, home_collection.url, "Mùa hè xanh")
    page = client.get(response.headers["location"])
    dialog = re.search(r'<dialog id="collection-edit"[^>]*>(.*?)</dialog>', page.text, re.S)[1]
    assert ">Mùa hè xanh</textarea>" in dialog and f'src="{home_collection.url}"' in dialog
    banner, _ = _home(client)
    assert (banner.description, banner.image_url) == ("Mùa hè xanh", home_collection.url)
    assert not r2.attempts and not r2.deleted


# UC-17 AC-76: Nhắc về tên bộ tại ô ảnh
def test_uc17_ac76_create_popup_reminds_name_in_image(pr25, home_collection):
    page = pr25.staff_client().get(COLLECTIONS)
    dialog = re.search(r'<dialog id="category-create-dialog"[^>]*>(.*?)</dialog>', page.text, re.S)[1]
    field = next(label for label in re.findall(r"<label.*?</label>", dialog, re.S) if 'name="banner_image"' in label)
    assert "Ảnh banner" in field and "Ảnh phải có sẵn tên bộ sưu tập" in field


# UC-17 AC-77: Chọn lại bốn sản phẩm khi thêm vào bộ
def test_uc17_ac77_home_reselects_four_products(pr25, home_collection, storefront_cache):
    # A đến D tạo từ mới đến cũ, E tạo trước D.
    products = [pr25.product(variants=(("M", 200_000, stock),)) for stock in (5, 5, 5, 0, 1)]
    for age, product in enumerate(products):
        pr25.sql("UPDATE catalog.product SET product_created_at = $2 WHERE product_key = $1",
                 product.key, datetime(2026, 1, 10 - age, tzinfo=UTC))
    a, b, c, d, e = products
    client = pr25.staff_client()
    add = f"{home_collection.page}/products"
    assert client.post(add, headers=pr25.origin, data={
        "product_key": [str(item.key) for item in (a, b, c, d)],
    }).status_code == 303
    assert [card.product_id for card in _home(client)[0].products] == [a.id, b.id, c.id, d.id]
    assert client.post(add, headers=pr25.origin, data={"product_key": [str(e.key)]}).status_code == 303
    banner, block = _home(client)
    assert [card.product_id for card in banner.products] == [a.id, b.id, c.id, e.id]
    assert block.count("<article") == 4 and d.url not in block


# UC-17 AC-78: Gỡ sản phẩm cuối cùng của bộ
def test_uc17_ac78_only_banner_after_last_product_removed(pr25, home_collection, storefront_cache):
    product = pr25.product(variants=(("M", 200_000, 5),))
    client = pr25.staff_client()
    data = {"product_key": [str(product.key)]}
    assert client.post(f"{home_collection.page}/products", headers=pr25.origin, data=data).status_code == 303
    assert product.url in _home(client)[1]
    response = client.post(f"{home_collection.page}/products/remove", headers=pr25.origin, data={**data, "confirm": "yes"})
    assert response.status_code == 303
    banner, block = _home(client)
    assert not banner.products and "<article" not in block
    assert f'alt="{home_collection.name}"' in block and home_collection.url in block


# UC-17 AC-79: Từ chối ảnh thay thế không hợp lệ
@pytest.mark.parametrize("filename, content, message", [
    ("bien.png", PNG.ljust(6 * 1024 * 1024, b"x"), "Ảnh banner tối đa 5 MB"),
    ("bien.jpeg", b"not a jpeg".ljust(1024 * 1024, b"x"), "Ảnh banner phải là JPEG, PNG hoặc WebP"),
], ids=["png-6mb", "jpeg-sai-chu-ky"])
def test_uc17_ac79_rejects_invalid_replacement(
    pr25, r2, home_collection, storefront_cache, filename, content, message,
):
    before = home_collection.saved(), dict(r2.objects)
    response = pr25.staff_client().post(
        f"{home_collection.page}/edit", headers=pr25.origin,
        data={"name": "Tên không được lưu", "banner_description": "Mô tả không được lưu"},
        files={"banner_image": (filename, content, "image/jpeg")},
    )
    assert response.status_code == 400 and message in response.text
    assert (home_collection.saved(), r2.objects) == before
    assert not r2.attempts and not r2.deleted
    storefront_cache.delete.assert_not_awaited()


# UC-17 AC-81: Dọn banner hết tham chiếu khi xóa bộ
@pytest.mark.parametrize("commits", [True, False])
def test_uc17_ac81_removes_banner_only_after_commit(pr25, monkeypatch, r2, home_collection, commits):
    remove_image = gallery_storage.delete_owned_image

    async def remove_after_commit(url, write_id):
        async with pr25.sessions() as db:
            assert await db.get(models.Collection, home_collection.key) is None
        await remove_image(url, write_id)

    monkeypatch.setattr(gallery_storage, "delete_owned_image", remove_after_commit)
    if not commits:
        delete = catalog_repository.delete_a_taxonomy

        async def fail_after_delete(db, kind, key):
            await delete(db, kind, key)
            raise SQLAlchemyError("Simulated delete failure")

        monkeypatch.setattr(catalog_repository, "delete_a_taxonomy", fail_after_delete)
    response = pr25.staff_client().post(f"{home_collection.page}/delete", headers=pr25.origin, data={"confirm": "yes"})
    assert response.status_code == (303 if commits else 503)
    assert r2.deleted == ([home_collection.object] if commits else [])
    assert (home_collection.object in r2.objects) is not commits
    rows = pr25.sql("SELECT 1 FROM catalog.collection WHERE collection_key = $1", home_collection.key)
    assert bool(rows) is not commits


# UC-17 AC-82: Lưu banner không có mô tả
def test_uc17_ac82_banner_without_description(pr25, r2, empty_home_collection_slots, storefront_cache):
    suffix = uuid4().hex
    name = f"biển {suffix}"
    client = pr25.staff_client()
    try:
        response = client.post(
            COLLECTIONS, headers=pr25.origin, data={"name": name, "banner_description": ""},
            files={"banner_image": ("Biển.jpg", JPEG.ljust(1024 * 1024, b"x"), "image/jpeg")},
        )
        assert response.status_code == 303
        key, description = pr25.sql("""
            SELECT collection_key, collection_banner_description FROM catalog.collection WHERE collection_name = $1
        """, name)[0]
        assert description is None
        assert list(r2.objects) == [f"sobie-collections/bien-{suffix}/bien.webp"]
        assert client.post(HOME_ORDER, headers=pr25.origin, data={"collection_key": [str(key)]}).status_code == 303
        banner, block = _home(client)
        assert banner.name == name and banner.description is None
        visual = re.search(r'class="home-collection__visual"[^>]*>(.*?)</div>', block, re.S)[1]
        assert not re.sub("<[^>]+>", "", visual).strip()
    finally:
        pr25.sql("DELETE FROM catalog.collection WHERE collection_name = $1", name)

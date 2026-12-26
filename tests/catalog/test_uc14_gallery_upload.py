
import io
import re
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from PIL import Image
from sqlalchemy.exc import SQLAlchemyError

from app.modules.catalog import cache
from app.modules.catalog.repository import products as catalog_repository

PRODUCTS = "/portal/catalog/products"
R2_URL = "https://images.sobie.test"


def image_bytes(fmt):
    data = io.BytesIO()
    Image.new("RGB", (2, 2), "white").save(data, format=fmt)
    return data.getvalue()


def file(fmt, name="wrong-name.txt"):
    return "gallery_image", (name, image_bytes(fmt), "text/plain")


def new_product_form(pr25):
    gender, size = pr25.sql("""
        SELECT gender_key, size_key FROM catalog.gender CROSS JOIN catalog.size
        WHERE gender_name = 'Nữ' AND size_name = 'M'
    """)[0]
    category = pr25.sql("SELECT category_key FROM catalog.category WHERE category_name = 'Áo bơi'")[0][0]
    return {
        "name": f"Ảnh sản phẩm {uuid4().hex}", "gender_key": str(gender),
        "size_key": str(size), "category_key": str(category),
        f"sell_price_{size}": "125000",
    }


def gallery_rows(pr25, product_key):
    return pr25.sql("""
        SELECT gallery_key, gallery_order_no, gallery_url
        FROM catalog.gallery WHERE gallery_product_key = $1 ORDER BY gallery_order_no
    """, product_key)


# AC-33: Tải nhiều ảnh theo thứ tự tệp, lưu URL chuẩn và hiển thị ảnh đại diện.
def test_uc14_ac33_uploads_product_images_on_create(pr25, r2):
    staff = pr25.staff_client()
    form = staff.get(PRODUCTS + "/new")
    assert 'enctype="multipart/form-data"' in form.text and 'name="gallery_image"' in form.text
    assert 'name="image_url"' not in form.text
    draft = new_product_form(pr25)
    response = staff.post(
        PRODUCTS + "/new", headers=pr25.origin, data=draft,
        files=[file("JPEG"), file("WEBP"), file("PNG")],
    )
    assert response.status_code == 303, response.text
    key = UUID(response.headers["location"].split("/")[-2])
    try:
        product_id = pr25.sql("SELECT product_id FROM catalog.product WHERE product_key = $1", key)[0][0]
        rows = gallery_rows(pr25, key)
        assert [row["gallery_order_no"] for row in rows] == [1, 2, 3]
        assert len(r2.objects) == 3
        for index, row in enumerate(rows):
            object_key = row["gallery_url"].removeprefix(R2_URL + "/")
            suffix = r"-[0-9a-f]{6}" if index else ""
            assert re.fullmatch(rf"sobie-products/{product_id}/wrong-name{suffix}\.webp", object_key)
            assert r2.objects[object_key][1] == "image/webp"

        variant = pr25.sql("SELECT variant_size_key FROM catalog.variant WHERE variant_product_key = $1", key)[0][0]
        assert staff.post(
            f"{PRODUCTS}/{key}/variants", headers=pr25.origin, data={f"sell_price_{variant}": "130000"},
        ).status_code == 303
        assert staff.post(f"{PRODUCTS}/{key}/status", headers=pr25.origin, data={"status": "ACTIVE"}).status_code == 303
        detail = pr25.client().get(f"/products/{product_id}")
        assert detail.status_code == 200
        assert rows[0]["gallery_url"] in detail.text
        assert rows[0]["gallery_url"] in pr25.client().get("/products", params={"q": draft["name"]}).text
    finally:
        pr25.sql("DELETE FROM catalog.variant WHERE variant_product_key = $1", key)
        pr25.sql("DELETE FROM catalog.product WHERE product_key = $1", key)


# AC-17, AC-34: Nối ảnh mới, đánh lại thứ tự và giữ nguyên URL ảnh cũ.
def test_uc14_ac34_appends_uploads_and_normalizes_order(pr25, r2):
    product = pr25.product(images=((1, "https://legacy.test/1.jpg"), (2, "https://legacy.test/2.jpg")))
    before = gallery_rows(pr25, product.key)
    path = f"{PRODUCTS}/{product.key}"
    staff = pr25.staff_client()
    response = staff.post(path + "/gallery", headers=pr25.origin, data={
        "gallery_key": [str(row["gallery_key"]) for row in before],
        "order_no": ["8", "3"],
    }, files=[file("PNG"), file("JPEG")])

    assert response.status_code == 303, response.text
    rows = gallery_rows(pr25, product.key)
    assert [row["gallery_order_no"] for row in rows] == [1, 2, 3, 4]
    assert [(row["gallery_key"], row["gallery_url"]) for row in rows[:2]] == [
        (row["gallery_key"], row["gallery_url"]) for row in reversed(before)
    ]
    apps = list(r2.objects)
    assert [row["gallery_url"] for row in rows[2:]] == [f"{R2_URL}/{key}" for key in apps]
    preview = staff.get(path + "/edit")
    assert 'name="image_url"' not in preview.text
    assert "Ảnh đại diện" in preview.text and rows[0]["gallery_url"] in preview.text

    # Còn tham chiếu từ sản phẩm khác thì giữ object sau khi bỏ ảnh.
    pr25.product(images=((1, rows[2]["gallery_url"]),))
    keeping = [rows[0], rows[1]]
    response = staff.post(path + "/gallery", headers=pr25.origin, data={
        "gallery_key": [str(row["gallery_key"]) for row in keeping],
        "order_no": [str(row["gallery_order_no"]) for row in keeping],
    })
    assert response.status_code == 303, response.text
    assert r2.deleted == [apps[1]]
    assert apps[0] in r2.objects


# UC-14 AC-34: Trộn ảnh mới với ảnh đã lưu, đổi ảnh đại diện và giữ URL ảnh cũ.
def test_uc14_ac34_moves_upload_to_cover(pr25, r2):
    product = pr25.product(images=((1, "https://legacy.test/1.jpg"), (2, "https://legacy.test/2.jpg")))
    before = gallery_rows(pr25, product.key)
    path = f"{PRODUCTS}/{product.key}"
    staff = pr25.staff_client()
    response = staff.post(path + "/gallery", headers=pr25.origin, data={
        "gallery_key": [str(row["gallery_key"]) for row in before],
        "order_no": ["9", "4"],
        "upload_order_no": ["1", "7"],
    }, files=[file("PNG"), file("JPEG")])

    assert response.status_code == 303, response.text
    first_upload, second_upload = (f"{R2_URL}/{key}" for key in r2.objects)
    rows = gallery_rows(pr25, product.key)
    assert [(row["gallery_order_no"], row["gallery_url"]) for row in rows] == [
        (1, first_upload), (2, before[1]["gallery_url"]), (3, second_upload), (4, before[0]["gallery_url"]),
    ]
    assert [rows[1]["gallery_key"], rows[3]["gallery_key"]] == [before[1]["gallery_key"], before[0]["gallery_key"]]
    preview = staff.get(path + "/edit")
    assert preview.status_code == 200
    first_row = preview.text.split("data-gallery-list>", 1)[1].split("</li>", 1)[0]
    assert first_upload in first_row and ">Ảnh đại diện</small>" in first_row


@pytest.mark.parametrize("orders", [["3", "3"], ["1", "3"], ["3"], ["0", "3"]])
# UC-14 AC-34: Từ chối thứ tự ảnh sai và giữ nguyên bộ ảnh.
def test_uc14_ac34_rejects_invalid_upload_orders(pr25, r2, orders):
    product = pr25.product(images=((1, "https://legacy.test/1.jpg"), (2, "https://legacy.test/2.jpg")))
    before = gallery_rows(pr25, product.key)
    response = pr25.staff_client().post(f"{PRODUCTS}/{product.key}/gallery", headers=pr25.origin, data={
        "gallery_key": [str(row["gallery_key"]) for row in before],
        "order_no": ["2", "1"],
        "upload_order_no": orders,
    }, files=[file("PNG"), file("JPEG")])

    assert response.status_code == 400
    assert "Mỗi ảnh cần một thứ tự dương và không trùng" in response.text
    assert 'class="notice">Chọn lại các tệp ảnh trước khi lưu.' in response.text
    assert response.text.index(before[1]["gallery_url"]) < response.text.index(before[0]["gallery_url"])
    assert gallery_rows(pr25, product.key) == before
    assert r2.attempts == []


@pytest.mark.parametrize("bad_data", [b"\x89PNG\r\n\x1a\ninvalid", b"x" * (5 * 1024 * 1024 + 1)], ids=["invalid-png", "oversized"])
# AC-35: Kiểm tra toàn bộ ảnh trước khi gọi R2, kể cả file giả PNG và file quá cỡ.
def test_uc14_ac35_bad_image_rejects_whole_batch(pr25, r2, bad_data):
    product = pr25.product(images=((1, "https://legacy.test/1.jpg"),))
    before = gallery_rows(pr25, product.key)
    response = pr25.staff_client().post(
        f"{PRODUCTS}/{product.key}/gallery", headers=pr25.origin,
        data={"gallery_key": str(before[0]["gallery_key"]), "order_no": "1"},
        files=[file("PNG"), ("gallery_image", ("anh-loi.png", bad_data, "image/png"))],
    )
    assert response.status_code == 400
    assert "anh-loi.png" in response.text and "Chọn lại các tệp ảnh" in response.text
    assert gallery_rows(pr25, product.key) == before
    assert r2.attempts == []


@pytest.mark.parametrize("failure", ["r2", "database"])
# AC-35: Lỗi giữa chừng giữ ảnh cũ và xóa object mới chưa được tham chiếu.
def test_uc14_ac35_cleans_new_objects_after_failure(pr25, r2, monkeypatch, failure):
    product = pr25.product(images=((1, "https://legacy.test/1.jpg"),))
    before = gallery_rows(pr25, product.key)
    invalidate = AsyncMock()
    monkeypatch.setattr(cache, "invalidate", invalidate)
    if failure == "r2":
        r2.fail_on = 2
    else:
        replace = catalog_repository.update_galleries
        async def fail_after_write(db, product_key, rows):
            await replace(db, product_key, rows)
            await db.flush()
            raise SQLAlchemyError("Gallery write failed")
        monkeypatch.setattr(catalog_repository, "update_galleries", fail_after_write)

    response = pr25.staff_client().post(
        f"{PRODUCTS}/{product.key}/gallery", headers=pr25.origin,
        data={"gallery_key": str(before[0]["gallery_key"]), "order_no": "1"},
        files=[file("PNG"), file("JPEG")],
    )
    assert response.status_code == 503, response.text
    assert gallery_rows(pr25, product.key) == before
    assert not r2.objects
    assert set(r2.deleted) == set(r2.attempts[:1] if failure == "r2" else r2.attempts)
    invalidate.assert_not_awaited()


# AC-18: Giữ ảnh cuối của sản phẩm đang bán khi gửi bộ ảnh rỗng.
def test_uc14_ac18_cannot_remove_last_active_image(pr25, r2):
    product = pr25.product(images=((1, "https://legacy.test/1.jpg"),))
    response = pr25.staff_client().post(f"{PRODUCTS}/{product.key}/gallery", headers=pr25.origin)
    assert response.status_code == 409
    assert len(gallery_rows(pr25, product.key)) == 1
    assert not r2.deleted


# UC-14 AC-33: Không ghi đè ảnh trùng tên đã có trên R2.
def test_uc14_ac33_precondition_retry(r2):
    import asyncio
    from fastapi import UploadFile
    from app.modules.catalog import gallery_storage

    key = "sobie-products/SP-0001/do-boi.webp"
    existing = (b"existing", "image/webp", {})
    r2.objects[key] = existing
    source = io.BytesIO()
    exif = Image.Exif()
    exif[274] = 6
    Image.new("RGBA", (3, 2), (10, 20, 30, 128)).save(source, format="PNG", exif=exif)
    upload = UploadFile(source, filename="Đồ__Bơi.png")
    images = asyncio.run(gallery_storage.validate_images([upload]))
    attempted = {}
    url, = asyncio.run(gallery_storage.upload_images("SP-0001", images, attempted))
    assert re.fullmatch(r"sobie-products/SP-0001/do-boi-[0-9a-f]{6}\.webp", url.removeprefix(r2.base + "/"))
    assert list(attempted) == [url] and r2.objects[key] == existing
    with Image.open(io.BytesIO(r2.objects[url.removeprefix(r2.base + "/")][0])) as image:
        assert image.size == (2, 3)
        assert image.getchannel("A").getextrema() == (128, 128)

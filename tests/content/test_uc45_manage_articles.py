import logging
import os
import re
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from html import unescape
from pathlib import Path
from secrets import token_urlsafe
from threading import Thread
from time import monotonic, sleep

import asyncpg
import pytest
from redis import Redis
from redis.exceptions import TimeoutError as RedisTimeoutError
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.modules.content import article_html, cache
from app.modules.content.repository import articles as article_repository
from app.modules.content.services import _common
from app.modules.content.services import articles as service

URL = "/portal/content/articles"
MB_5 = 5 * 1024 * 1024
DEFAULT_IMAGE = "https://images.sobie.test/default-image.webp"


def form_content(response):
    return unescape(re.search(r'<textarea id="article-content"[^>]*>(.*?)</textarea>', response.text, re.S)[1])


def page_content(response):
    """Vùng nội dung của trang, không tính thanh bên và ô tìm kiếm chung của portal."""
    return response.text.split('id="portal-content"', 1)[1]


def create(staff, title="Chọn size", content="<p>Nội dung</p>", files=()):
    return staff.post(f"{URL}/new", data={"title": title, "content": content}, files=list(files) or None)


def edit(staff, key, title, content, files=(), **data):
    return staff.post(f"{URL}/{key}/edit", data={"title": title, "content": content, **data}, files=list(files) or None)


def set_status(staff, key, status):
    return staff.post(f"{URL}/{key}/status", data={"status": status})


def assert_saved(response):
    assert response.status_code == 303, response.text
    assert response.headers["location"].startswith(f"{URL}?notice=")


# UC-45 AC-1: Phân quyền portal
@pytest.mark.parametrize("role", ["admin", "customer"])
def test_uc45_ac1_only_employee_manages_articles(pr25, articles, redis, role):
    key = articles.add("Bài bí mật")
    before = articles.rows()
    if role == "customer":
        browser = pr25.client(pr25.customer())
        browser.cookies.set("portal_session", browser.cookies["storefront_session"])
    else:
        token, now = token_urlsafe(32), datetime.now(UTC)
        pr25.sql("""
            INSERT INTO identity.session (
                session_account_key, session_token_hash, session_created_at, session_last_seen_at, session_expires_at
            ) SELECT account_key, $1, $2, $2, $3 FROM identity.account
            JOIN identity.role ON role_key = account_role_key WHERE role_code = 'admin' LIMIT 1
        """, sha256(token.encode()).hexdigest(), now, now + timedelta(hours=1))
        browser = pr25.client()
        browser.cookies.set("portal_session", token)
    browser.headers.update(pr25.origin)
    responses = [
        browser.get(URL),
        create(browser, "Bài lạ"),
        edit(browser, key, "Bài lạ", "<p>Lạ</p>"),
        set_status(browser, key, "HIDDEN"),
        set_status(browser, key, "VISIBLE"),
        browser.post(f"{URL}/{key}/delete", data={"confirm": "yes"}),
        browser.post(f"{URL}/order", data={"article_key": [str(key)]}),
    ]
    for response in responses:
        if role == "admin":
            assert response.status_code == 403
        else:
            assert response.status_code == 303 and response.headers["location"].endswith("/login")
        assert "Bài bí mật" not in response.text and str(key) not in response.text
    assert articles.rows() == before and redis.deleted == []


# UC-45 AC-2: Danh sách quản lý
def test_uc45_ac2_lists_every_article_in_saved_order(articles, staff):
    titles = [f"Bài số {number:02d}" for number in range(1, 14)]
    for index, title in enumerate(titles):
        articles.add(title, slug=f"bai-{index}", status="HIDDEN" if index in (1, 3, 6, 8, 11) else "VISIBLE")
    response = staff.get(URL)
    assert response.status_code == 200
    assert re.findall(r'data-title="([^"]+)"', response.text) == titles
    badges = re.findall(r'class="status-badge[^"]*">([^<]+)<', response.text)
    assert badges.count("Ẩn") == 5 and badges.count("Hiển thị") == 8
    assert "Phân trang" not in response.text and "page=" not in page_content(response)


# UC-45 AC-3: Tạo bài không có ảnh
def test_uc45_ac3_new_article_is_hidden_and_last(articles, staff, r2):
    articles.add("Bài một")
    articles.add("Bài hai")
    started = datetime.now(UTC)
    assert_saved(create(staff, "Đồ bơi mùa hè", "<p>Mặc gì đi biển?</p>"))
    assert articles.titles() == ["Bài một", "Bài hai", "Đồ bơi mùa hè"]
    row = articles.rows()[2]
    assert row["article_status"] == "HIDDEN" and row["article_slug"] == "do-boi-mua-he"
    assert row["article_content"] == "<p>Mặc gì đi biển?</p>" and row["article_cover_image_url"] is None
    assert row["article_created_at"] == row["article_updated_at"]
    assert started <= row["article_created_at"] <= datetime.now(UTC)
    assert row["article_created_at"].utcoffset() == timedelta(0)
    assert articles.detail("do-boi-mua-he") is None
    assert r2.attempts == []


# UC-45 AC-4: Giới hạn tiêu đề
def test_uc45_ac4_title_length_after_trimming(articles, staff):
    assert "Vui lòng nhập tiêu đề" in create(staff, "   ").text
    assert articles.rows() == []
    assert_saved(create(staff, f"  {'ơ' * 255}  "))
    assert [row["article_title"] for row in articles.rows()] == ["ơ" * 255]
    response = create(staff, f"  {'ơ' * 256}  ")
    assert response.status_code == 400 and "Tiêu đề tối đa 255 ký tự" in response.text
    assert len(articles.rows()) == 1


# UC-45 AC-5: Bài mẫu trong seed.sql đi qua bộ lọc không đổi
def test_uc45_ac5_seed_articles_pass_filter_unchanged():
    seed = (Path(__file__).parents[2] / "infra/postgres/seed.sql").read_text(encoding="utf-8")
    section = seed[seed.index("INSERT INTO content.article"):]
    contents = [
        "".join(re.findall(r"'(<(?:[^']|'')*>)'", row)).replace("''", "'")
        for row in re.split(r"\n  \(\d, ", section)[1:]
    ]
    assert len(contents) == 3
    for content in contents:
        cleaned = article_html.clean(content)
        assert cleaned.html == content and len(cleaned.image_urls) == 1


# UC-45 AC-6: Lọc trên máy chủ
def test_uc45_ac6_server_filters_content(articles, staff):
    assert_saved(create(staff, "Lọc nội dung", """
        <p onclick="alert(1)" style="color:red">Bơi</p><script>alert(2)</script>
        <a href="javascript:alert(3)">liên kết</a><video src="https://example.org/a.mp4">video</video>
        <img src="https://example.org/boi.jpg" onerror="alert(4)">
    """))
    content = articles.rows()[0]["article_content"]
    assert "<p>Bơi</p>" in content and 'src="https://example.org/boi.jpg"' in content
    for text_ in ("script", "alert", "onclick", "onerror", "javascript", "video", "style"):
        assert text_ not in content


# UC-45 AC-6: Lọc trên máy chủ, các cách lách bộ lọc thường gặp
@pytest.mark.parametrize(("dirty", "expected"), [
    ('<ScRiPt>alert(1)</sCrIpT>Bơi', "<p>Bơi</p>"),
    ("<scr<script>ipt>alert(1)</script>Bơi", None),
    ("<script/>alert(1)</script>Bơi", "<p>Bơi</p>"),
    ("<svg><script>alert(1)</script><a href='javascript:x'>x</a></svg>Bơi", "<p>Bơi</p>"),
    ("<svg/onload=alert(1)>Bơi", ""),
    ("<math><mi xlink:href='javascript:x'>x</mi></math>Bơi", "<p>Bơi</p>"),
    ("<!--<img src=x onerror=alert(1)>-->Bơi", "<p>Bơi</p>"),
    ("<![if x]>Bơi<![endif]>", "<p>Bơi</p>"),
    ("<style>p{background:url(javascript:x)}</style>Bơi", "<p>Bơi</p>"),
    ("<iframe srcdoc='<script>alert(1)</script>'></iframe>Bơi", "<p>Bơi</p>"),
    ("&lt;script&gt;alert(1)&lt;/script&gt;", "<p>&lt;script&gt;alert(1)&lt;/script&gt;</p>"),
    ("<a href='&#106;ava&#x73;cript:alert(1)'>Bơi</a>", "<p>Bơi</p>"),
    ("<a href='jav\tascript:alert(1)'>Bơi</a>", "<p>Bơi</p>"),
    ("<a href='\x01 JaVaScRiPt:alert(1)'>Bơi</a>", "<p>Bơi</p>"),
    ("<a href='data:text/html,x'>Bơi</a>", "<p>Bơi</p>"),
    ("<a href='//example.org'>Bơi</a>", "<p>Bơi</p>"),
    ("<a href='https://example.org/?a=1&b=2'>Bơi</a>", '<p><a href="https://example.org/?a=1&amp;b=2">Bơi</a></p>'),
    ("<a href='/pages/size-guide'>Bơi</a>", '<p><a href="/pages/size-guide">Bơi</a></p>'),
    ("""<img src='https://example.org/a.jpg' alt='"><script>alert(1)</script>'>""",
     '<p><img src="https://example.org/a.jpg" alt="&quot;&gt;&lt;script&gt;alert(1)&lt;/script&gt;"></p>'),
    ("<img src='x' src='https://example.org/a.jpg'>Bơi", "<p>Bơi</p>"),
    ("<img src='https:evil'>Bơi", "<p>Bơi</p>"),
    ("<b>Đậm<p>Bơi</b></i></div>", "<p><strong>Đậm</strong></p><p>Bơi</p>"),
    ("<ul><li>Một<li>Hai<ol><li>Ba", "<ul><li>Một</li><li>Hai<ol><li>Ba</li></ol></li></ul>"),
    ("<div>Một</div><div>Hai</div>", "<p>Một</p><p>Hai</p>"),
    ("Bơi\x00<img src='https://example.org/a.jpg", "<p>Bơi&lt;img src='https://example.org/a.jpg</p>"),
])
def test_uc45_ac6_filter_resists_common_attacks(dirty, expected):
    cleaned = article_html.clean(dirty).html
    if expected is not None:
        assert cleaned == expected
    assert not re.search(r"<(?!/?(?:h2|h3|p|br|strong|em|ul|ol|li|a|img)\b)", cleaned)
    assert article_html.clean(cleaned).html == cleaned


# UC-45 AC-7: Kiểm tra nội dung sau lọc
@pytest.mark.parametrize(("content", "saved"), [
    ("", False),
    ("<script>alert(1)</script>", False),
    ('<img src="javascript:alert(1)">', False),
    ('<img src="data:image/png;base64,AA==">', False),
    ('<img src="http://example.org/a.jpg">', True),
    ('<img src="https://example.org/a.jpg">', True),
    ('<img src="upload:0">', True),
])
def test_uc45_ac7_content_needs_text_or_image(articles, staff, r2, picture, content, saved):
    files = [("content_image", ("anh.png", picture(), "image/png"))] if "upload" in content else []
    response = create(staff, "Kiểm tra nội dung", content, files)
    if not saved:
        assert response.status_code == 400 and "Vui lòng nhập nội dung có chữ hoặc ảnh" in response.text
        assert articles.rows() == []
        return
    assert_saved(response)
    src = re.search(r'<img src="([^"]+)"', articles.rows()[0]["article_content"])[1]
    if files:
        assert src == f"{r2.base}/sobie-blog/kiem-tra-noi-dung/anh.webp" and r2.has(src)
    else:
        assert src in content


# UC-45 AC-8: Định dạng và dung lượng ảnh
@pytest.mark.parametrize("position", ["cover_image", "content_image"])
@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "WEBP"])
def test_uc45_ac8_accepts_5_mb_images(articles, staff, r2, picture, fmt, position):
    content = "<p>Có ảnh</p>" + ('<img src="upload:0" alt="Áo bơi">' if position == "content_image" else "")
    # Đuôi tệp và kiểu khai báo sai, chỉ chữ ký tệp là đúng.
    image = ("Áo bơi.txt", picture(fmt, size=MB_5), "text/plain")
    assert_saved(create(staff, "Ảnh bài viết", content, [(position, image)]))
    row = articles.rows()[0]
    url = f"{r2.base}/sobie-blog/anh-bai-viet/ao-boi.webp"
    assert r2.has(url) and list(r2.objects) == ["sobie-blog/anh-bai-viet/ao-boi.webp"]
    if position == "cover_image":
        assert row["article_cover_image_url"] == url
    else:
        assert f'<img src="{url}" alt="Áo bơi">' in row["article_content"]


# UC-45 AC-9: Từ chối toàn bộ lần lưu
@pytest.mark.parametrize("position", ["cover_image", "content_image"])
@pytest.mark.parametrize("failure", ["signature", "too_large", "r2"])
def test_uc45_ac9_image_error_rejects_whole_save(articles, staff, r2, redis, picture, failure, position):
    old = r2.add("anh-cu")
    key = articles.add("Bài A", slug="bai-a", cover=old)
    before = articles.rows()
    good = ("tot.png", picture(), "image/png")
    bad = {
        "signature": ("gia.jpg", b"GIF89a khong phai JPEG", "image/jpeg"),
        "too_large": ("to.png", picture(size=MB_5 + 1), "image/png"),
        "r2": good,
    }[failure]
    other = "content_image" if position == "cover_image" else "cover_image"
    if failure == "r2":
        r2.fail_on = 1 if position == "cover_image" else 2
    response = edit(
        staff, key, "Bài A sửa", '<p>Vừa <strong>nhập</strong></p><p><img src="upload:0"></p>',
        [(position, bad), (other, good)],
    )
    assert response.status_code == (503 if failure == "r2" else 400)
    assert {
        "signature": "Ảnh gia.jpg không phải ảnh JPEG, PNG hoặc WebP hợp lệ.",
        "too_large": "Ảnh to.png vượt quá 5 MB.",
        "r2": "Không thể tải ảnh tot.png lên R2",
    }[failure] in response.text
    assert 'value="Bài A sửa"' in response.text
    assert form_content(response) == "<p>Vừa <strong>nhập</strong></p>"
    assert articles.rows() == before and redis.deleted == []
    assert r2.has(old) and len(r2.objects) == 1


# UC-45 AC-10: Trùng địa chỉ
def test_uc45_ac10_duplicate_slug_gets_number(articles, staff):
    assert_saved(create(staff, "Chọn size đồ bơi"))
    assert_saved(create(staff, "Chọn size: đồ bơi!"))
    assert [row["article_slug"] for row in articles.rows()] == ["chon-size-do-boi", "chon-size-do-boi-2"]
    response = create(staff, "???")
    assert response.status_code == 400 and "ít nhất một chữ cái hoặc chữ số" in response.text
    assert len(articles.rows()) == 2


# UC-45 AC-10: Trùng địa chỉ khi hai yêu cầu đồng thời
def test_uc45_ac10_concurrent_duplicate_slug(pr25, articles):
    browsers = [pr25.staff_client() for _ in range(2)]
    responses = []
    for browser in browsers:
        browser.headers.update(pr25.origin)
        # Mở kết nối đầu tiên của engine trước, vì khóa khởi tạo của nó không dùng chung được giữa hai event loop.
        assert browser.get(URL).status_code == 200

    def send(browser):
        responses.append(create(browser, "Chọn size đồ bơi"))

    threads = [Thread(target=send, args=(browser,)) for browser in browsers]
    pr25.sql("BEGIN")
    try:
        pr25.sql("SELECT pg_advisory_xact_lock(hashtextextended('content.article', 0))")
        for thread in threads:
            thread.start()
        deadline = monotonic() + 15
        while pr25.sql("SELECT count(*) FROM pg_locks WHERE locktype = 'advisory' AND NOT granted")[0][0] < 2:
            assert monotonic() < deadline, "Hai yêu cầu không cùng chờ khóa bài viết"
            sleep(0.05)
    finally:
        pr25.sql("COMMIT")
        for thread in threads:
            thread.join(timeout=30)
    assert [response.status_code for response in responses] == [303, 303]
    assert [(row["article_order_no"], row["article_slug"]) for row in articles.rows()] == [
        (1, "chon-size-do-boi"), (2, "chon-size-do-boi-2"),
    ]


# UC-45 AC-11: Sửa nội dung
def test_uc45_ac11_edit_content_keeps_identity(articles, staff, monkeypatch):
    created = datetime(2026, 12, 23, 3, tzinfo=UTC)
    edited = datetime(2026, 12, 25, 20, tzinfo=UTC)
    articles.add("Bài đầu", slug="bai-dau")
    key = articles.add("Bài A", slug="dia-chi-cu", created_at=created)
    articles.add("Bài cuối", slug="bai-cuoi")
    before = articles.get(key)
    monkeypatch.setattr(service, "_now", lambda: edited)
    assert_saved(edit(staff, key, "Bài A", "<p>Nội dung mới</p>"))
    assert articles.get(key) == before | {"article_content": "<p>Nội dung mới</p>", "article_updated_at": edited}
    assert articles.titles() == ["Bài đầu", "Bài A", "Bài cuối"]
    assert articles.detail("dia-chi-cu").content == "<p>Nội dung mới</p>"


# UC-45 AC-12: Đổi tiêu đề
def test_uc45_ac12_new_title_moves_article_to_new_slug(articles, staff):
    key = articles.add("Chọn size", slug="chon-size")
    assert_saved(edit(staff, key, "Bảo quản đồ bơi", "<p>Nội dung</p>"))
    assert articles.get(key)["article_slug"] == "bao-quan-do-boi"
    assert articles.detail("bao-quan-do-boi").title == "Bảo quản đồ bơi"
    assert articles.detail("chon-size") is None


# UC-45 AC-13: Gỡ ảnh đại diện
def test_uc45_ac13_remove_cover_uses_default_image(articles, staff, r2):
    cover, inline = r2.add("dai-dien"), r2.add("noi-dung")
    content = f'<p>Chữ</p><p><img src="{inline}" alt=""></p>'
    key = articles.add("Bài A", slug="bai-a", cover=cover, content=content)
    assert_saved(edit(staff, key, "Bài A", content, remove_cover="1"))
    row = articles.get(key)
    assert row["article_cover_image_url"] is None and row["article_content"] == content
    assert articles.detail("bai-a").cover_image_url == DEFAULT_IMAGE
    assert f'src="{DEFAULT_IMAGE}"' in staff.get(URL).text
    assert r2.has(inline) and not r2.has(cover)


# UC-45 AC-14: Hiện lần đầu và hiện lặp
def test_uc45_ac14_first_show_moves_last_and_repeat_keeps_order(articles, staff):
    first = articles.add("A", status="HIDDEN")
    second = articles.add("B")
    articles.add("C")
    for key in (first, second):
        assert_saved(set_status(staff, key, "VISIBLE"))
        assert articles.titles() == ["B", "C", "A"]
        assert {row["article_status"] for row in articles.rows()} == {"VISIBLE"}


# UC-45 AC-15: Ẩn rồi hiện lại
def test_uc45_ac15_hide_then_show_again(articles, staff, redis):
    key = articles.add("A", slug="bai-a")
    articles.add("B")
    articles.add("C")
    assert_saved(set_status(staff, key, "HIDDEN"))
    assert articles.visible() == articles.visible(limit=3) == ["B", "C"]
    assert articles.detail("bai-a") is None
    assert_saved(set_status(staff, key, "VISIBLE"))
    assert articles.visible() == articles.visible(limit=3) == ["B", "C", "A"]
    assert articles.detail("bai-a").title == "A"
    assert redis.deleted == [(cache.VISIBLE_ARTICLES,)] * 2


# UC-45 AC-17: Xác nhận xóa
def test_uc45_ac17_delete_cleans_only_unused_images(articles, staff, r2):
    cover, inline, shared = r2.add("rieng-1"), r2.add("rieng-2"), r2.add("chung")
    seed = r2.add("anh-mau", owner="sobie-seed-asset")
    images = "".join(f'<p><img src="{url}" alt=""></p>' for url in (inline, shared, seed))
    key = articles.add("A", slug="bai-a", cover=cover, content=images)
    articles.add("B", content=f'<p><img src="{shared}" alt=""></p>')
    assert staff.post(f"{URL}/{key}/delete", data={}).status_code == 400
    assert articles.titles() == ["A", "B"]
    assert_saved(staff.post(f"{URL}/{key}/delete", data={"confirm": "yes"}))
    assert articles.titles() == ["B"]
    assert articles.detail("bai-a") is None
    assert staff.get(f"{URL}/{key}/edit").status_code == 404
    assert sorted(r2.deleted) == sorted([cover, inline])
    assert r2.has(shared) and r2.has(seed)


# UC-45 AC-20: Danh sách cũ
@pytest.mark.parametrize("change", ["added", "deleted"])
def test_uc45_ac20_stale_order_is_rejected(pr25, articles, staff, redis, change):
    keys = [articles.add(title) for title in "ABC"]
    if change == "added":
        articles.add("D")
        expected = ["A", "B", "C", "D"]
    else:
        pr25.sql("DELETE FROM content.article WHERE article_key = $1", keys[1])
        expected = ["A", "C"]
    response = staff.post(f"{URL}/order", data={"article_key": [str(key) for key in reversed(keys)]})
    assert response.status_code == 409
    assert "Danh sách bài viết đã thay đổi" in response.text and "tải lại trang" in response.text
    assert re.findall(r'data-title="([^"]+)"', response.text) == expected
    assert articles.titles() == expected and redis.deleted == []


# UC-45 AC-21: Dọn ảnh khi sửa
def test_uc45_ac21_edit_cleans_replaced_images(articles, staff, r2, picture):
    cover, inline, shared = r2.add("rieng-1"), r2.add("rieng-2"), r2.add("chung")
    key = articles.add("A", cover=cover, content=f'<p>Chữ<img src="{inline}" alt=""><img src="{shared}" alt=""></p>')
    articles.add("B", cover=shared)
    assert_saved(edit(staff, key, "A", "<p>Chữ</p>", [("cover_image", ("moi.png", picture(), "image/png"))]))
    new = articles.get(key)["article_cover_image_url"]
    assert new == f"{r2.base}/sobie-blog/a/moi.webp"
    assert sorted(r2.deleted) == sorted([cover, inline])
    assert r2.has(new) and r2.has(shared)


# UC-45 AC-22: Rollback
def test_uc45_ac22_rollback_keeps_old_data_and_cleans_new_images(articles, staff, r2, redis, picture, monkeypatch):
    old = r2.add("anh-cu")
    key = articles.add("A", cover=old)
    articles.add("B")
    before = articles.rows()
    update = article_repository.update_a_article

    async def fail_after_write(db, article):
        await update(db, article)
        raise OperationalError(None, None, OSError("mất kết nối giữa transaction"))

    monkeypatch.setattr(article_repository, "update_a_article", fail_after_write)
    image = (picture(), "image/png")
    response = edit(staff, key, "A mới", '<p><img src="upload:0"></p>', [
        ("cover_image", ("mot.png", *image)), ("content_image", ("hai.png", *image)),
    ])
    assert response.status_code == 503 and "Không thể lưu dữ liệu" in response.text
    assert articles.rows() == before and redis.deleted == []
    assert r2.attempts == ["sobie-blog/a-moi/mot.webp", "sobie-blog/a-moi/hai.webp"]
    assert sorted(r2.deleted) == [f"{r2.base}/sobie-blog/a-moi/hai.webp", f"{r2.base}/sobie-blog/a-moi/mot.webp"]
    assert r2.has(old)


# UC-45 AC-23: Chưa rõ kết quả commit
@pytest.mark.parametrize("committed", [False, True])
def test_uc45_ac23_unknown_commit_keeps_image(articles, staff, r2, redis, picture, monkeypatch, caplog, committed):
    @asynccontextmanager
    async def lose_connection(session):
        async with session.begin():
            yield session
            if not committed:
                # Kết nối bị ngắt ngay trước khi lệnh COMMIT tới PostgreSQL.
                pid = (await session.exec(text("SELECT pg_backend_pid()"))).scalar_one()
                killer = await asyncpg.connect(os.environ["UC01_TEST_DATABASE_URL"])
                await killer.fetch("SELECT pg_terminate_backend($1)", pid)
                await killer.close()
        # Hoặc PostgreSQL đã lưu nhưng ứng dụng không nhận được trả lời.
        raise ConnectionResetError("mất kết nối khi commit")

    monkeypatch.setattr(_common, "transaction", lose_connection)
    response = create(staff, "Bài mới", "<p>Chữ</p>", [("cover_image", ("moi.png", picture(), "image/png"))])
    assert response.status_code == 503 and "Chưa xác nhận được bài viết đã lưu hay chưa" in response.text
    url = f"{r2.base}/sobie-blog/bai-moi/moi.webp"
    assert r2.has(url) and r2.deleted == [] and redis.deleted == []
    assert any("Chưa rõ kết quả commit" in item.getMessage() and url in item.getMessage()
               for item in caplog.records if item.levelno >= logging.ERROR)
    assert articles.titles() == (["Bài mới"] if committed else [])


# UC-45 AC-24: Xóa cache sau commit
def test_uc45_ac24_cache_deleted_after_each_commit(articles, staff, redis):
    seen = []

    async def read_committed():
        connection = await asyncpg.connect(os.environ["UC01_TEST_DATABASE_URL"])
        rows = await connection.fetch(
            "SELECT article_title, article_status FROM content.article ORDER BY article_order_no",
        )
        await connection.close()
        seen.append([tuple(row) for row in rows])

    redis.on_delete = read_committed
    other = articles.add("B")
    assert_saved(create(staff, "A"))
    key = next(row["article_key"] for row in articles.rows() if row["article_title"] == "A")
    assert_saved(edit(staff, key, "A2", "<p>Sửa</p>"))
    assert_saved(set_status(staff, key, "VISIBLE"))
    assert_saved(set_status(staff, key, "HIDDEN"))
    assert_saved(staff.post(f"{URL}/order", data={"article_key": [str(key), str(other)]}))
    assert_saved(staff.post(f"{URL}/{key}/delete", data={"confirm": "yes"}))
    b = ("B", "VISIBLE")
    assert seen == [
        [b, ("A", "HIDDEN")], [b, ("A2", "HIDDEN")], [b, ("A2", "VISIBLE")], [b, ("A2", "HIDDEN")],
        [("A2", "HIDDEN"), b], [b],
    ]
    assert redis.deleted == [(cache.VISIBLE_ARTICLES,)] * 6


# UC-45 AC-25: Redis lỗi
def test_uc45_ac25_cache_failure_keeps_committed_change(articles, staff, redis, caplog):
    key = articles.add("A", slug="bai-a")
    store = Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)
    store.set(cache.VISIBLE_ARTICLES, "ban-cu", ex=120)

    async def time_out():
        raise RedisTimeoutError("DEL hết giờ")

    redis.on_delete = time_out
    try:
        assert_saved(set_status(staff, key, "HIDDEN"))
        assert "Đã ẩn bài viết." in staff.get(f"{URL}?notice=hidden").text
        assert len(redis.deleted) == 4
        warnings = [item for item in caplog.records if "Redis DEL content:visible_articles failed" in item.getMessage()]
        assert [item.levelno for item in warnings] == [logging.WARNING]
        assert articles.detail("bai-a") is None
        assert store.get(cache.VISIBLE_ARTICLES) == "ban-cu"
        assert 0 < store.ttl(cache.VISIBLE_ARTICLES) <= 120
    finally:
        store.delete(cache.VISIBLE_ARTICLES)
        store.close()


# UC-45 AC-26: Không cache portal
def test_uc45_ac26_portal_pages_are_not_cached(articles, staff):
    key = articles.add("Bài trong DB", status="HIDDEN")
    store = Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)
    store.set(cache.VISIBLE_ARTICLES, '["Bài trong cache"]', ex=120)
    try:
        keys = set(store.keys())
        pages = [staff.get(path) for path in (URL, f"{URL}/new", f"{URL}/{key}/edit")]
        for page in pages:
            assert page.status_code == 200 and page.headers["cache-control"] == "no-store"
        assert re.findall(r'data-title="([^"]+)"', pages[0].text) == ["Bài trong DB"]
        assert "Bài trong cache" not in pages[0].text
        assert set(store.keys()) == keys
    finally:
        store.delete(cache.VISIBLE_ARTICLES)
        store.close()


# UC-45 AC-27: Giới hạn chức năng
def test_uc45_ac27_no_out_of_scope_features(articles, staff):
    key = articles.add("Bài một")
    for path in (URL, f"{URL}/new", f"{URL}/{key}/edit"):
        content = page_content(staff.get(path))
        for feature in ("hẹn giờ", "bình luận", "chia sẻ", "phân loại", "danh mục", "tìm kiếm", "xem trước"):
            assert feature not in content.lower(), (path, feature)
        assert not re.search(r'type="(?:search|date|datetime-local|time)"', content)


# UC-45 AC-28: Giới hạn số ký tự của nội dung
def test_uc45_ac28_content_length_counts_visible_text(articles, staff):
    def content(length):
        words = "ơ" * (length - 4)
        return f'<h2>a&amp;</h2><p><strong> b</strong>{words}<img src="https://example.org/a.jpg" alt="Áo bơi"></p>'

    assert_saved(create(staff, "Vừa đủ", content(20_000)))
    assert [row["article_content"] for row in articles.rows()] == [content(20_000)]
    response = create(staff, "Quá dài", content(20_001))
    assert response.status_code == 400
    assert "Nội dung tối đa 20.000 ký tự, hiện có 20.001 ký tự." in response.text
    assert form_content(response) == content(20_001)
    assert articles.titles() == ["Vừa đủ"]

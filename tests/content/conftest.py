import asyncio
from io import BytesIO
from types import SimpleNamespace

import pytest
from botocore.exceptions import ClientError

from app.config.settings import Config
from app.modules.content import article_images, cache
from app.shared.slugs import slugify


class R2:
    base = "https://images.sobie.test"

    def __init__(self):
        self.objects = {}
        self.attempts = []
        self.deleted = []
        self.fail_on = None

    def add(self, name, owner="sobie-article-image"):
        """Ảnh đã có sẵn trên R2, trả URL công khai."""
        key = f"sobie-blog/bai-cu/{name}.webp"
        self.objects[key] = (b"", {"owner": owner, "write-id": "cu"})
        return f"{self.base}/{key}"

    def has(self, url):
        return url.removeprefix(f"{self.base}/") in self.objects

    def put_object(self, *, Key, Body, ContentType, Metadata, IfNoneMatch, **_):
        self.attempts.append(Key)
        assert IfNoneMatch == "*" and ContentType == "image/webp"
        assert Metadata["owner"] == "sobie-article-image" and Metadata["write-id"]
        if Key in self.objects:
            raise ClientError({"Error": {"Code": "PreconditionFailed"}}, "PutObject")
        if len(self.attempts) == self.fail_on:
            raise ClientError({"Error": {"Code": "ServiceUnavailable"}}, "PutObject")
        self.objects[Key] = (Body.read(), Metadata)

    def head_object(self, *, Key, **_):
        if Key not in self.objects:
            raise ClientError({"Error": {"Code": "404"}}, "HeadObject")
        return {"Metadata": self.objects[Key][1]}

    def delete_object(self, *, Key, **_):
        self.deleted.append(f"{self.base}/{Key}")
        del self.objects[Key]


@pytest.fixture(autouse=True)
def r2(monkeypatch):
    storage = R2()
    monkeypatch.setattr(Config, "R2_PUBLIC_BASE_URL", storage.base)
    monkeypatch.setattr(article_images, "_r2_client", lambda: storage)
    return storage


@pytest.fixture(autouse=True)
def redis(monkeypatch):
    """Redis giả ghi lại từng lần DEL. Gán `on_delete` để chạy thêm việc trong lúc DEL."""
    calls = SimpleNamespace(deleted=[], on_delete=None)

    async def delete(*keys):
        calls.deleted.append(keys)
        if calls.on_delete is not None:
            await calls.on_delete()

    monkeypatch.setattr(cache, "get_redis", lambda: SimpleNamespace(delete=delete))
    return calls


@pytest.fixture
def articles(pr25):
    """Bảng bài viết rỗng, trả lại bài mẫu khi xong."""
    saved = pr25.sql("DELETE FROM content.article RETURNING *")

    def add(title, *, slug=None, content="<p>Nội dung</p>", status="VISIBLE", cover=None, created_at=None):
        return pr25.sql("""
            INSERT INTO content.article (
                article_title, article_slug, article_content, article_status, article_cover_image_url,
                article_order_no, article_created_at, article_updated_at
            ) SELECT $1, $2, $3, $4, $5, COALESCE(max(article_order_no), 0) + 1,
                     COALESCE($6, now()), COALESCE($6, now())
            FROM content.article RETURNING article_key
        """, title, slug or slugify(title), content, status, cover, created_at)[0][0]

    def rows():
        return [dict(row) for row in pr25.sql("SELECT * FROM content.article ORDER BY article_order_no")]

    def titles():
        return [row["article_title"] for row in rows()]

    def get(key):
        return dict(pr25.sql("SELECT * FROM content.article WHERE article_key = $1", key)[0])

    def visible(limit=None):
        """Tiêu đề phía khách nhận qua facade; trang khách thuộc UC-44."""
        from app.modules.content import facade

        return [item.title for item in asyncio.run(facade.visible_articles(pr25.sessions, limit=limit))]

    def detail(slug):
        from app.modules.content import facade

        return asyncio.run(facade.visible_article(pr25.sessions, slug))

    try:
        yield SimpleNamespace(add=add, rows=rows, titles=titles, get=get, visible=visible, detail=detail)
    finally:
        pr25.sql("DELETE FROM content.article")
        for row in saved:
            columns = ", ".join(row.keys())
            values = ", ".join(f"${index}" for index in range(1, len(row) + 1))
            pr25.sql(f"INSERT INTO content.article ({columns}) VALUES ({values})", *row.values())


@pytest.fixture
def staff(pr25):
    browser = pr25.staff_client()
    browser.headers.update(pr25.origin)
    return browser


@pytest.fixture(scope="session")
def picture():
    """Ảnh hợp lệ, độn byte vào cuối tệp để đạt đúng dung lượng cần thử."""
    from PIL import Image

    def make(fmt="PNG", *, size=None):
        data = BytesIO()
        Image.new("RGB", (4, 3), "navy").save(data, format=fmt)
        content = data.getvalue()
        return content if size is None else content.ljust(size, b"\0")

    return make

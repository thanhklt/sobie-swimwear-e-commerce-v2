from contextlib import ExitStack
from io import BytesIO

import pytest
from botocore.exceptions import ClientError
from PIL import Image

from app.config.settings import Config
from app.modules.catalog import gallery_storage


class R2:
    def __init__(self):
        self.objects = {}
        self.attempts = []
        self.deleted = []
        self.fail_on = None

    def put_object(self, *, Key, Body, ContentType, ContentLength, Metadata, IfNoneMatch, **_):
        self.attempts.append(Key)
        assert IfNoneMatch == "*"
        if Key in self.objects:
            raise ClientError({"Error": {"Code": "PreconditionFailed"}}, "PutObject")
        assert Metadata["owner"] == "sobie-product-gallery" and Metadata["write-id"]
        data = Body.read()
        assert len(data) == ContentLength
        assert ContentType == "image/webp"
        with Image.open(BytesIO(data)) as image:
            assert image.format == "WEBP"
            image.load()
        if len(self.attempts) == self.fail_on:
            raise ClientError({"Error": {"Code": "ServiceUnavailable"}}, "PutObject")
        self.objects[Key] = (data, ContentType, Metadata)

    def head_object(self, *, Key, **_):
        if Key not in self.objects:
            raise ClientError({"Error": {"Code": "404"}}, "HeadObject")
        return {"Metadata": self.objects[Key][2]}

    def delete_object(self, *, Key, **_):
        self.deleted.append(Key)
        del self.objects[Key]


@pytest.fixture
def r2(monkeypatch):
    storage = R2()
    storage.base = "https://images.sobie.test"
    monkeypatch.setattr(Config, "R2_PUBLIC_BASE_URL", storage.base)
    monkeypatch.setattr(gallery_storage, "_r2_client", lambda: storage)
    return storage


@pytest.fixture
def catalog_product(pr25):
    with ExitStack() as cleanup:
        def taxonomy_key(table, name, size_type="APPAREL"):
            columns, placeholders, values = f"{table}_name", "$1", (name,)
            if table == "category":
                columns += ", category_size_type"
                placeholders += ", $2"
                values += (size_type,)
            if table == "collection":
                columns += ", collection_banner_image_url"
                placeholders += ", $2"
                values += ("https://images.sobie.test/sobie-collections/he-2026/he-2026.webp",)
            inserted = pr25.sql(f"""
                INSERT INTO catalog.{table} ({columns}) VALUES ({placeholders})
                ON CONFLICT ({table}_name) DO NOTHING RETURNING {table}_key
            """, *values)
            if inserted:
                key = inserted[0][0]
                cleanup.callback(pr25.sql, f"DELETE FROM catalog.{table} WHERE {table}_key = $1", key)
                return key
            return pr25.sql(f"SELECT {table}_key FROM catalog.{table} WHERE {table}_name = $1", name)[0][0]

        def product(name, category, gender, *, size="S", price=300_000, collections=()):
            item = pr25.product(variants=((size, price, 5),))
            original_category = item.category_key
            size_type = "FREE" if size == "Free size" else "SHOES" if size.isdecimal() else "APPAREL"
            item.category_key = taxonomy_key("category", category, size_type)
            cleanup.callback(
                pr25.sql, "UPDATE catalog.product SET product_category_key = $2 WHERE product_key = $1",
                item.key, original_category,
            )
            item.gender_key = taxonomy_key("gender", gender)
            for collection in collections:
                collection_key = taxonomy_key("collection", collection)
                pr25.sql("""
                    INSERT INTO catalog.product_collection (
                        product_collection_product_key, product_collection_collection_key
                    ) VALUES ($1, $2)
                """, item.key, collection_key)
                cleanup.callback(pr25.sql, """
                    DELETE FROM catalog.product_collection
                    WHERE product_collection_product_key = $1 AND product_collection_collection_key = $2
                """, item.key, collection_key)
            pr25.sql("""
                UPDATE catalog.product
                SET product_name = $2, product_gender_key = $3, product_category_key = $4
                WHERE product_key = $1
            """, item.key, name, item.gender_key, item.category_key)
            return item

        yield product


@pytest.fixture
def empty_home_collection_slots(pr25):
    existing = pr25.sql("""
        UPDATE catalog.collection SET collection_home_order_no = NULL
        FROM (
            SELECT collection_key, collection_home_order_no AS position FROM catalog.collection
            WHERE collection_home_order_no IS NOT NULL
        ) AS selected
        WHERE catalog.collection.collection_key = selected.collection_key
        RETURNING selected.collection_key, selected.position
    """)
    try:
        yield
    finally:
        for key, position in existing:
            pr25.sql("""
                UPDATE catalog.collection SET collection_home_order_no = $2 WHERE collection_key = $1
            """, key, position)

# C20 — POST /portal/catalog/taxonomy/{kind}/{key}/delete

Nhận `confirm=yes`. Danh mục phải có 0 sản phẩm. FK RESTRICT bảo vệ danh mục được sử dụng. Khóa ngoại CASCADE dọn liên kết khi xóa bộ sưu tập. Form staff trả `Cache-Control: no-store` và `Vary: HX-Request`.

```mermaid
sequenceDiagram
    actor Browser as Trình duyệt (Nhân viên)
    participant Router as catalog.routers.portal_taxonomy
    participant RouterCommon as catalog.routers._portal
    participant Service as catalog.services.taxonomy
    participant Common as catalog.services._common
    participant Repo as catalog.repository.taxonomy
    participant Cache as catalog.cache
    participant DB as PostgreSQL
    participant Redis
    participant Images as catalog.repository.products
    participant Storage as catalog.gallery_storage
    participant R2 as Cloudflare R2

    Browser->>Router: staff_taxonomy_delete() — POST /portal/catalog/taxonomy/{kind}/{key}/delete
    Note over Router: _employee → require_roles(Role.EMPLOYEE). _CatalogStaffRoute: thiếu phiên 401, sai vai trò 403, kind sai 404, key sai 400
    Router->>RouterCommon: _submit(submission, request, ConfirmForm, save, destination, load, section="delete", item_key=key)
    RouterCommon->>RouterCommon: ConfirmForm.model_validate(values)
    RouterCommon->>Service: delete_taxonomy(session_factory, kind, key, body)
    Service->>Common: _write_transaction(session_factory)
    rect rgb(235, 245, 255)
        Note over Service,DB: _write_transaction: session_factory() + transaction(db)
        Service->>Repo: create_a_catalog_lock(db, "catalog.name.category hoặc collection")
        Repo->>DB: create_a_catalog_lock() — SELECT pg_advisory_xact_lock
        Service->>Common: _require_taxonomy_item(db, kind, key, lock=True)
        Common->>Repo: read_a_taxonomy(db, kind, key, lock=True)
        Repo->>DB: read_a_taxonomy() — SELECT ... FOR UPDATE
        Repo-->>Common: item | None
        Common-->>Service: item hoặc CatalogError 404
        alt kind = categories
            Service->>Repo: read_product_counts_by_taxonomy(db, kind)
            Repo->>DB: read_product_counts_by_taxonomy() — SELECT count GROUP BY product_category_key
            Repo-->>Service: dict
            Note over Service: Còn sản phẩm → CatalogError 409
        else kind = collections
            Note over Service: giữ collection_banner_image_url để dọn sau
        end
        Service->>Repo: delete_a_taxonomy(db, kind, key)
        Repo->>DB: delete_a_taxonomy() — DELETE category hoặc collection (CASCADE product_collection)
    end
    Service->>Cache: invalidate(TAXA, PRODUCTS)
    Cache->>Redis: invalidate() — DEL catalog:taxa catalog:products
    Service->>Service: _remove_unused_banner(session_factory, unused_image)
    opt Ảnh banner thuộc đường dẫn R2 được quản lý
        Service->>Common: _read_session(session_factory)
        Service->>Images: read_galleries_referenced_urls(db, [image_url]) trong session mới
        Images->>DB: SELECT gallery_url và collection_banner_image_url
        Images-->>Service: set[str]
        opt Không còn tham chiếu
            Service->>Storage: delete_owned_image(image_url, None)
            Storage->>R2: HEAD rồi DELETE nếu đúng owner
        end
    end
    Service-->>RouterCommon: None
    alt Thành công
        RouterCommon->>RouterCommon: _redirect(request, taxonomy_url(kind, page=1, deleted=1))
        RouterCommon-->>Browser: 303 hoặc HTMX 200 + HX-Redirect, bỏ khóa đã xóa
    else ValidationError, CatalogError hoặc SQLAlchemyError
        RouterCommon->>Router: load() = _taxonomy_page(request, session_factory, kind, current)
        Router->>Service: get_taxonomy_page(session_factory, kind, current)
        Note over Service,DB: Đọc lại hai khung như sơ đồ GET /portal/catalog/taxonomy/{kind}
        alt Mục còn trong danh sách
            RouterCommon->>RouterCommon: _render(request, "portal/taxonomy/page", context, status)
            RouterCommon-->>Browser: 400/404/409/503 trang hai khung kèm lỗi
        else Không tải lại được hoặc mục không còn
            RouterCommon-->>Browser: status catalog/_common/error.html
        end
    end
```

# POST /portal/content/articles/{article_key}/delete

Luồng 2c và 7a của UC-45. Nút xác nhận trong hộp thoại gửi `confirm=yes`. Ảnh chỉ bị dọn sau commit và khi không bài nào khác dùng.

```mermaid
sequenceDiagram
    actor Browser as Trình duyệt (Nhân viên)
    participant Router as content.routers.portal_articles
    participant Service as content.services.articles
    participant Common as content.services._common
    participant Repo as content.repository.articles
    participant Cache as content.cache
    participant DB as PostgreSQL
    participant R2
    participant Redis

    Browser->>Router: staff_article_delete() — POST /portal/content/articles/{article_key}/delete (confirm=yes)
    Note over Router: _employee → require_roles(Role.EMPLOYEE): thiếu phiên 303 → đăng nhập, sai vai trò 403. Mọi phản hồi có Cache-Control: no-store
    alt article_key không hợp lệ hoặc thiếu confirm=yes
        Router-->>Browser: 400 (404 khi sai article_key) error.html (_ArticleRoute)
    end
    Router->>Service: delete_article(session_factory, article_key)
    Service->>Common: _write_transaction(session_factory)
    rect rgb(235, 245, 255)
        Note over Service,DB: _write_transaction: session_factory() + transaction(db)
        Common->>Repo: create_a_article_lock(db)
        Repo->>DB: create_a_article_lock() — SELECT pg_advisory_xact_lock
        Service->>Repo: read_a_article(db, key)
        Repo->>DB: read_a_article() — SELECT content.article theo khóa
        Service->>Repo: delete_a_article(db, article)
        Repo->>DB: delete_a_article() — DELETE content.article
    end
    alt Không có bài hoặc lỗi DB (E5)
        Service-->>Router: ContentError
        Router-->>Browser: 404 hoặc 503 error.html
    end
    Service->>Cache: invalidate()
    Cache->>Redis: invalidate() — DEL content:visible_articles, tối đa 4 lần
    Note over Cache,Redis: Lỗi Redis chỉ ghi log cảnh báo (E6)
    Service->>Common: _remove_unused_images(ảnh của bài)
    Common->>Repo: read_articles_referenced_image_urls(db, urls)
    Repo->>DB: read_articles_referenced_image_urls() — SELECT bài còn dùng ảnh
    Common->>R2: delete_owned_image() — DELETE ảnh owner=sobie-article-image không còn bài dùng
    Service-->>Router: xong
    Router-->>Browser: 303 → /portal/content/articles?notice=deleted
```

# POST /portal/content/articles/order

Luồng 2d của UC-45. Form gửi `article_key` lặp lại theo thứ tự trên màn hình và phải gồm đúng mọi bài đang có.

```mermaid
sequenceDiagram
    actor Browser as Trình duyệt (Nhân viên)
    participant Router as content.routers.portal_articles
    participant Service as content.services.articles
    participant Common as content.services._common
    participant Repo as content.repository.articles
    participant Cache as content.cache
    participant DB as PostgreSQL
    participant Redis

    Browser->>Router: staff_article_order() — POST /portal/content/articles/order (article_key, ...)
    Note over Router: _employee → require_roles(Role.EMPLOYEE): thiếu phiên 303 → đăng nhập, sai vai trò 403. Mọi phản hồi có Cache-Control: no-store
    alt article_key không hợp lệ
        Router-->>Browser: 400 (404 khi sai article_key) error.html (_ArticleRoute)
    end
    Router->>Service: set_article_order(session_factory, keys)
    Service->>Common: _write_transaction(session_factory)
    rect rgb(235, 245, 255)
        Note over Service,DB: _write_transaction: session_factory() + transaction(db)
        Common->>Repo: create_a_article_lock(db)
        Repo->>DB: create_a_article_lock() — SELECT pg_advisory_xact_lock
        Service->>Repo: read_articles(db)
        Repo->>DB: read_articles() — SELECT content.article ORDER BY article_order_no
        Note over Service: Thiếu, thừa hoặc trùng khóa → ContentError 409, rollback (E4)
        Service->>Repo: update_articles_order(db, articles)
        Repo->>DB: update_articles_order() — UPDATE article_order_no = 1..n, kiểm tra trùng khi commit
    end
    alt Danh sách đã thay đổi (E4) hoặc lỗi DB (E5)
        Service-->>Router: ContentError
        Router-->>Browser: 409 list.html với thứ tự hiện hành và lời nhắc tải lại, hoặc 503 error.html
    end
    Service->>Cache: invalidate()
    Cache->>Redis: invalidate() — DEL content:visible_articles, tối đa 4 lần
    Note over Cache,Redis: Lỗi Redis chỉ ghi log cảnh báo (E6)
    Service-->>Router: xong
    Router-->>Browser: 303 → /portal/content/articles?notice=ordered
```

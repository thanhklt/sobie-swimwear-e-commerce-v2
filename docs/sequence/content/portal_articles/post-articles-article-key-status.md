# POST /portal/content/articles/{article_key}/status

Luồng 2b của UC-45. Bài chuyển từ Ẩn sang Hiển thị thì đứng cuối. Hiện một bài đang Hiển thị thì không đổi gì.
Đổi trạng thái không sửa `article_updated_at`.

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

    Browser->>Router: staff_article_status() — POST /portal/content/articles/{article_key}/status (status)
    Note over Router: _employee → require_roles(Role.EMPLOYEE): thiếu phiên 303 → đăng nhập, sai vai trò 403. Mọi phản hồi có Cache-Control: no-store
    alt article_key hoặc status không hợp lệ
        Router-->>Browser: 400 (404 khi sai article_key) error.html (_ArticleRoute)
    end
    Router->>Service: set_article_status(session_factory, article_key, status)
    Service->>Common: _write_transaction(session_factory)
    rect rgb(235, 245, 255)
        Note over Service,DB: _write_transaction: session_factory() + transaction(db)
        Common->>Repo: create_a_article_lock(db)
        Repo->>DB: create_a_article_lock() — SELECT pg_advisory_xact_lock
        Service->>Repo: read_a_article(db, key)
        Repo->>DB: read_a_article() — SELECT content.article theo khóa
        opt Trạng thái khác hiện tại
            opt Chuyển sang VISIBLE
                Service->>Repo: read_a_article_max_order_no(db)
                Repo->>DB: read_a_article_max_order_no() — SELECT max(article_order_no)
            end
            Service->>Repo: update_a_article(db, article)
            Repo->>DB: update_a_article() — UPDATE trạng thái và thứ tự
        end
    end
    alt Không có bài hoặc lỗi DB (E5)
        Service-->>Router: ContentError
        Router-->>Browser: 404 hoặc 503 error.html
    end
    Service->>Cache: invalidate()
    Cache->>Redis: invalidate() — DEL content:visible_articles, tối đa 4 lần
    Note over Cache,Redis: Lỗi Redis chỉ ghi log cảnh báo (E6)
    Service-->>Router: xong
    Router-->>Browser: 303 → /portal/content/articles?notice=visible hoặc hidden
```

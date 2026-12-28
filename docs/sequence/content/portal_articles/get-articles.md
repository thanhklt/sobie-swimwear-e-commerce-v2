# GET /portal/content/articles

Main 1 của UC-45. Danh sách mọi bài theo thứ tự chung, không phân trang và không đọc cache.
`?notice=` chỉ nhận mã thông báo cố định, giá trị lạ bị bỏ qua.

```mermaid
sequenceDiagram
    actor Browser as Trình duyệt (Nhân viên)
    participant Router as content.routers.portal_articles
    participant Service as content.services.articles
    participant Repo as content.repository.articles
    participant DB as PostgreSQL

    Browser->>Router: staff_articles() — GET /portal/content/articles?notice=...
    Note over Router: _employee → require_roles(Role.EMPLOYEE): thiếu phiên 303 → đăng nhập, sai vai trò 403. Mọi phản hồi có Cache-Control: no-store
    Router->>Service: list_articles(session_factory)
    Service->>Repo: read_articles(db)
    Repo->>DB: read_articles() — SELECT content.article ORDER BY article_order_no
    alt Lỗi DB
        Service-->>Router: ContentError 503
        Router-->>Browser: 503 error.html
    end
    DB-->>Repo: rows
    Repo-->>Service: list[Article]
    Service-->>Router: list[schemas.Article]
    Router-->>Browser: 200 list.html
```

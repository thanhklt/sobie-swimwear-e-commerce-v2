# GET /portal/content/articles/{article_key}/edit

Luồng 2a của UC-45. Mở form với dữ liệu đang lưu.

```mermaid
sequenceDiagram
    actor Browser as Trình duyệt (Nhân viên)
    participant Router as content.routers.portal_articles
    participant Service as content.services.articles
    participant Repo as content.repository.articles
    participant DB as PostgreSQL

    Browser->>Router: staff_article_edit() — GET /portal/content/articles/{article_key}/edit
    Note over Router: _employee → require_roles(Role.EMPLOYEE): thiếu phiên 303 → đăng nhập, sai vai trò 403. Mọi phản hồi có Cache-Control: no-store
    alt article_key không phải UUID
        Router-->>Browser: 404 error.html (_ArticleRoute)
    end
    Router->>Service: get_article(session_factory, article_key)
    Service->>Repo: read_a_article(db, key)
    Repo->>DB: read_a_article() — SELECT content.article theo khóa
    DB-->>Repo: row hoặc None
    alt Không có bài hoặc lỗi DB
        Service-->>Router: ContentError 404 hoặc 503
        Router-->>Browser: 404 hoặc 503 error.html
    end
    Service-->>Router: schemas.Article
    Router-->>Browser: 200 form.html
```

# GET /portal/content/articles/new

Main 2 của UC-45. Form trống, không đọc DB ngoài phiên đăng nhập.

```mermaid
sequenceDiagram
    actor Browser as Trình duyệt (Nhân viên)
    participant Router as content.routers.portal_articles

    Browser->>Router: staff_article_new() — GET /portal/content/articles/new
    Note over Router: _employee → require_roles(Role.EMPLOYEE): thiếu phiên 303 → đăng nhập, sai vai trò 403. Mọi phản hồi có Cache-Control: no-store
    Router-->>Browser: 200 form.html
```

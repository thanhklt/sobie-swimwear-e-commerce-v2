# POST /portal/content/articles/new

Main 2–7 của UC-45. Bài mới ở trạng thái Ẩn và đứng cuối. Trình duyệt gửi bằng HTMX nên khi lỗi chỉ thay vùng
`#article-feedback`, tệp đã chọn trên form còn nguyên. Ảnh mới trong nội dung được viết là `upload:N`, N là vị trí
của tệp trong `content_image`.

```mermaid
sequenceDiagram
    actor Browser as Trình duyệt (Nhân viên)
    participant Router as content.routers.portal_articles
    participant Service as content.services.articles
    participant Common as content.services._common
    participant Html as content.article_html
    participant Images as content.article_images
    participant Repo as content.repository.articles
    participant Cache as content.cache
    participant DB as PostgreSQL
    participant R2
    participant Redis

    Browser->>Router: staff_article_create() — POST /portal/content/articles/new (multipart)
    Note over Router: _ArticleRoute: multipart hỏng hoặc trường chữ quá 1 MB → kiểm tra quyền rồi trả 400 error.html
    Note over Router: _employee → require_roles(Role.EMPLOYEE): thiếu phiên 303 → đăng nhập, sai vai trò 403. Mọi phản hồi có Cache-Control: no-store
    Router->>Service: create_article(session_factory, form)
    Service->>Html: clean(content, upload:N)
    Html-->>Service: HTML đã lọc, địa chỉ ảnh, có nội dung hay không, số ký tự chữ
    alt Tiêu đề không hợp lệ, nội dung trống hoặc quá 20.000 ký tự (E2)
        Service-->>Router: ContentError 400
        Router-->>Browser: 400 form.html giữ tiêu đề và nội dung
    end
    loop Mọi tệp gửi lên
        Service->>Images: validate_image(upload, field)
    end
    alt Ảnh sai định dạng hoặc quá 5 MB (E3)
        Service-->>Router: ContentError 400
        Router-->>Browser: 400 form.html giữ tiêu đề và nội dung
    end
    Service->>Images: upload_images(title, images, attempted)
    Images->>R2: upload_images() — PUT sobie-blog/{slug tiêu đề}/{tên ảnh}.webp, không ghi đè
    alt R2 lỗi (E3)
        Service->>Common: _remove_unused_images(attempted)
        Common->>R2: delete_owned_image() — DELETE ảnh đã tải dở
        Service-->>Router: ContentError 503
        Router-->>Browser: 503 form.html giữ tiêu đề và nội dung
    end
    Service->>Html: clean(content, địa chỉ R2)
    Service->>Common: _write_transaction(session_factory, attempted)
    rect rgb(235, 245, 255)
        Note over Service,DB: _write_transaction: session_factory() + transaction(db)
        Common->>Repo: create_a_article_lock(db)
        Repo->>DB: create_a_article_lock() — SELECT pg_advisory_xact_lock
        Service->>Repo: read_articles_slugs(db, base)
        Repo->>DB: read_articles_slugs() — SELECT article_slug bằng base hoặc bắt đầu bằng base-
        Note over Service: Lấy hậu tố nhỏ nhất còn trống
        Service->>Repo: read_a_article_max_order_no(db)
        Repo->>DB: read_a_article_max_order_no() — SELECT max(article_order_no)
        Service->>Repo: create_a_article(db, article)
        Repo->>DB: create_a_article() — INSERT content.article, HIDDEN
    end
    alt Rollback trước hoặc trong commit (E5)
        Common->>R2: delete_owned_image() — DELETE ảnh vừa tải nếu không bài nào dùng
        Service-->>Router: ContentError 503
        Router-->>Browser: 503 form.html
    else Chưa rõ kết quả commit (E5)
        Note over Common: Giữ ảnh, ghi log lỗi, không xóa cache
        Service-->>Router: ContentError 503 nhắc mở lại danh sách
        Router-->>Browser: 503 form.html
    end
    Service->>Cache: invalidate()
    Cache->>Redis: invalidate() — DEL content:visible_articles, tối đa 4 lần
    Note over Cache,Redis: Lỗi Redis chỉ ghi log cảnh báo (E6)
    Service-->>Router: xong
    Router-->>Browser: 303 (hoặc 200 HX-Redirect) → /portal/content/articles?notice=created
```

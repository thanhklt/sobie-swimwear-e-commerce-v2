# POST /portal/content/articles/{article_key}/edit

Luồng 2a và 7a của UC-45. Địa chỉ chỉ đổi khi tiêu đề đổi. Trạng thái, vị trí và thời điểm tạo giữ nguyên.
Khi gửi cả ảnh mới lẫn yêu cầu gỡ ảnh đại diện thì dùng ảnh mới.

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

    Browser->>Router: staff_article_update() — POST /portal/content/articles/{article_key}/edit (multipart)
    Note over Router: _ArticleRoute: multipart hỏng hoặc trường chữ quá 1 MB → kiểm tra quyền rồi trả 400 error.html
    Note over Router: _employee → require_roles(Role.EMPLOYEE): thiếu phiên 303 → đăng nhập, sai vai trò 403. Mọi phản hồi có Cache-Control: no-store
    Router->>Service: update_article(session_factory, article_key, form)
    Service->>Repo: read_a_article(db, key)
    Repo->>DB: read_a_article() — SELECT content.article theo khóa
    alt Không có bài
        Service-->>Router: ContentError 404
        Router-->>Browser: 404 error.html
    end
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
        Service->>Repo: read_a_article(db, key)
        Repo->>DB: read_a_article() — SELECT content.article theo khóa
        opt Tiêu đề đổi
            Service->>Repo: read_articles_slugs(db, base, exclude_key)
            Repo->>DB: read_articles_slugs() — SELECT article_slug của các bài khác
        end
        Service->>Repo: update_a_article(db, article)
        Repo->>DB: update_a_article() — UPDATE nội dung, ảnh, article_updated_at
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
    Service->>Common: _remove_unused_images(ảnh cũ không còn trong bài)
    Common->>Repo: read_articles_referenced_image_urls(db, urls)
    Repo->>DB: read_articles_referenced_image_urls() — SELECT bài còn dùng ảnh
    Common->>R2: delete_owned_image() — DELETE ảnh owner=sobie-article-image không còn bài dùng
    Service-->>Router: xong
    Router-->>Browser: 303 (hoặc 200 HX-Redirect) → /portal/content/articles?notice=updated
```

# POST /account/orders/{order_code}/products/{product_id}/reviews/new

```mermaid
sequenceDiagram
    actor Browser as Trình duyệt (Khách hàng)
    participant Router as review.routers.storefront_reviews
    participant Service as review.services.submission
    participant Ordering as ordering.facade
    participant Catalog as catalog.facade
    participant Repo as review.repository.reviews
    participant DB as PostgreSQL
    participant Redis
    Browser->>Router: customer_review_create() — POST /account/orders/{order_code}/products/{product_id}/reviews/new
    Note over Router: Nạp dữ liệu header, kiểm tra ReviewParams, trả Cache-Control no-store
    alt Path sai
        Router-->>Browser: 404 Không tìm thấy sản phẩm trong đơn hàng
    else Chưa đăng nhập hoặc hết phiên
        Router-->>Browser: 303 → /login với return_url về chi tiết đơn
    else Sai vai trò
        Router-->>Browser: SessionAccessError 403
    end
    Router->>Service: submit_review(session_factory, account_key, params, form)
    Note over Service,DB: BEGIN trên một session dùng chung
    Service->>Ordering: get_customer_order_product(db, account_key, order_code, product_id)
    Ordering->>DB: Qua customer_orders và repository.orders đọc đơn của khách và dòng hàng
    Ordering->>Catalog: product_ids_for_variants và get_cart_variants kể cả Ngừng bán
    Ordering-->>Service: CustomerOrderProduct hoặc None
    alt Không có đơn của khách hoặc sản phẩm ngoài đơn
        Router-->>Browser: 404 Không tìm thấy sản phẩm trong đơn hàng
    else Trạng thái khác DELIVERED
        Router-->>Browser: 409 error.html kèm nhãn trạng thái
    end
    Service->>Service: ReviewForm.errors() kiểm tra sao, nhận xét, file và trường lạ
    alt Dữ liệu sai
        Router-->>Browser: 400 form.html giữ dữ liệu và báo lỗi
    end
    Service->>Catalog: lock_product_for_review(db, key)
    Catalog->>DB: read_a_product_by_key với FOR UPDATE
    Service->>Repo: read_a_review_exists(db, account_key, product_key)
    Repo->>DB: SELECT theo khách và sản phẩm kể cả HIDDEN
    alt Đã đánh giá
        Router-->>Browser: 409 Bạn đã đánh giá sản phẩm này.
    else Chưa đánh giá
        Service->>Repo: create_a_review(...)
        Repo->>DB: INSERT VISIBLE kèm đơn và flush
        Service->>Repo: read_a_review_rating_totals(db, key)
        Repo->>DB: COUNT và SUM tất cả lượt VISIBLE
        Service->>Service: Decimal, ROUND_HALF_UP một chữ số thập phân
        Service->>Catalog: set_product_review_score(db, key, score)
        Catalog->>DB: update_a_product_review_score
        alt Vi phạm review_account_product_uq
            Service->>DB: ROLLBACK
            Router-->>Browser: 409 Đã đánh giá
        else Lỗi DB kể cả khi commit
            Service->>DB: ROLLBACK
            Router-->>Browser: 500 form.html giữ dữ liệu và báo lỗi lưu
        else Thành công
            Service->>DB: COMMIT
            Service->>Catalog: invalidate_storefront_caches(products, offers_page, home_reviews)
            Catalog->>Redis: DEL catalog:products promotion:offers_page catalog:home_reviews
            Note over Catalog,Redis: Thử lại tối đa 3 lần, vẫn lỗi ghi một cảnh báo
            Router-->>Browser: 303 → /account/orders/{order_code}?reviewed=1
        end
    end
```

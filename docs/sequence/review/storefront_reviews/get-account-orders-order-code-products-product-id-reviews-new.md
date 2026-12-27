# GET /account/orders/{order_code}/products/{product_id}/reviews/new

```mermaid
sequenceDiagram
    actor Browser as Trình duyệt (Khách hàng)
    participant Router as review.routers.storefront_reviews
    participant Service as review.services.submission
    participant Ordering as ordering.facade
    participant Catalog as catalog.facade
    participant Repo as review.repository.reviews
    participant DB as PostgreSQL
    Browser->>Router: customer_review_form() — GET /account/orders/{order_code}/products/{product_id}/reviews/new
    Note over Router: Nạp dữ liệu header, kiểm tra ReviewParams, trả Cache-Control no-store
    alt Path sai
        Router-->>Browser: 404 Không tìm thấy sản phẩm trong đơn hàng
    else Chưa đăng nhập hoặc hết phiên
        Router-->>Browser: 303 → /login với return_url về chi tiết đơn
    else Sai vai trò
        Router-->>Browser: SessionAccessError 403
    end
    Router->>Service: get_review_product(session_factory, account_key, params)
    Note over Service,DB: Dùng chung session chỉ đọc
    Service->>Ordering: get_customer_order_product(db, account_key, order_code, product_id)
    Ordering->>DB: Qua customer_orders và repository.orders đọc đơn của khách và dòng hàng
    Ordering->>Catalog: product_ids_for_variants và get_cart_variants kể cả Ngừng bán
    Ordering-->>Service: CustomerOrderProduct hoặc None
    alt Không có đơn của khách hoặc sản phẩm ngoài đơn
        Router-->>Browser: 404 Không tìm thấy sản phẩm trong đơn hàng
    else Trạng thái khác DELIVERED
        Router-->>Browser: 409 error.html kèm nhãn trạng thái
    end
    Service->>Repo: read_a_review_exists(db, account_key, product_key)
    Repo->>DB: SELECT theo khách và sản phẩm kể cả HIDDEN
    alt Đã đánh giá
        Router-->>Browser: 409 Bạn đã đánh giá sản phẩm này.
    else Chưa đánh giá
        Service-->>Router: Sản phẩm trong đơn
        Router-->>Browser: 200 review/storefront/reviews/form.html trống
    end
```

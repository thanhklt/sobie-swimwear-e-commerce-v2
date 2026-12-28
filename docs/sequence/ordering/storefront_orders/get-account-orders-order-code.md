# GET /account/orders/{order_code}

```mermaid
sequenceDiagram
    actor Browser as Trình duyệt (Khách hàng)
    participant Router as ordering.routers.storefront_orders
    participant Service as ordering.services.customer_orders
    participant InvService as ordering.services.invoices
    participant OrderRepo as ordering.repository.orders
    participant InvRepo as ordering.repository.invoices
    participant CatLookups as catalog.services.lookups
    participant CatVariantsRepo as catalog.repository.variants
    participant Review as review.services.product_reviews
    participant ReviewRepo as review.repository.reviews
    participant DB as PostgreSQL

    Browser->>Router: customer_order_detail() — GET /account/orders/{order_code}
    Note over Router: catalog.facade.load_promo_bar(request, session_factory) — xem docs/sequence/catalog/_shared/load-promo-bar.md
    Note over Router: _PAGE_DEPENDENCIES chạy trước. CustomerOrderDetailParams/Query kiểm tra path và query
    Router->>Router: _require_customer(request)
    alt Chưa đăng nhập
        Router-->>Browser: 303 → /login?return_url=/account/orders/{order_code}
    else Vai trò khác Khách hàng
        Router-->>Browser: SessionAccessError 403
    end
    Router->>Service: get_customer_order(session_factory, account_key, order_code)
    Note over Service,DB: session_factory() — chỉ đọc, không mở transaction
    Service->>OrderRepo: read_a_order_for_account(db, account_key, code)
    OrderRepo->>DB: read_a_order_for_account() — SELECT order JOIN payment theo account và mã
    DB-->>OrderRepo: row | None
    OrderRepo-->>Service: dict | None
    alt Không có đơn
        Service-->>Router: None
        Router->>Router: _customer_orders_page(..., not_found=True)
        Note over Router,DB: Gọi list_customer_orders() như get-account-orders.md
        Router-->>Browser: 404 ordering/storefront/orders/list.html "Không tìm thấy đơn hàng."
    end
    Service->>OrderRepo: read_order_details(db, order_key)
    OrderRepo->>DB: read_order_details() — SELECT order_detail
    DB-->>OrderRepo: rows
    OrderRepo-->>Service: list[dict]
    Service->>OrderRepo: read_order_status_histories(db, order_key)
    OrderRepo->>DB: read_order_status_histories() — SELECT order_status_history
    DB-->>OrderRepo: rows
    OrderRepo-->>Service: list[dict]
    opt Có dòng hàng
        Service->>CatLookups: get_cart_variants(db, variant_keys)
        CatLookups->>CatVariantsRepo: read_variants_for_cart(db, variant_keys)
        CatVariantsRepo->>DB: read_variants_for_cart() — SELECT variant JOIN product, size + ảnh đầu
        DB-->>CatVariantsRepo: rows
        CatVariantsRepo-->>CatLookups: dict[variant_key, row]
        CatLookups-->>Service: variants
    end
    opt Đơn DELIVERED có biến thể
        Service->>CatLookups: catalog.facade.product_ids_for_variants(db, variants)
        CatLookups->>CatVariantsRepo: read_variants_product_ids(db, variant_keys)
        CatVariantsRepo->>DB: Mã sản phẩm kể cả Ngừng bán
        Service->>Review: review.facade.reviewed_product_keys(db, account_key, keys)
        Review->>ReviewRepo: read_reviews_product_keys(db, account_key, keys)
        ReviewRepo->>DB: Tìm cả lượt VISIBLE và HIDDEN
        Review-->>Service: Các sản phẩm đã đánh giá
        Note over Service: Gắn review_product_id ở dòng đầu mỗi sản phẩm chưa đánh giá
    end
    Service->>Service: net_line_amounts(row), _payment_status_label(...), _vietqr_image_url(...) khi show_qr
    Service-->>Router: order dict (lines, timeline, show_qr, payment_poll_delay_ms, ...)
    opt order_status = DELIVERED
        Router->>InvService: customer_invoice_id_for_order(session_factory, account_key, order_code)
        InvService->>InvRepo: read_a_invoice_id_for_customer(db, account_key, order_code)
        InvRepo->>DB: read_a_invoice_id_for_customer() — SELECT invoice_id JOIN order DELIVERED
        DB-->>InvRepo: invoice_id | None
        InvRepo-->>InvService: str | None
        InvService-->>Router: invoice_id
    end
    Router-->>Browser: 200 ordering/storefront/orders/detail.html (cancel_success, cancel_error, review_success khi reviewed=1)
    opt Đơn QR còn chờ thanh toán và chưa đủ 24 giờ
        Note over Browser: _payment_qr.html hỏi payment-status mỗi 5 giây và đúng lúc hết hạn; polling không gia hạn phiên
    end
```

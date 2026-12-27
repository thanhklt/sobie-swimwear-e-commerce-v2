# GET /account/orders/{order_code}/payment-status

```mermaid
sequenceDiagram
    actor Browser as Trình duyệt (Khách hàng)
    participant Middleware as security.SessionMiddleware
    participant IdentityFacade as identity.facade
    participant IdentityService as identity.services.sessions
    participant IdentityRepo as identity.repository.sessions
    participant Router as ordering.routers.storefront_orders
    participant Service as ordering.services.customer_orders
    participant OrderRepo as ordering.repository.orders
    participant DB as PostgreSQL

    Browser->>Middleware: GET /account/orders/{order_code}/payment-status (HX-Request: true)
    Middleware->>IdentityFacade: authenticate_session_read_only(session_factory, token, STOREFRONT)
    IdentityFacade->>IdentityService: authenticate_session_read_only(...)
    IdentityService->>IdentityRepo: read_a_session_for_token(db, token_hash, allowed_roles, seen_at)
    IdentityRepo->>DB: SELECT session JOIN account JOIN role; kiểm tra còn hạn, ACTIVE và CUSTOMER
    DB-->>IdentityRepo: AuthenticatedSession | None
    IdentityRepo-->>IdentityService: AuthenticatedSession | None
    IdentityService-->>IdentityFacade: AuthenticatedSession | None
    IdentityFacade-->>Middleware: AuthenticatedSession | None (không UPDATE hạn phiên)
    Middleware->>Router: request.state.auth_session
    alt Hết phiên
        Router-->>Browser: 200 _payment_session_expired.html, Cache-Control: no-store
        Note over Browser: Link đăng nhập có return_url trỏ về /account/orders/{order_code}
    else Vai trò khác Khách hàng
        Router-->>Browser: SessionAccessError 403
    else Khách hàng
        Router->>Service: is_customer_order_payment_pending(session_factory, account_key, order_code)
        Service->>OrderRepo: read_a_order_for_account(db, account_key, code)
        OrderRepo->>DB: read_a_order_for_account() — SELECT order JOIN payment theo chủ đơn
        DB-->>OrderRepo: row | None
        OrderRepo-->>Service: order dict | None
        Service->>Service: _is_awaiting_qr_payment(order, now) — QR, PENDING, chưa PAID, chưa đủ 24 giờ
        alt Đơn còn chờ và chưa đủ 24 giờ
            Service-->>Router: True
            Router-->>Browser: 204, Cache-Control: no-store
        else Đơn khác chủ, không tồn tại, đã đổi trạng thái hoặc đủ 24 giờ
            Service-->>Router: False
            Router-->>Browser: 204, HX-Refresh: true, Cache-Control: no-store
        end
    end
```

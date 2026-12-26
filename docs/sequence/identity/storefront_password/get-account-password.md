# GET /account/password

UC-05 · Form đổi mật khẩu storefront.

```mermaid
sequenceDiagram
    actor B as Trình duyệt
    participant R as identity.routers.storefront_password
    participant RA as identity.routers._account
    participant HC as shopping.services.header_counts
    participant CS as shopping.services.carts
    participant CaR as shopping.repository.carts
    participant WR as shopping.repository.wishlists
    participant CL as catalog.services.lookups
    participant CSt as catalog.services.stock
    participant CV as catalog.repository.variants
    participant SA as identity.services.accounts
    participant AR as identity.repository.accounts
    participant DB as PostgreSQL
    B->>R: customer_password_form() — GET /account/password
    Note over R: catalog.facade.load_promo_bar(request, session_factory) — xem docs/sequence/catalog/_shared/load-promo-bar.md
    opt Có phiên khách hàng
        R->>SA: get_account_details(session_factory, actor.account_key, customers_only=True)
        Note over R,SA: Dependency identity.facade.load_account_summary, gắn request.state.account_summary
        SA->>AR: read_a_account_record(db, key)
        AR->>DB: read_a_account_record() — SELECT account JOIN role
        SA-->>R: account | None
        R->>HC: get_header_counts(session_factory, actor.account_key)
        Note over R,HC: Dependency shopping.facade.load_header_counts, chỉ chạy khi Accept text/html và không phải HX-Request
        HC->>CS: get_cart_count(db, account_key)
        CS->>CaR: read_cart_item_quantities(db, account_key)
        CaR->>DB: read_cart_item_quantities() — SELECT cart JOIN cart_item
        opt Giỏ có dòng
            CS->>CL: get_cart_variants(db, quantities)
            CL->>CV: read_variants_for_cart(db, variant_keys)
            CV->>DB: read_variants_for_cart() — SELECT variant JOIN product, size
        end
        CS->>CS: _count_sellable_quantities(db, quantities, variants)
        opt Có biến thể còn bán
            CS->>CSt: get_stock(db, sellable)
            CSt->>CV: read_variants_stock(db, variant_keys)
            CV->>DB: read_variants_stock() — SELECT variant_quantity
        end
        HC->>WR: read_a_wishlist_item_count(db, account_key)
        WR->>DB: read_a_wishlist_item_count() — SELECT count(*) wishlist JOIN wishlist_item
        HC-->>R: cart_count, wishlist_count
    end
    Note over B,R: require_roles(CUSTOMER) chuyển khách chưa đăng nhập về trang đăng nhập, sai vai trò trả 403
    R->>RA: _password_form(request, actor, session_factory)
    RA->>RA: _get_account(session_factory, actor.account_key)
    RA->>SA: get_account_details(session_factory, key)
    SA->>AR: read_a_account_record(db, key)
    AR->>DB: read_a_account_record() — SELECT account JOIN role
    DB-->>AR: dòng account và role_code
    AR-->>SA: (IdentityAccount, Role) | None
    SA->>SA: public_account(account, role)
    SA-->>RA: dict | None
    opt Không có tài khoản
        RA-->>B: 404 HTTPException
    end
    alt Tài khoản chưa có mật khẩu (chỉ Google)
        RA-->>B: raise SessionAccessError(403)
    else Có mật khẩu
        RA->>RA: _password_page(request)
        RA-->>B: 200 identity/_common/password.html
    end
```

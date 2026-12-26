# POST /account/password

UC-05 · Đổi mật khẩu storefront.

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
    participant RU as identity.services._rules
    participant AR as identity.repository.accounts
    participant SeR as identity.repository.sessions
    participant DB as PostgreSQL
    B->>R: customer_password_save() — POST /account/password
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
    R->>RA: _save_password(request, body, actor, session_factory)
    RA->>SA: change_password(session_factory, actor, STOREFRONT, current, password, confirmation)
    rect rgb(240, 245, 250)
        Note over SA,DB: transaction(db)
        SA->>SA: active_actor(db, actor, roles của cổng)
        SA->>AR: read_a_account_record_for_update(db, actor.account_key)
        AR->>DB: read_a_account_record(lock=True) — SELECT account JOIN role FOR UPDATE
        SA->>SeR: read_a_session_exists(db, actor, now)
        SeR->>DB: read_a_session_exists() — SELECT session còn hạn
        opt Sai vai trò, tài khoản không ACTIVE hoặc phiên đã hết
            SA-->>RA: raise SessionAccessError(403)
        end
        SA->>AR: read_a_account_password_matches(db, current, account.account_hash_password)
        AR->>DB: read_a_account_password_matches() — SELECT crypt(current, hash) = hash
        SA->>RU: password_validation_error(password, password)
        opt Sai mật khẩu hiện tại, mật khẩu mới không hợp lệ, trùng mật khẩu cũ hoặc nhập lại không khớp
            SA-->>RA: raise AccountFormError(field)
        end
        SA->>AR: read_a_account_password_hash(db, password)
        AR->>DB: read_a_account_password_hash() — SELECT crypt(password, gen_salt bf 10)
        SA->>AR: update_a_account(db, account)
        AR->>DB: update_a_account() — UPDATE account_hash_password (flush)
        SA->>SeR: delete_sessions_for_account(db, actor.account_key)
        SeR->>DB: delete_sessions_for_account() — DELETE mọi session của tài khoản
        Note over SA,DB: Commit khi thành công, rollback khi lỗi
    end
    alt AccountFormError
        RA->>RA: _password_page(request, error)
        RA-->>B: 400 identity/_common/password.html kèm lỗi
    else Đổi thành công
        RA-->>B: 303 → /login?password_changed=1, xóa cookie storefront_session
    end
```

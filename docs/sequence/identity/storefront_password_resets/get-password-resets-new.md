# GET /password-resets/new

UC-42 Main 1, 4, 6, 1a.

```mermaid
sequenceDiagram
    actor B as Trình duyệt
    participant R as identity.routers.storefront_password_resets
    participant S as identity.services.password_resets
    participant G as identity.services.registration
    participant CR as identity.repository.challenges
    participant Redis as Redis
    B->>R: password_reset_form() — GET /password-resets/new
    Note over R: catalog.facade.load_promo_bar(request, session_factory) — xem docs/sequence/catalog/_shared/load-promo-bar.md
    R->>R: _run(request, action)
    opt Đã có phiên storefront
        R-->>B: 303 → /
    end
    R->>R: _browser_cookie(request) hoặc token_urlsafe(32)
    R->>S: get_reset_stage(browser, restart)
    alt restart=1
        S-->>R: 200 bước email
    else Khôi phục lượt
        S->>G: _read_flow(challenges, key)
        G->>CR: read_a_challenge(key)
        CR->>Redis: GET identity:password-reset:flow:...
        alt Lượt otp
            S->>CR: read_a_challenge_ttl(cooldown)
            CR->>Redis: PTTL theo email
            S-->>R: 200 bước otp, ẩn ô nhập nếu đã khóa
        else Lượt busy
            S-->>R: 409 đang xử lý
        else Có quyền hoặc không có lượt
            S-->>R: 200 bước password hoặc email
        end
    end
    opt Lỗi bất ngờ trong action
        R->>R: RegistrationResult 503
    end
    R-->>B: identity/storefront/password_resets/page.html theo kết quả, đặt cookie __Host-sobie-registration
```

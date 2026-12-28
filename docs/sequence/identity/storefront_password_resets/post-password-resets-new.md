# POST /password-resets/new

UC-42 Main 2–4, 3a, E1–E3.

```mermaid
sequenceDiagram
    actor B as Trình duyệt
    participant R as identity.routers.storefront_password_resets
    participant S as identity.services.password_resets
    participant G as identity.services.registration
    participant CR as identity.repository.challenges
    participant Redis as Redis
    participant RU as identity.services._rules
    participant AR as identity.repository.accounts
    participant DB as PostgreSQL
    participant N as notification.facade
    participant SMTP as Máy chủ SMTP
    B->>R: request_password_reset_otp() — POST /password-resets/new
    Note over R: catalog.facade.load_promo_bar(request, session_factory) — xem docs/sequence/catalog/_shared/load-promo-bar.md
    R->>R: _run(request, action)
    opt Đã có phiên storefront
        alt HX-Request: true
            R-->>B: 200 rỗng, HX-Redirect: /
        else Form thường
            R-->>B: 303 → /
        end
    end
    R->>R: _browser_cookie(request) hoặc token_urlsafe(32)
    R->>S: start_password_reset(session_factory, browser, email, tasks.add_task)
    S->>RU: normalize_email(email)
    opt Email không hợp lệ
        S-->>R: 400 lỗi trường email
    end
    S->>G: _read_flow(challenges, key)
    G->>CR: read_a_challenge(key)
    CR->>Redis: GET lượt trình duyệt
    S->>S: _issue(...)
    opt Lượt busy
        S-->>R: 409 đang xử lý
    end
    rect rgb(240, 245, 250)
        Note over S,DB: transaction(db)
        S->>AR: read_a_account(db, email)
        AR->>DB: SELECT account JOIN role theo lower(email)
    end
    S->>CR: update_a_challenge_if_unchanged(cooldown, None, claim, 300)
    CR->>Redis: CAS giữ cooldown theo email
    alt Còn thời gian chờ
        S->>S: Cùng email trả bước otp 429 nếu khóa, 400 nếu chưa khóa, khác lượt trả email 400
    else Giữ được cooldown
        S->>G: generate_otp()
        opt Khách hàng ACTIVE
            S->>G: _otp_digest(flow, otp)
        end
        S->>G: _write_flow(challenges, key, raw, flow)
        G->>CR: update_a_challenge_if_unchanged(...)
        CR->>Redis: CAS lượt otp, mã hết hạn sau 300 giây, lượt giả để trống digest và account_key
        alt CAS thất bại
            S->>CR: update_a_challenge_if_unchanged(cooldown, claim, None)
            CR->>Redis: CAS trả lại cooldown
            S-->>R: 409 đang xử lý
        else CAS thành công và đủ điều kiện
            S->>R: schedule(_deliver, email, otp)
        end
    end
    opt Kết quả bước otp
        S->>CR: read_a_challenge_ttl(cooldown)
        CR->>Redis: PTTL theo email
    end
    S-->>R: RegistrationResult
    opt Lỗi bất ngờ trong action
        R->>R: RegistrationResult 503
    end
    R-->>B: identity/storefront/password_resets/page.html, 200 bước otp hoặc lỗi, đặt cookie __Host-sobie-registration
    opt Đã lên lịch gửi sau response
        R->>S: BackgroundTasks chạy _deliver(email, otp)
        S->>N: send_email(email, password_reset_otp, data)
        N->>SMTP: Gửi qua dịch vụ email và SMTP
        opt Gửi lỗi
            S->>S: Chỉ ghi loại lỗi, giữ lượt và cooldown
        end
    end
```

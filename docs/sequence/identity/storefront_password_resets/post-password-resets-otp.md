# POST /password-resets/otp

UC-42 Main 5–6, E4–E5.

```mermaid
sequenceDiagram
    actor B as Trình duyệt
    participant R as identity.routers.storefront_password_resets
    participant S as identity.services.password_resets
    participant G as identity.services.registration
    participant CR as identity.repository.challenges
    participant Redis as Redis
    B->>R: verify_password_reset_otp() — POST /password-resets/otp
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
    R->>S: verify_reset_otp(browser, otp)
    S->>G: _verify_otp(challenges, key, otp, cooldown_key, grant_seconds=300)
    G->>CR: read_a_challenge(key)
    CR->>Redis: GET lượt
    alt Không ở bước otp
        S->>G: _read_flow(challenges, key)
        G->>CR: read_a_challenge(key)
        CR->>Redis: GET lượt
        S->>S: Quyền còn hạn thì giữ nguyên và báo mã đã dùng, busy 409, thiếu lượt 400
    else Có lượt otp
        G->>G: compare_digest với _otp_digest, lượt giả không khớp
        loop Cùng stamp, đọc lại nếu CAS thất bại
            alt Đã khóa hoặc hết hạn
                G-->>S: 429 đã khóa hoặc 400 hết hạn
            else Mã đúng
                G->>CR: update_a_challenge_if_unchanged(key, raw, grant, 300)
                CR->>Redis: CAS otp → password giữ email và account_key
            else Sai lần thứ năm
                G->>CR: update_a_challenge_to_exhausted(...)
                CR->>Redis: EVAL khóa và đặt cooldown 300 giây
            else Còn lượt sai
                G->>CR: update_a_challenge_if_unchanged(...)
                CR->>Redis: CAS giảm attempts
            end
            opt CAS thất bại
                G->>CR: read_a_challenge(key)
                CR->>Redis: GET lượt
            end
        end
    end
    opt Lỗi tại bước otp
        S->>CR: read_a_challenge_ttl(cooldown)
        CR->>Redis: PTTL theo email
    end
    S-->>R: 200 bước password hoặc lỗi 400, 429, 409
    opt Lỗi bất ngờ trong action
        R->>R: RegistrationResult 503
    end
    R-->>B: identity/storefront/password_resets/page.html theo kết quả, đặt cookie __Host-sobie-registration
```

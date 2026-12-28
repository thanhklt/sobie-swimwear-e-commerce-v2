# POST /password-resets/password

UC-42 Main 7–9, 7a, E6–E10.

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
    participant SR as identity.repository.sessions
    participant DB as PostgreSQL
    B->>R: save_password_reset() — POST /password-resets/password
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
    R->>S: complete_password_reset(session_factory, browser, password, confirmation)
    S->>G: _read_flow(challenges, key)
    G->>CR: read_a_challenge(key)
    CR->>Redis: GET lượt trình duyệt
    opt Không có quyền hợp lệ
        S-->>R: 409 nếu busy, còn lại 400 nhập lại email
    end
    S->>RU: check_new_password(password, confirmation)
    S->>RU: hash_new_password(password)
    opt Lỗi nhập liệu
        S-->>R: 400 tại trường tương ứng, giữ hạn cũ
    end
    S->>G: _write_flow(challenges, key, raw, pending)
    G->>CR: update_a_challenge_if_unchanged(...)
    CR->>Redis: CAS password → busy
    opt CAS thất bại
        S-->>R: 409 đang xử lý
    end
    rect rgb(240, 245, 250)
        Note over S,DB: transaction(db)
        S->>S: _save(db, grant, password, password_hash)
        S->>AR: read_a_account_record_for_update(db, account_key)
        AR->>DB: SELECT account JOIN role FOR UPDATE OF account
        alt Thiếu tài khoản, sai vai trò hoặc email
            S->>S: 400 nhập lại email
        else Tài khoản bị khóa
            S->>S: 403 Tài khoản đã bị khóa
        else Khách hàng ACTIVE
            opt Có mật khẩu
                S->>RU: password_matches(password, account_hash_password)
            end
            alt Trùng mật khẩu
                S->>S: 400 tại password
            else Mật khẩu mới
                S->>AR: update_a_account(db, account)
                AR->>DB: UPDATE mật khẩu, giữ liên kết Google
                S->>SR: delete_sessions_for_account(db, account_key)
                SR->>DB: DELETE mọi phiên tài khoản
            end
        end
        Note over S,DB: Commit khi thành công, rollback khi lỗi và trả 500
    end
    S->>G: _write_flow(challenges, key, pending, grant hoặc None)
    G->>CR: update_a_challenge_if_unchanged(...)
    CR->>Redis: CAS khôi phục hạn cũ khi trùng mật khẩu hoặc rollback, còn lại xóa lượt
    opt Khôi phục quyền trả False do hết hạn hoặc thua CAS
        S->>G: _write_flow(challenges, key, pending.encode(), None)
        G->>CR: update_a_challenge_if_unchanged(...)
        CR->>Redis: Chỉ xóa nếu vẫn là lượt busy này
        S->>S: Về bước email với thông báo GD-8, giữ 400 hoặc 500
    end
    Note over S: Lỗi dọn lượt chỉ ghi loại exception, giữ nguyên kết quả
    S-->>R: RegistrationResult
    opt Lỗi bất ngờ trong action
        R->>R: RegistrationResult 503
    end
    alt Đã lưu thành công
        alt HX-Request: true
            R-->>B: 200 rỗng, HX-Redirect: /login?password_reset=1
        else Form thường
            R-->>B: 303 → /login?password_reset=1
        end
    else Lỗi
        R-->>B: identity/storefront/password_resets/page.html bước email hoặc password, status theo kết quả
    end
```

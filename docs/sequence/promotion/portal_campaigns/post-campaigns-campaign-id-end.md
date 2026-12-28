# UC-28 / UC-29 / UC-30 — POST /portal/promotion/campaigns/{campaign_id}/end

Ngừng toàn bộ một chiến dịch khuyến mãi kể cả khi đã hết hạn (`campaign_end`). Trong cùng một transaction, cập nhật `campaign_status = 'DISABLED'` và tắt đồng thời mọi chương trình khuyến mãi con (`PRODUCT`, `ORDER`, `CODE`) đang `ENABLED` thuộc chiến dịch đó, sau đó xóa cache Redis tương ứng.

```mermaid
sequenceDiagram
    actor B as Trình duyệt (Nhân viên)
    participant R as promotion.routers.portal_campaigns
    participant CS as promotion.services.campaigns
    participant CR as promotion.repository.campaigns
    participant PR as promotion.repository.promotions
    participant CF as catalog.facade
    participant DB as PostgreSQL
    participant Redis as Redis
    B->>R: campaign_end() — POST /portal/promotion/campaigns/{campaign_id}/end
    Note over B,R: SessionMiddleware đã xác thực cookie portal_session, _employee_only = require_roles(EMPLOYEE)
    R->>R: _same_origin(request)
    opt Origin không hợp lệ
        R-->>B: 403 Yêu cầu không hợp lệ
    end
    R->>R: _safe_return_url(form.return_to_value())
    R->>CS: end_campaign(session_factory, campaign_id)
    rect rgb(240, 245, 250)
        Note over CS,DB: transaction(db)
        CS->>PR: create_a_promotion_lock(db)
        PR->>DB: SELECT pg_advisory_xact_lock(64213, 1)
        CS->>CR: update_a_campaign_to_disabled(db, campaign_id)
        CR->>DB: update_a_campaign_to_disabled() — UPDATE campaign ENABLED → DISABLED RETURNING campaign_key
        opt Chiến dịch chưa ngừng
            CR->>DB: update_a_campaign_to_disabled() — UPDATE promotion ENABLED → DISABLED thuộc chiến dịch RETURNING promotion_type
        end
    end
    alt Chiến dịch không tồn tại hoặc đã ngừng
        CS-->>R: False
        R-->>B: 303 → return_to?error=Chiến dịch không tồn tại hoặc đã kết thúc
    else Đã ngừng chiến dịch
        Note over CS,DB: Commit thành công
        CS->>CF: invalidate_storefront_caches(products=True, home_vouchers=True, offers_page=True, promo_bar=True)
        CF->>Redis: DEL catalog:products catalog:home_vouchers promotion:offers_page promotion:promo_bar qua catalog.cache
        CS-->>R: True
        R-->>B: 303 → return_to?notice=Đã ngừng chiến dịch ...
    end
```

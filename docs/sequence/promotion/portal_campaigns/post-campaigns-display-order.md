# UC-28 — POST /portal/promotion/campaigns/display-order

```mermaid
sequenceDiagram
    actor B as Nhân viên
    participant R as promotion.routers.portal_campaigns
    participant S as promotion.services.campaigns
    participant PR as promotion.repository.promotions
    participant CR as promotion.repository.campaigns
    participant DB as PostgreSQL
    participant CF as catalog.facade
    participant Redis as Redis
    B->>R: campaign_order_batch(CampaignOrderForm)
    Note over B,R: _employee_only kiểm tra vai trò Nhân viên
    break _same_origin thất bại
        R-->>B: 403
    end
    R->>R: _safe_return_url(return_to)
    R->>S: reorder_campaigns(session_factory, campaign_id[], campaign_order_version)
    S->>PR: create_a_promotion_lock(db) trong transaction
    PR->>DB: SELECT pg_advisory_xact_lock(64213, 1)
    S->>CR: read_campaigns_for_update(db)
    CR->>DB: SELECT campaign ENABLED ORDER BY campaign_key FOR UPDATE
    S->>S: So số lượng, tập mã và hash các cặp mã, vị trí lúc mở hộp
    alt Trùng, thiếu, thừa mã hoặc phiên bản cũ
        Note over S,DB: Rollback, giữ nguyên cache
        S-->>R: PromotionValidationError
        R-->>B: 303 kèm lỗi yêu cầu tải lại danh sách
    else Hợp lệ
        S->>CR: update_campaigns_display_order_no(db, rows, positions)
        CR->>DB: Ghi vị trí 1..N cho các chiến dịch chưa ngừng
        Note over S,DB: Commit thành công
        S->>CF: invalidate_storefront_caches(offers_page=True)
        CF->>Redis: DEL promotion:offers_page qua catalog.cache
        R-->>B: 303 kèm thông báo Đã lưu thứ tự chiến dịch.
    end
```

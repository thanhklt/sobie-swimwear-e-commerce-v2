# UC-28 / UC-29 / UC-30 — Kết thúc / Ngừng chương trình

```mermaid
sequenceDiagram
    actor B as Trình duyệt
    participant R as promotion.routers.portal_promotions
    participant M as promotion.services.management
    participant PR as promotion.repository.promotions
    participant CR as promotion.repository.campaigns
    participant CCa as catalog.facade qua catalog.cache
    participant DB as PostgreSQL
    participant Redis as Redis
    B->>R: promotion_end() — POST /portal/promotion/promotions/{promotion_id}/end
    Note over B,R: SessionMiddleware đã xác thực cookie portal_session, _employee_only = require_roles(EMPLOYEE)
    R->>R: _same_origin(request)
    opt Origin không hợp lệ
        R-->>B: 403 Yêu cầu không hợp lệ
    end
    R->>R: _safe_return_url(form.return_to_value())
    R->>M: management.end_promotion(session_factory, promotion_id)
    rect rgb(240, 245, 250)
        Note over M,DB: transaction(db)
        M->>PR: read_a_promotion_campaign_key_by_id(db, promotion_id)
        PR->>DB: SELECT promotion_campaign_key không khóa
        opt Tìm thấy khóa cha
            M->>CR: read_a_campaign_for_update(db, key)
            CR->>DB: SELECT campaign FOR UPDATE
            opt Cha đang bật và giờ UTC sau khi khóa nhỏ hơn ngày kết thúc
                M->>PR: update_a_promotion_to_disabled(db, promotion_id)
                PR->>DB: UPDATE promotion ENABLED thành DISABLED RETURNING promotion_type
            end
        end
    end
    alt Không có cập nhật, giữ nguyên cache
        R-->>B: 303 → return_to?error=Khuyến mãi không tồn tại hoặc đã kết thúc
    else Thành công
        M->>CCa: invalidate_storefront_caches theo loại sau commit
        alt PRODUCT
            CCa->>Redis: DEL catalog:products promotion:offers_page
        else ORDER
            CCa->>Redis: DEL promotion:offers_page promotion:promo_bar
        else CODE
            CCa->>Redis: DEL catalog:home_vouchers promotion:offers_page promotion:promo_bar
        end
        R-->>B: 303 → return_to
    end
```

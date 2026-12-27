# UC-28 / UC-29 / UC-30 — POST /portal/promotion/promotions/new

Tạo khuyến mãi sau khi Nhân viên xác nhận popup (đã qua `POST /api/v1/portal/promotion/promotions/validate`): UC-28 khuyến mãi sản phẩm (theo lô, mỗi sản phẩm một chương trình), UC-29 khuyến mãi hóa đơn, UC-30 voucher. Mọi kiểm tra lại, cấp mã `KM-xxxx` và INSERT chạy trong một transaction có khóa advisory `create_a_promotion_lock`; lỗi bất kỳ rollback toàn bộ. Phản hồi JSON khi `Accept: application/json` (giao diện theo lô dùng), còn lại 303 về `/portal/promotion/promotions` (lỗi kèm `?error=&field=&kind=`). Cache: `Cache-Control: no-store`. Mã voucher giữ nguyên hoa/thường; unique index `lower(code)` chặn trùng mã voucher.

```mermaid
sequenceDiagram
    actor B as Trình duyệt
    participant R as promotion.routers.portal_promotions
    participant M as promotion.services.management
    participant CR as promotion.repository.campaigns
    participant PR as promotion.repository.promotions
    participant CL as catalog.services.lookups
    participant CPR as catalog.repository.products
    participant CV as catalog.repository.variants
    participant L as promotion.services.listing
    participant CCa as catalog.facade qua catalog.cache
    participant DB as PostgreSQL
    participant Redis as Redis
    B->>R: promotion_create() — POST /portal/promotion/promotions/new
    Note over B,R: SessionMiddleware đã xác thực cookie portal_session, _employee_only = require_roles(EMPLOYEE)
    R->>R: _same_origin(request)
    opt Origin không hợp lệ
        R-->>B: 403 Yêu cầu không hợp lệ
    end
    R->>R: body.service_form()
    alt Có product_ids (UC-28 theo lô)
        R->>M: product_batch(session_factory, form, save=True)
        M->>M: _normalise_promotion_form(form kèm từng product_id)
        rect rgb(240, 245, 250)
            Note over M,DB: transaction(db)
            M->>PR: create_a_promotion_lock(db)
            PR->>DB: create_a_promotion_lock() — SELECT pg_advisory_xact_lock(64213, 1)
            M->>CL: lock_products(db, product_ids) qua catalog.facade
            CL->>CPR: read_products_for_share(db, product_ids)
            CPR->>DB: SELECT product_key ORDER BY product_key FOR SHARE
            M->>CR: read_a_campaign_by_id(db, campaign_id, for_update=True)
            CR->>DB: SELECT campaign FOR UPDATE
            CR-->>M: Trạng thái chiến dịch sau khi lấy khóa
            Note over M,DB: Lấy giờ UTC sau khóa. Từ chối nếu đã ngừng hoặc hết hạn, giữ khóa đến cuối transaction
            loop Mỗi sản phẩm
                M->>M: _validate_promotion_references(db, item)
                M->>CL: active_product_key(db, product_id)
                CL->>CPR: read_a_product_active_key(db, product_id)
                CPR->>DB: read_a_product_active_key() — SELECT product_key WHERE ACTIVE
                M->>PR: read_a_product_promotion_conflict(db, product_key, campaign_start_date, campaign_end_date)
                PR->>DB: read_a_product_promotion_conflict() — SELECT product_promotion JOIN campaign trùng khoảng thời gian
            end
            break Có xung đột, rollback và không xóa cache
                M-->>R: raise ProductConflicts
            end
            loop Mỗi sản phẩm
                M->>PR: create_a_promotion(db, data)
                PR->>PR: _next_promotion_id(db)
                PR->>DB: create_a_promotion_lock() — SELECT pg_advisory_xact_lock(64213, 1)
                PR->>DB: _next_promotion_id() — SELECT max(promotion_id) cộng 1
                PR->>DB: create_a_promotion() — INSERT promotion và product_promotion (flush)
            end
            Note over M,DB: Commit khi thành công, rollback toàn bộ khi lỗi
        end
        M->>CCa: invalidate_storefront_caches(products=True, offers_page=True)
        CCa->>Redis: DEL catalog:products promotion:offers_page
        R-->>B: 200 JSON PromotionRedirect hoặc 303 → ?kind=PRODUCT, notice
    else Tạo lẻ PRODUCT, ORDER hoặc CODE
        R->>M: create_promotion(session_factory, form)
        M->>M: _normalise_promotion_form(form)
        rect rgb(240, 245, 250)
            Note over M,DB: transaction(db)
            M->>PR: create_a_promotion_lock(db)
            PR->>DB: create_a_promotion_lock() — SELECT pg_advisory_xact_lock(64213, 1)
            opt PRODUCT
                M->>CL: lock_products(db, product_ids) qua catalog.facade
                CL->>CPR: read_products_for_share(db, product_ids)
                CPR->>DB: SELECT product_key ORDER BY product_key FOR SHARE
            end
            M->>CR: read_a_campaign_by_id(db, campaign_id, for_update=True)
            CR->>DB: SELECT campaign FOR UPDATE
            CR-->>M: Trạng thái chiến dịch sau khi lấy khóa
            Note over M,DB: Lấy giờ UTC sau khóa. Từ chối nếu đã ngừng hoặc hết hạn, giữ khóa đến cuối transaction
            M->>M: _validate_promotion_references(db, item)
            alt Loại PRODUCT
                M->>CL: active_product_key(db, product_id)
                CL->>CPR: read_a_product_active_key(db, product_id)
                CPR->>DB: read_a_product_active_key() — SELECT product_key WHERE ACTIVE
                M->>PR: read_a_product_promotion_conflict(db, product_key, campaign_start_date, campaign_end_date)
                PR->>DB: read_a_product_promotion_conflict() — SELECT product_promotion JOIN campaign trùng khoảng thời gian
            else Loại CODE
                M->>PR: read_a_code_promotion_exists(db, code)
                PR->>DB: read_a_code_promotion_exists() — SELECT code_promotion theo lower(code) LIMIT 1
            end
            M->>PR: create_a_promotion(db, data)
            PR->>PR: _next_promotion_id(db)
            PR->>DB: create_a_promotion_lock() — SELECT pg_advisory_xact_lock(64213, 1)
            PR->>DB: _next_promotion_id() — SELECT max(promotion_id) cộng 1
            PR->>DB: create_a_promotion() — INSERT promotion và bảng con PRODUCT, ORDER hoặc CODE (flush)
            Note over M,DB: Commit khi thành công, rollback khi lỗi
        end
        M->>CCa: invalidate_storefront_caches theo loại sau commit
        alt PRODUCT
            CCa->>Redis: DEL catalog:products promotion:offers_page
        else ORDER
            CCa->>Redis: DEL promotion:offers_page promotion:promo_bar
        else CODE
            CCa->>Redis: DEL catalog:home_vouchers promotion:offers_page promotion:promo_bar
        end
        M->>L: display_status(row)
        M-->>R: created
        R-->>B: 303 → /portal/promotion/promotions
    end
    opt PromotionValidationError hoặc ProductConflicts
        R-->>B: 409 hoặc 422 JSON, hoặc 303 → ?error, field, kind
    end
    opt IntegrityError
        R-->>B: 409 JSON hoặc 303 → ?error trùng sản phẩm hoặc mã voucher
    end
    opt ValueError, KeyError, ArithmeticError
        R-->>B: 422 JSON hoặc 303 → ?error
    end
```

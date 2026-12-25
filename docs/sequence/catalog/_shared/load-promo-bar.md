# Thanh ưu đãi storefront (UC-09)

```mermaid
sequenceDiagram
    participant R as Router storefront hoặc trang lỗi
    participant F as catalog.facade
    participant H as catalog.services.home
    participant C as catalog.cache
    participant Redis
    participant P as promotion.facade
    participant S as promotion.services.home_vouchers
    participant Repo as promotion.repository.promotions
    participant DB as PostgreSQL
    R->>F: load_promo_bar(request, session_factory)
    opt Accept text/html, không HX-Request, chưa nạp trong request
        F->>H: get_home_coupons(session_factory)
        H->>C: read(HOME_VOUCHERS, VOUCHERS)
        C->>Redis: GET catalog:home_vouchers
        C-->>H: tuple hoặc None
        opt Không có cache hợp lệ
            H->>P: home_vouchers(db, now UTC)
            P->>S: home_vouchers(db, now)
            S->>Repo: read_code_promotions_for_home(db, now)
            Repo->>DB: SELECT code_promotion JOIN promotion
            DB-->>Repo: Các mã đã chọn
            Repo-->>S: Dữ liệu và mốc hiệu lực
            S-->>P: Các mã hợp lệ và mốc gần nhất
            P-->>H: rows, boundary
            H->>C: write(tối đa 3 mã, voucher_ttl)
            C->>Redis: SET catalog:home_vouchers EX ttl
        end
        alt Thành công
            H-->>F: Tối đa 3 HomeCoupon
        else Lỗi đọc ưu đãi
            H->>H: Ghi cảnh báo
            H-->>F: Tuple rỗng
        end
        F-->>R: Gán request.state.promo_bar
    end
    Note over R: Ẩn thanh nếu không có mã. Trang chủ dùng lại kết quả.
```

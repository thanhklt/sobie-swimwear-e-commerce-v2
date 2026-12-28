# Plan: Giải xung đột PR 7 với `main` và bổ sung hai sơ đồ sequence

> Trạng thái: **developer đã duyệt 28/12/2026 (chat: "oke tôi duyệt plan")**. Commit và push vẫn chờ developer yêu cầu.
> PR: https://github.com/thanhklt/sobie-swimwear-e-commerce-v2/pull/7, nhánh `feat/uc-28-manage-product-promotion` (`a94d955`).
> `main` lúc lập plan: `15cf305`, đã gồm PR 4, PR 5 (UC-42) và PR 6 (UC-46).

## 1. Mục tiêu

1. PR 7 merge được vào `main`, giữ đủ hàm của cả UC-28 và UC-46.
2. Hai sơ đồ sequence còn thiếu mô tả đúng cách `catalog:products` được ghi theo mốc hiệu lực.

Không đổi hành vi nào của code.

## 2. Hiện trạng

GitHub báo PR 7 `CONFLICTING`. Dựng thử bằng `git merge-tree` cho thấy ba file bị cả hai bên sửa:

| File | Kết quả merge |
|---|---|
| `app/modules/catalog/facade.py` | Xung đột 2 chỗ |
| `app/modules/catalog/repository/products.py` | Xung đột 1 chỗ |
| `tests/shopping/test_uc18_header_count.py` | Git tự gộp đúng |

Cả ba chỗ xung đột đều do hai bên cùng thêm nội dung mới vào một vị trí, không bên nào sửa logic của bên kia. PR 5 không đụng file nào của PR 7.

## 3. Giải xung đột

Dùng `git merge origin/main` vào nhánh PR. Không rebase, không force push.

### 3.1. `app/modules/catalog/facade.py`

Trong `__all__`, thay cả khối xung đột bằng một dòng:

```python
    "invalidate_storefront_caches", "lock_product_for_review", "lock_products", "set_product_review_score",
```

Ở cuối file, giữ cả ba hàm, cách nhau hai dòng trống:

```python
async def lock_product_for_review(db: AsyncSession, product_key: UUID) -> None:
    await review_scores.lock_product_for_review(db, product_key)


async def set_product_review_score(db: AsyncSession, product_key: UUID, score: Decimal) -> None:
    await review_scores.set_product_review_score(db, product_key, score)


async def lock_products(db: AsyncSession, product_ids: Iterable[str]) -> None:
    await lookups.lock_products(db, product_ids)
```

### 3.2. `app/modules/catalog/repository/products.py`

Ở cuối file, giữ cả hai hàm, `update_a_product_review_score` (UC-46) trước, `read_products_for_share` (UC-28) sau, cách nhau hai dòng trống. Nội dung hai hàm giữ nguyên.

Phần import đã được Git gộp đúng, không sửa: có cả `update` (UC-46) và `col` (UC-28).

## 4. Sơ đồ sequence

Cả hai endpoint gọi `_storefront_products`, nên khi cache trống sẽ chạy truy vấn mốc và quy tắc TTL mới của UC-28. Dùng đúng câu chữ đã có trong `docs/sequence/catalog/storefront_products/get-products.md`.

Số dòng dưới đây tính sau khi merge. Các participant cần dùng đã có sẵn trong cả hai sơ đồ.

### 4.1. `docs/sequence/catalog/storefront_products/get-products-product-id.md`

Chèn ngay trước dòng 161 (`Common->>Common: _product_availability(db, rows)`):

```text
            Common->>PromoDiscounts: next_product_boundary(db, now UTC) qua promotion.facade
            PromoDiscounts->>PromoRepo: read_a_promotion_next_product_boundary(db, now)
            PromoRepo->>DB: MIN(mốc bắt đầu tương lai hoặc kết thúc) của PRODUCT và chiến dịch đang bật chưa hết hạn
            PromoDiscounts-->>Common: Mốc kế tiếp hoặc None
```

Thay dòng 175–176 (`write(PRODUCTS, ...)` và `SET catalog:products EX 3600`):

```text
            opt Không có mốc hoặc còn ít nhất một giây
                Common->>Cache: voucher_ttl(thời gian còn lại tính lúc ghi)
                Common->>Cache: write(PRODUCTS, PRODUCT_LIST, products, ttl)
                Cache->>Redis: SET catalog:products EX min(3600, số giây nguyên tới mốc)
            end
```

Giữ nguyên phần đánh giá sản phẩm mà PR 6 đã thêm vào sơ đồ này.

### 4.2. `docs/sequence/shopping/storefront_wishlists/get-account-wishlist.md`

Chèn ngay trước dòng 74 (`CC->>CC: _product_availability(db, rows)`):

```text
            CC->>PD: next_product_boundary(db, now UTC) qua promotion.facade
            PD->>PR: read_a_promotion_next_product_boundary(db, now)
            PR->>DB: MIN(mốc bắt đầu tương lai hoặc kết thúc) của PRODUCT và chiến dịch đang bật chưa hết hạn
            PD-->>CC: Mốc kế tiếp hoặc None
```

Thay dòng 81–82 (`write(PRODUCTS, ...)` và `SET catalog:products EX TTL`):

```text
            opt Không có mốc hoặc còn ít nhất một giây
                CC->>CCa: voucher_ttl(thời gian còn lại tính lúc ghi)
                CC->>CCa: write(PRODUCTS, PRODUCT_LIST, products, ttl)
                CCa->>Redis: SET catalog:products EX min(3600, số giây nguyên tới mốc)
            end
```

### 4.3. `docs/plans/UC-28.md`, mục 6

Câu "Trang chi tiết đọc giá qua facade trực tiếp, không dùng cache danh sách nên sequence của nó không đổi" không đúng, vì khối sản phẩm liên quan có đọc cache danh sách. Thay riêng câu đó bằng:

> Trang chi tiết (khối sản phẩm liên quan) và trang yêu thích (thêm nhanh vào giỏ) cũng dựng `catalog:products` khi cache trống, nên cập nhật `docs/sequence/catalog/storefront_products/get-products-product-id.md` và `docs/sequence/shopping/storefront_wishlists/get-account-wishlist.md`.

## 5. Các bước

| Bước | Ai làm | Việc |
|---|---|---|
| 1 | Claude | Tạo worktree `D:/Workspace/sobie-pr7` trên nhánh tạm `merge/pr7-main` từ `origin/feat/uc-28-manage-product-promotion`, rồi `git merge --no-ff --no-commit origin/main`. |
| 2 | Codex | Sửa đúng năm file ở mục 3 và 4 trong worktree đó. |
| 3 | Claude | Đọc lại diff, chạy kiểm chứng ở mục 6. |
| 4 | Developer | Xem kết quả, quyết định commit và push. |

- Cần nhánh tạm vì nhánh PR đang được checkout trong worktree của phiên khác. Khi được phép push, đẩy `merge/pr7-main` lên `feat/uc-28-manage-product-promotion`. Đây là fast-forward nên không cần force.
- Codex không làm bước 1 vì thư mục `.git` nằm ngoài vùng nó được ghi.
- Nếu `main` có commit mới và phát sinh xung đột ngoài mục 3, Claude dừng và báo lại.

Ràng buộc cho Codex:

- Đọc `AGENTS.md` trước. Không dùng skill superpowers và gitnexus.
- Chỉ sửa `app/modules/catalog/facade.py`, `app/modules/catalog/repository/products.py`, hai file sequence ở mục 4 và một câu trong `docs/plans/UC-28.md`.
- Không chạy lệnh Git làm thay đổi repo (`add`, `commit`, `merge --abort`, `reset`, `checkout`, `push`).
- Không sửa test, spec, `infra/`, dependency hay `.env`. Không đụng Docker và database.
- Không đổi tên hàm, không viết lại code đã có, không thêm comment.

## 6. Kiểm chứng

1. Không còn dấu `<<<<<<<`, `=======`, `>>>>>>>` trong năm file. `git diff --check` sạch.
2. So với `origin/main`, hai file catalog chỉ thêm phần của UC-28. So với `a94d955`, chỉ thêm phần của UC-46.
3. `python .github/check_architecture.py` và ruff `E9,F` như CI.
4. Hai khối mermaid có số `opt`/`alt` khớp số `end` và dựng được.
5. Test trên PostgreSQL và Redis tạm, tách khỏi container dev (cổng 5433 và 6379). Chia ba nhóm chạy song song, mỗi nhóm một PostgreSQL riêng vì test bắt buộc tên database là `uc01test`:
   - `tests/catalog`
   - `tests/promotion`
   - `tests/shopping tests/ordering tests/review`
6. Các module còn lại do CI của PR chạy sau khi push.

Đạt khi mọi mục trên pass và không có lỗi mới so với CI của `main`.

Đã thử trước trên bản sao ngoài repo, theo đúng cách giải ở mục 3: kiểm tra kiến trúc đạt. Bốn file test danh sách sản phẩm, chi tiết, thêm nhanh và số trên header có 33 test đạt. 13 test còn lại chưa chạy được vì cần PostgreSQL.

## 7. Commit đề xuất (chỉ làm khi developer yêu cầu)

1. `merge: đưa main vào feat/uc-28-manage-product-promotion` gồm merge và phần giải xung đột ở mục 3.
2. `docs(UC-28): bổ sung mốc hiệu lực vào sequence chi tiết và yêu thích` gồm mục 4 và plan này.

## 8. Ngoài phạm vi

- TTL có thể thiếu mốc của khuyến mãi vừa tạo khi hai request chen nhau (`_common.py`).
- Đơn có thể vẫn nhận giá giảm của khuyến mãi vừa kết thúc (`checkout.py`, có từ trước PR 7).
- Đổi thứ tự voucher trang chủ và hủy đơn chưa xóa key trang ưu đãi, thanh ưu đãi (GD-134).

## 9. Câu hỏi mở

Không có giả định `[GD]` mới.

## Kết quả

Thực thi ngày 28/12/2026 trong worktree `D:/Workspace/sobie-pr7`, nhánh `merge/pr7-main`. Merge `15cf305` vào `a94d955`, chưa commit.

Codex sửa đúng năm file, không lệch plan. Claude kiểm chứng lại:

| Kiểm tra | Kết quả |
|---|---|
| Dấu xung đột, `git diff --check` | Sạch |
| Diff hai file catalog so với `origin/main` và `a94d955` | Chỉ thêm phần của bên còn lại |
| `python .github/check_architecture.py` | Đạt |
| ruff 0.17.8, `E9,F`, cùng tham số với CI | Đạt |
| Mermaid 11 phân tích hai sơ đồ | Đạt |
| `tests/catalog` | 242 đạt |
| `tests/promotion` | 52 đạt |
| `tests/shopping`, `tests/review` | 64 đạt |
| `tests/ordering` | 117 đạt |

Tổng 475 test đạt, không có test lỗi hay bị bỏ qua. Test chạy theo năm nhóm song song thay vì ba (tách `tests/catalog` làm hai và tách `tests/ordering` riêng), mỗi nhóm một PostgreSQL và Redis tạm.

Chưa chạy: test của các module còn lại, để CI của PR chạy sau khi push.

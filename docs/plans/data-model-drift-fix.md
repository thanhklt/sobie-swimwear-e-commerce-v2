# Sửa code và test lệch data model

**Trạng thái** · Developer đã duyệt ngày 27/12/2026 (lập ngày 27/12/2026, sửa lần 2 cùng ngày: gộp việc bỏ giới hạn 5 bộ sưu tập theo yêu cầu của developer).

## Mục tiêu

1. Model ORM và test khớp lại với `infra/postgres/init.sql` và `specs/entity-model/data_model_v2.md`, để CI trên `main` xanh lại và tạo chiến dịch chạy được trên database mới.
2. Bỏ giới hạn 5 bộ sưu tập trên trang chủ ở cả máy chủ và giao diện portal (UC-17 luồng 2b, AC-71, AC-72).

## Hiện trạng

CI của `ac0e88c`: 16 test lỗi, 658 đạt, 1 bị bỏ qua. Cả 16 lỗi đều do `campaign_display_order_no` bị trống.

| Cột | `init.sql` | Code hiện tại | Hậu quả |
|---|---|---|---|
| `promotion.campaign.campaign_display_order_no` | `int NOT NULL`, `> 0` | Chưa có | Không tạo được chiến dịch, 16 test lỗi |
| `catalog.collection.collection_home_order_no` | `int NULL`, `> 0` | `smallint`, từ 1 đến 5. Máy chủ và giao diện chặn từ bộ thứ 6 | Không chọn được bộ thứ 6 |
| `catalog.product.product_total_score_review` | `numeric(2,1)` | `numeric(3,2)` | Chưa gây lỗi |

## Phần 1: Khớp model với database

| File | Thay đổi |
|---|---|
| `app/modules/promotion/models/campaign.py` | Thêm `campaign_display_order_no: int`, không có mặc định, `CheckConstraint("campaign_display_order_no > 0")`. |
| `app/modules/promotion/repository/campaigns.py` | `create_a_campaign` gán số lớn nhất hiện có cộng 1, bảng trống thì là 1. Đọc số này sau khi gọi `_next_campaign_id`, vì hàm đó đã giữ khóa advisory nên hai lần tạo cùng lúc không trùng số. Tính cả chiến dịch đã ngừng. |
| `app/modules/catalog/models/taxonomy.py` | `collection_home_order_no` bỏ `sa_type=SmallInteger`, CHECK đổi thành `collection_home_order_no > 0`. Bỏ import `SmallInteger`. |
| `app/modules/catalog/models/product.py` | `product_total_score_review` đổi thành `max_digits=2, decimal_places=1`. |

Không thêm cột vào dữ liệu trả về của `create_a_campaign` vì chưa nơi nào dùng.

## Phần 2: Bỏ giới hạn 5 bộ sưu tập

| File | Thay đổi |
|---|---|
| `app/modules/catalog/schemas.py` | `CollectionHomeOrderForm.collection_key` bỏ `max_length=5`. Giữ kiểm tra trùng. |
| `app/modules/catalog/services/taxonomy.py` | `set_collection_home_order` chỉ còn từ chối khóa trùng, câu báo là "Không chọn trùng bộ sưu tập". |
| `app/modules/catalog/routers/_validation.py` | Bỏ nhánh báo "Chỉ chọn tối đa 5 bộ sưu tập". |
| `app/modules/catalog/routers/portal_taxonomy.py` | `staff_collection_home_order` bỏ mã lỗi `too_many`. |
| `app/modules/catalog/templates/portal/taxonomy/page.html` | Xem bên dưới. |

Trong `page.html`:

- Số đếm đổi từ "(3/5)" thành "(3)", cả khi tải trang và khi JavaScript cập nhật.
- Bỏ câu báo `too_many`, dòng "Kéo thả lên một bộ đang hiển thị để thay thế", biến `limit`, `fullHint` và mọi nhánh kiểm tra đủ 5.
- Nút "Thêm" luôn dùng được với bộ chưa chọn, thêm vào cuối danh sách.
- Thả bộ chưa chọn lên một bộ đang hiển thị thì chèn vào trước bộ đó, không thay thế. Thả vào chỗ trống của danh sách thì thêm vào cuối.
- Kéo đổi chỗ trong danh sách, nút Lên, Xuống, Gỡ và nhắc thay đổi chưa lưu giữ nguyên.

Trang chủ (UC-09) đã hiện mọi bộ có vị trí nên không cần sửa.

## Thay đổi trong `tests/`

**Thêm `campaign_display_order_no` vào câu `INSERT INTO promotion.campaign`**, không đổi phần kiểm tra:

| File | Giá trị |
|---|---|
| `tests/catalog/test_uc09_storefront_home.py` | `(SELECT COALESCE(MAX(campaign_display_order_no), 0) + 1 FROM promotion.campaign)` |
| `tests/ordering/test_uc22_cancellation.py` | Như trên |
| `tests/promotion/test_uc28_batch.py` | Như trên |
| `tests/promotion/test_uc30_home_order.py` | Như trên |
| `tests/reporting/test_uc37_statistics.py` | `1`, vì test này dùng database trống |

Ba test còn lại trong 16 test lỗi gọi thẳng code trong `app/`, nên tự đạt khi sửa xong Phần 1.

**Sửa test theo quy tắc mới của UC-17:**

| File | Thay đổi | Lý do |
|---|---|---|
| `tests/catalog/test_uc17_collection_banner.py`, test AC-33 | Bỏ trường hợp gửi 6 bộ bị từ chối. Giữ trường hợp trùng và không tồn tại | AC-33 không còn giới hạn số bộ |
| `tests/catalog/test_uc17_collection_banner.py`, test AC-34 | Xóa `test_uc17_ac34_saves_replacement_in_the_same_home_position` | AC-34 đã bỏ từ 25/12/2026, AC-72 thay thế |
| `tests/catalog/test_uc17_taxonomy.py`, dòng 1236 và 1242 | Số đếm "3/5", "2/5" đổi thành "3", "2" | Theo giao diện mới |

**Test mới:**

| AC | File, tên test | Kiểm tra |
|---|---|---|
| UC-28 AC-15 | `tests/promotion/test_uc28_campaign_order.py`, `test_uc28_ac15_new_campaign_is_last` | Có sẵn A, B, C xếp theo thứ tự C, A, B. Tạo D qua `POST /portal/promotion/campaigns/new` với ngày bắt đầu sớm hơn cả ba. Thứ tự đọc từ DB là C, A, B, D |
| UC-17 AC-71 | `tests/catalog/test_uc17_taxonomy.py`, `test_uc17_ac71_saves_seven_home_collections` | Trình duyệt: đã chọn A đến E, bấm "Thêm" ở F và G rồi lưu. Trang hiện "(7)", DB lưu vị trí 1 đến 7, trang chủ hiện 7 bộ theo thứ tự A đến G |
| UC-17 AC-72 | `tests/catalog/test_uc17_taxonomy.py`, `test_uc17_ac72_drop_inserts_at_position` | Trình duyệt: kéo F thả lên C rồi lưu. DB lưu A, B, F, C, D, E ở vị trí 1 đến 6 |

Hai test trình duyệt dùng lại `_staff_browser` và `live_server` đang có. Mọi test tự xóa dữ liệu nó tạo. Mỗi test mới có comment `# UC-XX AC-n: <tên AC>` ngay trên hàm.

## Sơ đồ sequence

- `docs/sequence/promotion/portal_campaigns/post-campaigns-new.md`: thêm bước đọc số thứ tự lớn nhất trước khi `INSERT`.
- `docs/sequence/catalog/portal_taxonomy/post-taxonomy-collections-home-order.md`: bỏ "từ 0 đến 5 khóa", mã `too_many` và nhánh "Hơn 5 khóa".

Không có endpoint mới.

## Quyết định của developer

- **D1, chốt 27/12/2026:** bỏ luôn giới hạn 5 bộ sưu tập trong lần này, không chờ UC-17.

Không còn câu hỏi mở.

## Ngoài phạm vi

- Phần còn lại của UC-17: đổi tên bộ sưu tập không bắt chọn lại ảnh (AC-73) và các AC sau đó. UC-17 vẫn để `[ ]` trong `docs/TASKS.md`.
- Kéo thả sắp thứ tự chiến dịch, xóa cache trang ưu đãi (UC-28, UC-43).
- Model cho `review.review` (UC-46), `content.article` (UC-45) và `payment.bank_transaction` (UC-25). Ba bảng này thêm model khi làm UC tương ứng.
- Model cho `identity.account_id_counter`, vốn chưa có từ trước.
- Sửa `ci.yml`, và test COD luôn bị bỏ qua ở `tests/shipping/test_uc36_40_shipping.py:347`.

## Ràng buộc cho Codex

- Đọc `AGENTS.md` trước. Chỉ sửa các file trong plan này. Buộc phải sửa file khác thì dừng và báo lý do.
- Không commit, không push, không đổi nhánh. Không sửa `infra/`, `specs/`, `.github/`, `poetry.lock`, `pyproject.toml`, `docs/CURRENT_SESSION.md`, `docs/plans/UC-20.md`.
- Không sửa file của UC-20 đang làm song song: `app/main.py`, `app/security/session.py`, `app/modules/ordering/**`, `tests/ordering/test_uc20_place_order_qr.py`.
- Giữ nguyên comment UC đang có. Không thêm comment UC vào hàm repository, model hay hàm phụ trợ.
- Không đụng Docker, container `postgres` và `redis`. Không chạy test cần database, Claude chạy phần này.
- Không dùng skill superpowers và gitnexus. Không sửa mục "Kết quả".

## Kiểm chứng (Claude làm sau khi Codex xong)

1. Đọc toàn bộ diff, đối chiếu với plan.
2. So lại model với database tạo từ `init.sql`: ba cột trên không còn lệch.
3. Chạy toàn bộ `tests/`, gồm test trình duyệt, trên PostgreSQL và Redis tạm. Không dùng database của developer. Xong thì xóa container tạm.
4. Chạy `ruff check --isolated --select E9,F` như CI và `python .github/check_architecture.py`.
5. Tìm lại trong `app/`, `tests/` và `docs/sequence/`: không còn `too_many` và "tối đa 5 bộ sưu tập".

**Đạt khi:** 16 test đang lỗi đều đạt, ba test mới đạt, không có lỗi mới.

**Commit đề xuất**, chỉ thực hiện khi developer yêu cầu:

1. `fix(promotion): đồng bộ model và test với data model`
2. `feat(UC-17): bỏ giới hạn 5 bộ sưu tập trên trang chủ`

## Kết quả

Codex thực thi ngày 27/12/2026, không sửa file ngoài plan. Claude đọc lại và chỉnh thêm:

- Model `Campaign`: đặt `CHECK` tại cột như các cột khác.
- Test UC-28 AC-15: dùng mã chiến dịch từ `CD-9000`, vì `CD-9999` làm mã kế tiếp vượt giới hạn.
- Test UC-17 AC-71, AC-72: chờ lưu xong rồi mới đọc DB. AC-71 mở trang chủ bằng khách vãng lai.

| Kiểm tra | Kết quả |
|---|---|
| So model với database tạo từ `init.sql` | Không còn cột lệch |
| ruff `E9,F` và `.github/check_architecture.py` | Đạt |
| Toàn bộ test ở máy, trước khi chỉnh test | 674 đạt, 2 lỗi, 1 bỏ qua. 16 test lỗi cũ đều đạt. 2 lỗi là test mới AC-15 và AC-71 |
| Toàn bộ test ở máy, sau khi chỉnh test | Dừng giữa chừng theo yêu cầu của developer, chưa có lỗi nào tới lúc dừng. CI của PR chạy lại toàn bộ |

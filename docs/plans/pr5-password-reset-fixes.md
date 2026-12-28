# PR 5: sửa 3 lỗi luồng quên mật khẩu (UC-42) bằng HTMX

Trạng thái: developer đã duyệt ngày 28/12/2026, đồng ý D1 và D2 theo đề xuất. Lập ngày 28/12/2026.

- Nhánh: `feat/uc-42-reset-forgotten-password`, từ commit `cc36f51`.
- Người thực thi: Codex CLI, model `gpt-6.3-astra`, mức suy luận `low`.
- Người kiểm chứng: Claude đọc lại diff và tự chạy test.
- Đặc tả: [UC-42](../../specs/use-cases/identity/UC-42-reset-forgotten-password.md). Plan gốc: [UC-42.md](UC-42.md).

## 1. Mục tiêu

| Lỗi | Hiện tại | Sau khi sửa |
|---|---|---|
| 1. Bấm hai lần | "Xác nhận" hoặc "Lưu mật khẩu" gửi 2 request, trình duyệt hiện lỗi của request sau | Gửi 1 request, hiện đúng kết quả |
| 2. F5 | Gửi lại form cũ: mất màn đặt mật khẩu, hoặc mất thêm một lượt nhập mã | Mở lại đúng màn đang dở, không gửi lại gì |
| 3. Kẹt `busy` | Lưu thất bại đúng lúc quyền hết hạn thì mọi thao tác nhận 409 gần 5 phút | Về màn nhập email kèm thông báo, xin được mã mới ngay |

Developer đã chốt ngày 28/12/2026:

- Dùng HTMX cho lỗi 1 và 2.
- Không giới hạn số lượt gửi OTP.
- Không sửa trường hợp Redis lỗi giữa lúc giữ thời gian chờ và lúc ghi lượt.

## 2. Cách sửa

### 2.1. Form dùng HTMX (lỗi 1 và 2)

File `app/modules/identity/templates/storefront/password_resets/page.html`. Thêm một macro `hx(path)` trong file và gọi ở cả 4 form (gửi mã, xác nhận mã, gửi lại mã, lưu mật khẩu). Giữ nguyên `action` và `method` để form vẫn chạy khi tắt JavaScript.

| Thuộc tính | Tác dụng |
|---|---|
| `hx-post="<path>"` | Gửi form bằng HTMX, `path` trùng với `action` |
| `hx-disabled-elt="find button[type='submit']"` | Khóa nút khi đang gửi, tự mở khi request kết thúc |
| `hx-sync="this:drop"` | Bỏ qua lần gửi thêm khi form đang có request chạy |
| `hx-target="#main-content"`, `hx-select=".storefront-auth"` | Lấy phần nội dung từ trang đầy đủ, không cần template mảnh mới |
| `hx-swap="innerHTML show:window:top"` | Thay nội dung và cuộn lên đầu, giống khi tải trang mới |
| `hx-replace-url="<đường dẫn của password_reset_form>"` | Giữ URL là `/password-resets/new`, nên F5 là `GET` và mở đúng bước từ Redis |
| `data-swap-errors` | Cho phép hiện trang có status 4xx, 5xx (mục 2.2) |

### 2.2. Hiện trang lỗi khi dùng HTMX

File `app/static/js/htmx-setup.js` (mọi trang đều nạp). HTMX mặc định không hiện phản hồi 4xx, 5xx. Trong listener `htmx:beforeSwap` có sẵn, thêm một nhánh: đặt `shouldSwap = true` khi thỏa **cả hai** điều kiện:

- phần tử gửi request (`event.detail.requestConfig?.elt`) có `data-swap-errors`;
- `Content-Type` của phản hồi bắt đầu bằng `text/html`, để lỗi 403 sai Origin hoặc JSON 422 không làm trắng trang.

Nhánh 404 hiện có giữ nguyên. Trang không có `data-swap-errors` không đổi hành vi.

### 2.3. Chuyển trang khi dùng HTMX

File `app/modules/identity/routers/storefront_password_resets.py`. Thêm hàm phụ `_leave(request, response)`:

- Có `HX-Request: true`: trả 200 rỗng, header `HX-Redirect` là đích của `response`, giữ header chống cache.
- Không có: trả nguyên `response` 303 như hiện nay.

Dùng `_leave` ở hai chỗ trong `_run`: đã đăng nhập (về `/`) và đặt lại thành công (về `/login?password_reset=1`). HTTP status của các bước còn lại giữ nguyên, GD-3 không đổi.

### 2.4. Script đếm ngược chạy được nhiều lần

File `app/modules/identity/templates/_common/_auth_fields.html`, macro `otp_countdown`. Bọc toàn bộ nội dung script trong một khối `{ ... }`. Nếu không, `const` ở cấp ngoài cùng sẽ báo lỗi khai báo trùng khi HTMX nạp lại script. Trang đăng ký UC-01 dùng chung macro này và không đổi hành vi.

### 2.5. Gỡ kẹt `busy` (lỗi 3)

File `app/modules/identity/services/password_resets.py`, phần dọn lượt cuối `complete_password_reset`:

1. Kết quả còn ở bước `password` (lỗi lưu hoặc trùng mật khẩu cũ): thử trả lại quyền với hạn cũ.
2. Trả lại được: giữ nguyên kết quả như hiện nay.
3. Không trả lại được vì quyền đã hết hạn: xóa lượt `busy`, trả bước `email` với thông báo ở D1, giữ status theo nguyên nhân (500 lỗi lưu, 400 trùng mật khẩu).
4. Các kết quả khác (thành công, tài khoản bị khóa, phải nhập lại email): xóa lượt như hiện nay.

Lỗi Redis khi dọn lượt vẫn chỉ ghi log. Không sửa `_write_flow` hay hàm nào của `registration.py`.

## 3. Điểm developer đã xác nhận (28/12/2026)

- **D1 `[GD]`:** thông báo khi quyền hết hạn trong lúc lưu, đặc tả chưa có. Đề xuất: "Đặt lại mật khẩu không thành công. Vui lòng nhập lại email để bắt đầu lại."
- **D2 `[GD]`:** nơi đặt kiểm tra bấm hai lần và F5 trên Chrome. Đề xuất: đặt trong `.artifact/uc42/` theo mục 4 của `AGENTS.md`, vì đặc tả không có AC cho bấm hai lần. Thư mục này không được commit, nên CI không chạy kiểm tra đó.

## 4. File thay đổi

| File | Thay đổi |
|---|---|
| `app/modules/identity/templates/storefront/password_resets/page.html` | 2.1 |
| `app/static/js/htmx-setup.js` | 2.2 |
| `app/modules/identity/routers/storefront_password_resets.py` | 2.3 |
| `app/modules/identity/templates/_common/_auth_fields.html` | 2.4 |
| `app/modules/identity/services/password_resets.py` | 2.5 |
| `tests/identity/test_uc42_reset_forgotten_password.py` | Mục 5 |
| `docs/sequence/identity/storefront_password_resets/post-password-resets-{new,otp,otp-resend,password}.md` | Nhánh `HX-Redirect` khi đã đăng nhập; riêng `password` thêm nhánh thành công và nhánh quyền hết hạn |
| `docs/plans/UC-42.md` | Thêm GD-8 (D1) vào mục 6, cập nhật dòng AC-3, AC-16, AC-22 ở mục 5 |

Không thêm hàm router hoặc service công khai, nên không có comment UC mới. Không gắn comment UC cho `_leave`.

## 5. Test

Test hiện có phải đạt mà không sửa assert.

| AC | Test mới | Assert chính |
|---|---|---|
| 3 | `test_uc42_ac3_htmx_returns_home` | Đã đăng nhập, 4 POST có `HX-Request`: 200, `HX-Redirect` là `/`, thân rỗng |
| 16 | `test_uc42_ac16_htmx_success_opens_login` | `HX-Redirect` là `/login?password_reset=1`; mật khẩu mới đúng, không còn phiên, không cấp cookie phiên |
| 22 | `test_uc42_ac22_failed_save_after_grant_expires` | Lỗi lưu ở giây 299, đồng hồ qua giây 301 trước khi dọn lượt: 500, màn nhập email, đúng thông báo D1; mật khẩu và phiên giữ nguyên; nhập lại email ngay nhận mã mới |
| 18 | `test_uc42_ac18_same_password_after_grant_expires` | Trùng mật khẩu cũ và quyền hết hạn trong lúc kiểm tra: 400, màn nhập email, đúng thông báo D1; không còn kẹt 409 |

Kiểm tra trên Chrome (`.artifact/uc42/`, Claude viết và chạy):

- Bấm hai lần cách nhau 150 ms ở cả 4 form: đúng 1 POST.
- Lưu thành công rồi bấm tiếp ngay khi trang đang chuyển: vẫn dừng ở trang đăng nhập với thông báo thành công.
- F5 ở màn nhập mã, sau khi nhập sai và ở màn đặt mật khẩu: 0 POST, đúng màn, không mất lượt.
- Lỗi 400, 429, 500 hiện đúng thông báo; đồng hồ đếm ngược vẫn chạy sau nhiều lần thay nội dung; không có lỗi JavaScript.
- Tắt JavaScript: đi hết luồng thành công.
- Trang đăng ký: đồng hồ đếm ngược và nút gửi lại chạy như trước.

## 6. Kiểm chứng (Claude chạy)

1. Đọc toàn bộ diff, đối chiếu mục 2 và bảng file ở mục 4.
2. Trên PostgreSQL và Redis tạm, tách riêng dữ liệu dev:
   - `tests/identity` (UC-01 đến UC-08, UC-42);
   - `tests/catalog/test_uc13_info_pages_browser.py` và `tests/ordering/test_uc20_place_order_qr.py`, vì `htmx-setup.js` dùng chung;
   - các test còn lại trong `tests/`, để chắc không có lỗi mới.
3. `python .github/check_architecture.py` và Ruff như CI.
4. Kiểm tra trên Chrome ở mục 5.

Đạt khi mọi test đạt, không có lỗi mới so với `cc36f51`, và mọi mục kiểm tra trên Chrome đúng.

Điều kiện cần: Docker đang chạy. Lúc lập plan, Docker trên máy chưa bật.

## 7. Ràng buộc cho Codex

- Đọc `AGENTS.md` trước. Chỉ sửa file ở mục 4; cần sửa file khác thì dừng và báo lý do.
- Không commit, không push, không đổi nhánh. Không đụng `infra/`, DB, Docker, dependency, `.env`, `specs/`.
- Không sửa hành vi UC-01. Không làm yếu test cũ.
- Không dùng skill superpowers và gitnexus.
- Báo lại file đã sửa, lệnh đã chạy với kết quả thật và điểm lệch plan.

## 8. Ngoài phạm vi

- Giới hạn số lượt gửi OTP; lỗi Redis giữa hai lần ghi khi gửi mã.
- Bấm hai lần và F5 ở trang đăng ký UC-01.
- Khi tắt JavaScript, lỗi 1 và 2 vẫn còn.
- Mất mạng khi đang gửi: nút tự mở lại để thử lại, chưa có thông báo riêng.

## 9. Commit đề xuất

`fix(UC-42): chống gửi trùng, giữ bước khi tải lại và gỡ kẹt khi hết hạn`

Chỉ commit và push khi developer yêu cầu.

## 10. Câu hỏi mở

Không còn. D1 và D2 đã được duyệt.

## Kết quả

Thực thi ngày 28/12/2026 bằng `gpt-6.3-astra` mức `low`. Claude đọc lại diff và tự chạy kiểm chứng.

**Phạm vi phần Astra:** đúng 11 file ở mục 4, không sửa assert cũ, không đổi `registration.py`.

| Kiểm tra | Kết quả |
|---|---|
| `tests/identity` | 186 đạt |
| `tests/catalog` | 242 đạt |
| `tests/ordering`, `tests/inventory` | 176 đạt |
| `tests/shopping`, `promotion`, `reporting`, `search`, `shipping` | 144 đạt |
| **Toàn bộ** | **748 đạt, 0 lỗi** |
| `.github/check_architecture.py`, Ruff 0.17.8 như CI | Đạt |
| Chrome, `.artifact/uc42/test_password_reset_browser.py` | 9/9 đạt |

| AC | Test mới | Code cũ | Code mới |
|---|---|---|---|
| 3 | `test_uc42_ac3_htmx_returns_home` | Trượt | Đạt |
| 16 | `test_uc42_ac16_htmx_success_opens_login` | Trượt | Đạt |
| 18 | `test_uc42_ac18_same_password_after_grant_expires` | Trượt | Đạt |
| 22 | `test_uc42_ac22_failed_save_after_grant_expires` | Trượt | Đạt |

Trên Chrome, khi lưu thành công, nút vẫn bị khóa cho tới lúc trang đăng nhập mở ra, nên bấm thêm không gửi request thứ hai.

**Bổ sung theo yêu cầu của developer (28/12/2026):** sửa mũi tên rơi xuống dòng dưới khi nút bị khóa. Trong `app/modules/identity/css/storefront-auth.css`, `display: block` nay chỉ áp dụng cho nút đếm ngược thay vì mọi nút bị khóa. Trang đăng ký dùng chung CSS này nên cũng hết lỗi. Kiểm tra trên Chrome ở chiều rộng 1280 và 390: bố cục 4 nút giống hệt nhau trước và khi khóa. Chạy lại `tests/identity`: 186 đạt; `test_password_reset_browser.py`: 9/9 đạt.

**Giới hạn còn lại:**

- Kiểm tra trên Chrome dùng PostgreSQL thật, còn Redis, email và đồng hồ server là giả lập.

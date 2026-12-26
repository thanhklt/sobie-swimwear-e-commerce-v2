# Giao diện giai đoạn 2

Cập nhật: 25/12/2026. Trạng thái: **đã duyệt**.

Ảnh do Codex tạo theo [BR-GIAIDOAN2](../../../specs/business-requirements/BR-GIAIDOAN2.md) và các UC. Ảnh minh họa bố cục và nội dung, không phải ảnh chụp ứng dụng. Khi ảnh khác UC thì theo UC.

Phong cách storefront theo [thiết kế trang chủ](00-thiet-ke-goc-trang-chu.webp) developer gửi ngày 25/12/2026. Logo và favicon lấy từ `sobie-metadata/` trên R2. Portal giữ nguyên giao diện hiện tại.

## Bảng màu

Mã màu đo từ ảnh thiết kế và favicon, đã chốt 25/12/2026 (TT-05, GD-141).

| Màu | Mã | Dùng cho |
|---|---|---|
| Navy | `#001F44` | Chữ, nút chính, thanh trên cùng, footer |
| Xanh ngọc | `#00BDCD` | Nét sóng, mục đang chọn, điểm nhấn |
| Xanh ngọc nhạt | `#B2F6FA` | Nền thẻ voucher |
| Vàng | `#F8C027` | Sao đánh giá |
| Xám nhạt | `#EEEFF3` | Nền ảnh sản phẩm |

## Chỗ khác với thiết kế gốc

Các chỗ dưới đây theo quyết định đã chốt trong BR-008 và BR-011.

| Chỗ | Thiết kế gốc | Ảnh trong báo cáo |
|---|---|---|
| Bán chạy nhất | 6 sản phẩm | 5 sản phẩm |
| Thẻ voucher | Không có mã | Có mã |
| Đánh giá | Ảnh khách, họ tên đầy đủ | Tên che, không có ảnh khách |
| Thẻ sản phẩm | Nút tim ở khối Bán chạy | Nút tim, điểm sao, thêm nhanh ở mọi thẻ |

## Thay đổi chung

| Phần | Hiện tại | Sau khi sửa |
|---|---|---|
| Màu storefront | Đen, trắng, vàng chanh | Navy, trắng, xanh ngọc |
| Trên cùng | Hotline và Zalo | Thanh ưu đãi chạy chữ |
| Menu | 6 mục, từ Trang chủ đến Giới thiệu | Đồ bơi nữ, Đồ bơi nam, Trẻ em, Bộ sưu tập, Góc SOBIE |
| Tìm kiếm | Ô nhập luôn hiện | Biểu tượng, bấm để mở ô nhập |
| Footer | Theo giai đoạn 1 | Nền navy, 4 cột, có hỗ trợ và ô nhận ưu đãi |
| Thẻ sản phẩm | Chưa có điểm từ đánh giá thật | Điểm sao, nút tim, nút thêm nhanh |
| Portal | Giữ nguyên bộ màu | Thêm mục Giao dịch, Đánh giá, Góc SOBIE |

Ba mục mới của portal nằm trong nhóm "Bán hàng" (đã chốt 25/12/2026, GD-142).

## Màn hình storefront

### 1. Trang chủ (UC-09)

Ba ảnh nối tiếp từ trên xuống: banner, thẻ voucher, ô giới tính, bán chạy; bộ sưu tập, cam kết, đánh giá; Góc SOBIE, câu hỏi thường gặp, footer.

![Trang chủ phần 1](01-trang-chu-phan-1.png)
![Trang chủ phần 2](02-trang-chu-phan-2.png)
![Trang chủ phần 3](03-trang-chu-phan-3.png)

### 2. Trang chủ trên điện thoại (UC-09)

Menu thu vào nút mở, thứ tự khối không đổi.

![Trang chủ điện thoại](04-trang-chu-dien-thoai.png)

### 3. Trang ưu đãi, trang mới (UC-43)

Ưu đãi gom theo chiến dịch. Chiến dịch sắp diễn ra ghi ngày bắt đầu, sản phẩm chưa hiện giá giảm.

![Trang ưu đãi](05-trang-uu-dai.png)

### 4. Danh sách và tìm kiếm sản phẩm (UC-10, UC-11)

Ô tìm kiếm mở từ header. Thẻ có điểm sao, sản phẩm chưa có đánh giá thì để trống.

![Danh sách sản phẩm](06-danh-sach-san-pham.png)

### 5. Chi tiết sản phẩm (UC-12)

Thêm điểm sao, số lượt và danh sách đánh giá. Trang này chỉ để đọc đánh giá.

![Chi tiết sản phẩm](07-chi-tiet-san-pham-danh-gia.png)

### 6. Thanh toán (UC-19, UC-20)

Lựa chọn chuyển khoản QR bấm được.

![Thanh toán](08-thanh-toan-chon-qr.png)

### 7. Đơn hàng có mã QR (UC-20, UC-21)

Trang tự chuyển sang "Đã thanh toán" khi tiền về. Tên ngân hàng và số tài khoản chờ TT-06.

![Đơn hàng mã QR](09-don-hang-ma-qr.png)

### 8. Đánh giá từ đơn đã giao (UC-21, UC-46)

Mỗi sản phẩm trong đơn có một nút "Đánh giá", mở form chọn sao và nhận xét.

![Đánh giá sản phẩm](10-don-da-giao-danh-gia.png)

### 9. Quên mật khẩu, luồng mới (UC-42)

Ba bước là ba màn hình riêng, ghép chung một ảnh.

![Quên mật khẩu](11-quen-mat-khau.png)

### 10. Góc SOBIE, trang mới (UC-44)

![Danh sách bài viết](12-goc-sobie-danh-sach.png)
![Chi tiết bài viết](13-goc-sobie-bai-viet.png)

## Màn hình portal

### 11. Quản lý bài viết, trang mới (UC-45)

Đổi thứ tự bằng kéo thả hoặc nút lên, xuống.

![Quản lý bài viết](14-portal-bai-viet.png)

### 12. Quản lý đánh giá, trang mới (UC-47)

Nhân viên chỉ ẩn hoặc hiện lại, không sửa hay xóa.

![Quản lý đánh giá](15-portal-danh-gia.png)

### 13. Tra cứu giao dịch, trang mới (UC-48)

Chỉ để xem, có lọc theo kết quả và tìm theo nội dung.

![Tra cứu giao dịch](16-portal-giao-dich.png)

### 14. Popup xác nhận tạo voucher (UC-30, tương tự UC-29)

Thêm dòng số tiền được giảm. UC-29 dùng cùng kiểu popup.

![Xác nhận tạo voucher](17-portal-xac-nhan-voucher.png)

## Thay đổi nhỏ, không có ảnh riêng

| Màn hình | Thay đổi |
|---|---|
| Đăng nhập (UC-02) | Nút "Quên mật khẩu" hoạt động |
| Giới thiệu, Chính sách, FAQ (UC-13) | Đổi trả 7 ngày, câu hỏi mới, phần liên hệ |
| Yêu thích (UC-38) | Dùng thẻ sản phẩm mới |
| Quản lý bộ sưu tập (UC-17) | Chọn hơn 5 bộ, đổi tên phải thay ảnh |
| Thêm và sửa bài viết (UC-45) | Form tiêu đề, ảnh đại diện, nội dung |

## Lưu ý khi làm code

- Logo trong ảnh do AI vẽ lại. Khi làm dùng file logo trên R2. Footer dùng `sobie-metadata/logo-trang.webp`. Banner trang chủ trên R2 dùng cặp `trang-chu__pc.webp` và `trang-chu__mobile.webp`.
- Footer trong ảnh 05, 09 đến 13 vẽ rút gọn hoặc khác chữ. Footer đúng là ảnh 03.
- Nút "Thêm vào giỏ" ở ảnh 07 giữ các quy tắc hiện có của UC-12.
- Ảnh sản phẩm, giá và tên trong ảnh là dữ liệu giả.
- Chữ và khoảng cách giữa các ảnh lệch nhau nhẹ. Khi làm giữ font và lưới hiện có của dự án.

## Kết quả sửa giao diện (26/12/2026)

Đã sửa trên nhánh `feature/giaidoan2-giao-dien`: ảnh 01, 02, 03, 04, 06, 07, 08, 09, 10, trừ các phần dưới đây.

| Chưa làm | Lý do |
|---|---|
| Ảnh 05, 11, 12, 13, 14, 15, 16 | Chưa có trang và dữ liệu của UC-42, UC-43, UC-44, UC-45, UC-47, UC-48 |
| Đánh giá ở ảnh 02, 07 và 10 | Chưa có dữ liệu của UC-46 |
| Bài viết Góc SOBIE trên trang chủ | Chờ UC-44 |
| Ảnh 17 | Chưa làm trong lượt này |
| Tên ngân hàng và tự cập nhật ở ảnh 09 | Backend chưa cung cấp |

### Câu hỏi mở

| Mã | Đang làm tạm | Cần developer quyết định |
|---|---|---|
| [GD] | "Khám phá ngay" mở `/products`, "Xem chi tiết" mở khối voucher trang chủ | Đổi sang trang ưu đãi khi có UC-43 |
| [GD] | Góc SOBIE, Facebook, Instagram báo "sắp ra mắt" | Chờ UC-44 và link mạng xã hội (TT-03) |
| [GD] | Ô nhận ưu đãi chỉ hiện thông báo, không lưu email | Có làm chức năng này không |
| [GD] | Thanh ưu đãi chỉ chạy voucher trang chủ, chưa có khuyến mãi đơn hàng | Bổ sung theo UC-09 |
| [GD] | Bảo hành và câu hỏi bơi luyện tập ghi "đang được cập nhật" | Nội dung chính thức (TT-02) |
| [GD] | Bộ sưu tập không có mã, dùng slug tên bộ làm thư mục R2 | Xác nhận quy ước thư mục khi tải banner mới |
| [GD] | Service và test AC-30 hiện cho đổi tên mà giữ ảnh cũ | Có bắt buộc thay ảnh khi đổi tên như UC-17 v28 không? |
| [GD] | DB vẫn giới hạn 5 bộ sưu tập trên trang chủ | UC-09 AC-16 bỏ giới hạn, sửa khi làm UC-17 |

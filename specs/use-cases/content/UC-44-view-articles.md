# UC-44: Xem bài viết Góc SOBIE

## Metadata
- **ID:** UC-44
- **Module:** content
- **Liên quan tới BR:** BR-009, BR-008 (BR-GIAIDOAN2)
- **Status:** draft
- **Phạm vi:** Giai đoạn 2

## Actor
Khách vãng lai, Khách hàng

## Trigger
Khách chọn "Góc SOBIE" trên header, chọn "Xem tất cả bài viết" hoặc một thẻ bài trên trang chủ, hoặc mở trực tiếp địa chỉ danh sách hay bài viết.

## Preconditions
- Khách truy cập storefront. Không yêu cầu đăng nhập.

## Main Flow
1. Khách chọn "Góc SOBIE" trên header hoặc "Xem tất cả bài viết" ở khối 8 trang chủ.
2. Hệ thống lấy danh sách bài Hiển thị theo thứ tự Nhân viên lưu tại UC-45. Hệ thống dùng dữ liệu Redis hợp lệ, xử lý lỗi theo E1.
3. Hệ thống chia danh sách thành từng trang 12 bài. Mỗi thẻ có ảnh đại diện, tiêu đề và liên kết "Đọc bài". Khách chuyển trang bằng số trang, "Trang trước" và "Trang sau".
   - **Trang 1:** banner gồm ảnh, tiêu đề "Góc SOBIE" và câu "Cách chọn size, hiểu chất liệu và giữ đồ bơi bền lâu.". Bên dưới là slider "Bài viết nổi bật" lấy 4 bài đầu và lưới "Khám phá thêm" lấy 8 bài tiếp theo nếu có.
   - **Trang 2 trở đi:** banner ngắn ghi "Trang N" và lưới 3 cột.
4. Khách chọn một thẻ. Hệ thống tra địa chỉ hiện tại và trạng thái bài trực tiếp trong PostgreSQL.
5. Với bài Hiển thị, hệ thống hiện tiêu đề, ảnh đại diện, ngày tạo theo giờ `Asia/Ho_Chi_Minh` và nội dung có định dạng đã lọc ở UC-45. Cột bên "Bài viết nổi bật" lấy 5 bài đầu theo thứ tự đã lưu, bỏ qua bài đang đọc, kèm nút "Xem tất cả bài viết".
6. Hệ thống dựng lại HTML mỗi lần tải danh sách hoặc chi tiết, trả `Cache-Control: private, no-cache`, không gửi `ETag`.

## Alternative Flows
- **1a. Mở trực tiếp:** Địa chỉ danh sách bắt đầu ở bước 2. Địa chỉ bài hoặc thẻ bài trên trang chủ dẫn thẳng tới bước 4.
- **2a. Trang chủ:** UC-09 gọi `facade` của `content` để lấy tối đa 3 bài đầu trong danh sách ở bước 2 trước khi phân trang. Nếu không có bài hoặc không tải được dữ liệu, UC-09 chỉ ẩn khối Góc SOBIE, không để khoảng trống.
- **3a. Danh sách trống:** Hiện "Chưa có bài viết", nút "Xem đồ bơi" mở trang sản phẩm (UC-10) và ẩn phân trang.
- **3b. Không có ảnh đại diện:** Dùng ảnh mặc định của bài viết `https://pub-dd722514e9f641778e68b653300a7d74.r2.dev/default-image.webp` ở danh sách, cột bên, trang chủ và trang chi tiết.

## Exceptions
- **E1. Cache thiếu, hỏng hoặc Redis lỗi:** Đọc toàn bộ danh sách bài Hiển thị từ PostgreSQL, thử ghi lại Redis với TTL 1 giờ. Dù ghi lỗi vẫn trả dữ liệu vừa đọc. Áp dụng cả cho bước 2a.
- **E2. Số trang sai:** Khi có bài, số trang không hợp lệ hoặc nhỏ hơn 1 về trang 1, vượt trang cuối về trang cuối.
- **E3. Không tìm thấy bài:** Bài Ẩn, bài đã xóa, địa chỉ cũ sau đổi tiêu đề và địa chỉ không tồn tại đều trả HTTP 404 bằng trang chung của UC-13 E1.4. Không chuyển hướng hay tiết lộ trạng thái bài.

## Postconditions
- Khách xem danh sách, chi tiết hoặc trang 404. Dữ liệu bài viết không thay đổi.

## Acceptance Criteria

### AC-1: Mở danh sách
Given: có 1 bài Hiển thị
When: Khách vãng lai và Khách hàng lần lượt dùng menu Góc SOBIE, "Xem tất cả bài viết" và địa chỉ trực tiếp
Then: cả 6 lượt đều mở danh sách có 1 thẻ, không yêu cầu đăng nhập

### AC-2: Phân trang sau khi loại bài Ẩn
Given: có 13 bài Hiển thị theo thứ tự A đến M và 1 bài Ẩn giữa A và B
When: khách mở trang 1 rồi trang 2
Then: trang 1 có 12 thẻ A đến L, trang 2 chỉ có M, mỗi thẻ có đúng ảnh đại diện và tiêu đề của bài

### AC-3: Điều chỉnh số trang
Given: có 13 bài Hiển thị
When: khách lần lượt yêu cầu trang "abc", -1, 0 và 3
Then: 3 lượt đầu trả trang 1 gồm 12 bài, lượt cuối trả trang 2 gồm 1 bài

### AC-4: Chưa có bài
Given: có 2 bài Ẩn và 0 bài Hiển thị
When: khách yêu cầu trang 5
Then: hiện "Chưa có bài viết" và nút "Xem đồ bơi" mở trang sản phẩm, không có thẻ hay điều khiển phân trang

### AC-5: Mở chi tiết
Given: bài A tạo lúc 18 giờ UTC ngày 24/12/2026, sửa ngày 27/12/2026 và đang Hiển thị
When: khách chọn A từ danh sách, từ trang chủ và mở trực tiếp
Then: cả 3 lượt hiện tiêu đề, ảnh đại diện, ngày 25/12/2026 và nội dung mới nhất của A với đúng định dạng

### AC-6: Ảnh mặc định
Given: A là bài Hiển thị duy nhất và thiếu ảnh đại diện
When: khách xem trang chủ, danh sách và chi tiết
Then: cả 3 nơi dùng cùng ảnh mặc định của Sobie

### AC-7: Không tiết lộ bài Ẩn
Given: cùng một khách có 2 sản phẩm trong giỏ và 1 sản phẩm yêu thích
When: khách mở bài Ẩn, bài đã xóa, địa chỉ cũ sau đổi tiêu đề và địa chỉ không tồn tại
Then: cả 4 lượt trả HTTP 404 cùng giao diện UC-13 E1.4, số trên header lần lượt là 2 và 1, không chuyển hướng hay hiện thông tin bài

### AC-8: Chi tiết bỏ qua cache
Given: Redis còn A sau khi thao tác ẩn A đã commit nhưng xóa cache lỗi
When: khách mở A từ thẻ cũ
Then: hệ thống đọc PostgreSQL, không đọc Redis và trả HTTP 404 ngay lần đầu

### AC-9: Dữ liệu cho trang chủ
Given: thứ tự đã lưu là B, A, D, C, E và A đang Ẩn
When: UC-09 gọi `facade` của `content`
Then: kết quả gồm đúng 3 bài B, D, C theo thứ tự đó

### AC-10: Khối 8 có ít bài hoặc gặp lỗi
Given: các khối khác có dữ liệu hợp lệ
When: UC-09 lần lượt nhận 2 bài, 0 bài hoặc lỗi tải từ `facade`
Then: lần đầu hiện đúng 2 bài, 2 lần sau chỉ ẩn khối Góc SOBIE, không chừa khoảng trống

### AC-11: Dùng lại danh sách
Given: Redis có danh sách hợp lệ gồm 13 bài
When: khách mở trang 2 và UC-09 lấy bài qua `facade`
Then: trang 2 nhận bài thứ 13, trang chủ nhận 3 bài đầu, không truy vấn DB lấy danh sách

### AC-12: Nạp lại cache
Given: PostgreSQL có 13 bài Hiển thị và 1 bài Ẩn
When: khách mở trang 1 khi cache thiếu, hỏng hoặc đọc Redis lỗi
Then: mỗi lần trả 12 bài đầu và thử ghi đủ 13 bài Hiển thị vào Redis với TTL 3.600 giây, kể cả khi ghi lỗi vẫn trả đủ 12 bài

### AC-13: HTML công khai
Given: có 1 bài Hiển thị
When: khách tải danh sách và chi tiết 2 lần mỗi trang
Then: cả 4 phản hồi đều dựng lại HTML, có `Cache-Control: private, no-cache`, không có `ETag`, không lưu HTML vào Redis

### AC-14: Nội dung an toàn
Given: bài lưu qua UC-45 có chữ đậm cùng đầu vào chứa script, thuộc tính sự kiện và liên kết `javascript:`
When: khách mở bài và tương tác với nội dung
Then: chữ đậm còn nguyên, cả 3 nguồn mã lạ đều bị loại, không có mã lạ chạy

### AC-15: Phạm vi đọc bài
Given: có 1 bài Hiển thị
When: khách xem danh sách và chi tiết
Then: cả 2 trang không có chức năng bình luận, chia sẻ, phân loại hay tìm kiếm bài viết

### AC-16: Bài viết nổi bật trên trang danh sách
Given: có 13 bài Hiển thị theo thứ tự A đến M
When: khách mở trang 1 rồi trang 2
Then: trang 1 có slider "Bài viết nổi bật" gồm A, B, C, D và lưới "Khám phá thêm" gồm E đến L
And: trang 2 có banner ngắn ghi "Trang 2" và lưới chỉ có M, không có slider

### AC-17: Cột bên ở trang bài viết
Given: có 7 bài Hiển thị theo thứ tự A đến G
When: khách mở bài B rồi mở bài G
Then: cột bên của B là A, C, D, E, F, cột bên của G là A, B, C, D, E
And: nút "Xem tất cả bài viết" mở trang danh sách

## Dependencies
- **Upstream UC:** [UC-45 Quản lý bài viết Góc SOBIE](UC-45-manage-articles.md).
- **Downstream UC:** [UC-09 Xem trang chủ](../catalog/UC-09-view-home-page.md) quy định cách hiển thị khối 8.
- **Related:** [UC-13 E1.4](../catalog/UC-13-view-info-pages.md) và [UC-10 E2](../catalog/UC-10-browse-category.md).

## Notes
### Quyết định đã chốt
- Trang chủ và danh sách dùng chung thứ tự, chỉ lấy bài Hiển thị. Cache dữ liệu danh sách theo BR-GIAIDOAN1 (đã chốt 25/12/2026).
- Mỗi trang có 12 bài. Số trang sai hoặc dưới 1 về trang 1, vượt giới hạn về trang cuối. Danh sách trống báo "Chưa có bài viết" và ẩn phân trang. (GD-118, đã chốt 27/12/2026)
- Bố cục trang danh sách và trang bài viết theo [bản thiết kế Góc SOBIE](https://claude.ai/artifact/FWRgxQ7v5z3eabn1tbjDMv), thay ảnh 12 và 13 trong `docs/design/giai-doan-2/`. Banner không có ba thẻ giới tính. Trang chưa có bài giữ nút "Xem đồ bơi". (GD-164, đã chốt 27/12/2026)
- "Bài viết nổi bật" lấy theo thứ tự đã lưu ở UC-45, không có đánh dấu riêng. (GD-165, đã chốt 27/12/2026)
- Ảnh mặc định của bài viết là `default-image.webp` ở gốc bucket `sobie-e-commerce-website`. Ảnh có nền trong suốt và hình màu đen nên đặt trên nền sáng. Ảnh này chỉ dùng cho bài viết, không thay ảnh mặc định của sản phẩm. (GD-166, đã chốt 27/12/2026)
- Chi tiết hiện ngày tạo theo giờ `Asia/Ho_Chi_Minh` và đọc DB trực tiếp để bài vừa ẩn trả 404 ngay cả khi Redis lỗi. Trang danh sách và khối trang chủ đọc chung một cache Redis, thẻ bài không hiện ngày tạo. (GD-119, đã chốt 26/12/2026)

### Giả định [GD]
Không còn giả định chờ duyệt.

## History
- v1 (2026-12-25): Đặc tả danh sách, chi tiết và dữ liệu Góc SOBIE cho trang chủ.
- v2 (2026-12-26): Chốt ngày tạo và cách đọc chi tiết bài trực tiếp từ PostgreSQL.
- v3 (2026-12-26): developer xác nhận trang danh sách đọc Redis và ngày tạo chỉ hiện ở trang bài viết.
- v4 (2026-12-27): chốt 12 bài mỗi trang (GD-118), bố cục theo thiết kế mới, bài nổi bật, cột bên và ảnh mặc định. Thêm AC-16, AC-17.

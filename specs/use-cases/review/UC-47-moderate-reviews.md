# UC-47: Quản lý đánh giá

## Metadata
- **ID:** UC-47
- **Module:** review
- **Liên quan tới BR:** BR-011, BR-008 (BR-GIAIDOAN2)
- **Status:** draft
- **Phạm vi:** Giai đoạn 2

## Actor
Nhân viên

## Trigger
Nhân viên mở trang quản lý đánh giá trong portal.

## Preconditions
- Nhân viên đã đăng nhập portal.

## Main Flow
1. Server kiểm tra phiên và vai trò Nhân viên khi tải trang và khi nhận từng thao tác. Trang đọc DB trực tiếp, không cache và trả `Cache-Control: no-store`.
2. Hệ thống liệt kê cả đánh giá Hiển thị và Ẩn, mới nhất trước, 20 dòng mỗi trang. Mỗi dòng gồm sản phẩm, mã đơn, tên khách đầy đủ, số sao, nhận xét dạng văn bản thuần nếu có, thời điểm gửi theo `Asia/Ho_Chi_Minh` và trạng thái Hiển thị hoặc Ẩn. Không có bộ lọc hay ô tìm kiếm [GD-106].
3. Nhân viên chọn Ẩn cho một đánh giá đang hiển thị. Server kiểm tra đánh giá còn tồn tại và đọc trạng thái hiện tại.
4. Hệ thống chuyển trạng thái sang Ẩn và cập nhật điểm theo quy tắc bên dưới. Không thay đổi số sao hoặc nhận xét.
5. Sau commit, dòng trong portal mang trạng thái Ẩn. Ngay lần tải tiếp theo, UC-12 không liệt kê hay tính lượt này vào điểm và số lượt.

### Điểm đánh giá dùng chung
- Điểm trung bình là trung bình số sao của các đánh giá đang hiển thị của sản phẩm. Số lượt là số đánh giá đang hiển thị. Đánh giá ẩn không góp vào hai số này và không có trong danh sách công khai.
- Khi thêm, sửa, xóa, ẩn hoặc hiện lại, `review` khóa dòng sản phẩm qua `facade` của `catalog` trước khi tính lại từ các đánh giá đang hiển thị. Qua cùng `facade`, hệ thống lưu điểm vào `product_total_score_review` (`numeric(3,2)`) trong cùng transaction với đánh giá. Không còn lượt nào thì lưu 0.
- [GD-101] Làm tròn `ROUND_HALF_UP` đến 2 chữ số thập phân khi lưu và đến 1 chữ số từ điểm đã lưu khi hiển thị. Với 5, 4, 4 sao, lưu 4,33 và hiện 4,3.
- Thẻ trên trang danh sách lấy điểm từ `catalog:products`. Chỉ sau khi commit mới gửi `DEL catalog:products`. Nếu Redis lỗi, ghi log cảnh báo, vẫn báo thành công và không rollback. Điểm cũ có thể còn đến lần xóa thành công hoặc hết TTL. Trang chi tiết sản phẩm và trang yêu thích đọc trực tiếp từ DB.
- Thẻ chỉ hiện điểm trung bình, không hiện số lượt. Không có đánh giá đang hiển thị thì để trống chỗ điểm sao, không hiện 0.

## Alternative Flows
- **3a. Hiện lại:** Nhân viên chọn Hiện lại cho đánh giá ẩn. Sau kiểm tra ở bước 3, hệ thống đổi sang Hiển thị và tính lại điểm. UC-12 liệt kê và tính lại lượt này ngay lần tải tiếp theo.
- **3b. Trạng thái đã đúng yêu cầu:** giữ nguyên dữ liệu, không ghi lại đánh giá hay điểm.

## Exceptions
- **E1.** Chưa đăng nhập hoặc hết phiên, yêu cầu đăng nhập lại. Admin và Khách hàng không được xem danh sách hoặc đổi trạng thái.
- **E2.** Khách đã xóa đánh giá, báo không tìm thấy.
- **E3.** Nhân viên không có quyền sửa nội dung, sửa số sao hoặc xóa đánh giá. Từ chối cả yêu cầu gửi trực tiếp.
- **Lỗi lưu:** rollback cả đánh giá và điểm, không gửi `DEL`, báo không lưu được.
- **Redis lỗi sau commit:** xử lý theo quy tắc điểm dùng chung.

## Postconditions
- Thành công, dữ liệu đánh giá và điểm đã lưu nhất quán. Lần tải tiếp theo của UC-12 phản ánh trạng thái mới.
- Nếu bị từ chối hoặc rollback, thao tác không thay đổi đánh giá hay điểm.

## Acceptance Criteria

### AC-1: Danh sách portal [GD-106]
Given: có 21 đánh giá gửi ở 21 thời điểm khác nhau, lượt mới nhất đang ẩn
When: Nhân viên xem 2 trang
Then: trang 1 có 20 lượt mới nhất theo thời gian giảm dần, lượt ẩn đứng đầu, trang 2 chỉ có lượt cũ nhất, không có bộ lọc hay ô tìm kiếm

### AC-2: Nội dung từng dòng [GD-106]
Given: Nguyễn Văn An gửi 4 sao và “Vừa” cho A trong đơn D1 lúc 18:30 UTC ngày 24/12/2026
When: Nhân viên xem lượt này trước và sau khi ẩn
Then: dòng ghi A, D1, Nguyễn Văn An, 4 sao, “Vừa”, 01:30 ngày 25/12/2026, trạng thái đổi từ Hiển thị sang Ẩn

### AC-3: Ẩn và hiện lại [GD-101]
Given: A có 3 lượt 5, 4, 4 sao, điểm lưu 4,33
When: Nhân viên ẩn lượt 5 sao rồi hiện lại và khách tải UC-12 sau mỗi thao tác
Then: lần đầu chỉ còn 2 lượt 4 sao, điểm 4,0. Lần sau có đủ 3 lượt, lưu 4,33 và hiện 4,3

### AC-4: Ẩn lượt cuối
Given: B có 1 lượt 2 sao
When: Nhân viên ẩn lượt này thành công
Then: lưu 0, gửi DEL catalog:products sau commit, UC-12 còn 0 lượt và thẻ sau khi làm mới không hiện điểm

### AC-5: Lặp thao tác
Given: A có 1 lượt 3 sao
When: Nhân viên gửi 2 lần Ẩn rồi 2 lần Hiện lại
Then: lần thứ 2 của mỗi cặp không ghi dữ liệu, cuối cùng có đúng 1 lượt và điểm 3,00

### AC-6: Khách vừa xóa
Given: Nhân viên đang xem 1 đánh giá và khách đã xóa hẳn lượt này
When: Nhân viên chọn Ẩn hoặc Hiện lại
Then: báo không tìm thấy, không tạo lại lượt đã xóa và không đổi điểm

### AC-7: Giới hạn vai trò
Given: Admin hoặc Khách hàng đã đăng nhập
When: mỗi vai trò thử xem danh sách, ẩn và hiện lại 1 đánh giá
Then: từ chối cả 6 yêu cầu, không trả dữ liệu đánh giá và không thay đổi trạng thái

### AC-8: Hết phiên
Given: phiên Nhân viên hết hạn
When: Nhân viên gửi yêu cầu ẩn 1 lượt đang hiển thị
Then: yêu cầu đăng nhập lại, lượt đó vẫn hiển thị

### AC-9: Bảo toàn đánh giá
Given: 1 lượt 5 sao có nhận xét “Đẹp”
When: Nhân viên thử sửa thành 2 sao, đổi nhận xét hoặc xóa trực tiếp
Then: không có 3 chức năng này trên trang, từ chối cả 3 yêu cầu và giữ nguyên 1 lượt 5 sao “Đẹp”

### AC-10: Không cache
Given: Nhân viên mở danh sách trước và sau khi khách gửi đánh giá đầu tiên
When: kiểm tra 2 lần tải
Then: cả 2 lần đọc DB trực tiếp và trả `Cache-Control: no-store`, lần sau có 1 dòng

### AC-11: Đổi trạng thái đồng thời
Given: A có 1 và 5 sao hiển thị, 3 sao đang ẩn
When: 2 Nhân viên đồng thời ẩn lượt 1 sao và hiện lại lượt 3 sao
Then: cả 2 thao tác khóa dòng A trước khi tính điểm, còn 2 lượt hiển thị, lưu 4,00

### AC-12: Lỗi lưu
Given: A có 1 lượt 5 sao hiển thị
When: Nhân viên ẩn nhưng ghi điểm thất bại
Then: báo lỗi, lượt vẫn Hiển thị và điểm vẫn 5,00, không gửi DEL

### AC-13: Redis lỗi sau commit
Given: A chỉ có 1 lượt 4 sao đang ẩn
When: Nhân viên hiện lại, commit thành công nhưng DEL catalog:products thất bại
Then: ghi 1 cảnh báo, báo thành công, UC-12 hiện ngay 1 lượt 4,0 sao, không rollback

## Dependencies
- **Related:** [UC-46](UC-46-review-product.md).
- **Downstream UC:** [UC-09](../catalog/UC-09-view-home-page.md) đọc cùng dữ liệu cho khối đánh giá, [UC-12](../catalog/UC-12-view-product-detail.md) hiển thị đánh giá và điểm. [UC-10](../catalog/UC-10-browse-category.md), [UC-11](../catalog/UC-11-search-products.md) và [UC-38](../shopping/UC-38-manage-wishlist.md) dùng điểm trên thẻ.

## Notes
- Module `review` có schema riêng, lưu liên kết với đơn, sản phẩm và khách, số sao, nhận xét, thời điểm gửi UTC và trạng thái hiển thị.

### Quyết định đã chốt
- Nhân viên chỉ xem, ẩn và hiện lại đánh giá trong portal (đã chốt 25/12/2026).
- Chỉ tính đánh giá đang hiển thị. Ghi điểm qua `facade` của `catalog` trong cùng transaction với đánh giá (đã chốt 25/12/2026).

### Giả định [GD]
- [GD-101] Làm tròn ROUND_HALF_UP hai lần, lưu 2 chữ số thập phân rồi hiện 1 chữ số từ điểm đã lưu.
- [GD-106] Portal xếp mới nhất trước, 20 dòng mỗi trang, gồm cả đánh giá ẩn với các trường ở bước 2, không lọc hoặc tìm kiếm.

## History
- v1 (2026-12-25): Đặc tả quản lý đánh giá theo BR-011 và BR-008.

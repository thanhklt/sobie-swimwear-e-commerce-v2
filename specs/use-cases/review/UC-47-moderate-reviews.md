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
2. Khung chính liệt kê sản phẩm. Khi Nhân viên chọn một sản phẩm, khung phụ hiện các đánh giá Hiển thị và Ẩn của sản phẩm đó, mới nhất trước. Mỗi khung có 10 dòng mỗi trang. Nhân viên có thể lọc theo số sao, trạng thái, sản phẩm và ngày gửi. Mỗi dòng gồm sản phẩm, mã đơn, tên khách đầy đủ, số sao, nhận xét dạng văn bản thuần nếu có, thời điểm gửi theo `Asia/Ho_Chi_Minh` và trạng thái Hiển thị hoặc Ẩn.
3. Nhân viên chọn Ẩn cho một đánh giá đang hiển thị. Server kiểm tra đánh giá còn tồn tại và đọc trạng thái hiện tại.
4. Hệ thống chuyển trạng thái sang Ẩn và cập nhật điểm theo quy tắc bên dưới. Không thay đổi số sao hoặc nhận xét.
5. Sau commit, dòng trong portal mang trạng thái Ẩn. Ngay lần tải tiếp theo, UC-12 không liệt kê hay tính lượt này vào điểm và số lượt.

### Điểm đánh giá dùng chung
- Điểm trung bình là trung bình số sao của các đánh giá đang hiển thị của sản phẩm. Số lượt là số đánh giá đang hiển thị. Đánh giá ẩn không góp vào hai số này và không có trong danh sách công khai.
- Khi thêm, ẩn hoặc hiện lại, `review` khóa dòng sản phẩm qua `facade` của `catalog` trước khi tính lại từ các đánh giá đang hiển thị. Qua cùng `facade`, hệ thống lưu điểm vào `product_total_score_review` trong cùng transaction với đánh giá. Không còn lượt nào thì lưu 0.
- Làm tròn điểm trung bình bằng `ROUND_HALF_UP` khi lưu. Lưu và hiện 1 chữ số thập phân. Với 5, 4, 4 sao, lưu và hiện 4,3.
- Thẻ trên trang danh sách lấy điểm từ `catalog:products`. Sau commit, xóa `catalog:products`, key trang ưu đãi (UC-43) và key khối Đánh giá trang chủ (UC-09) khi thêm, ẩn hoặc hiện lại đánh giá. Xóa key lỗi thì thử lại tối đa 3 lần (áp dụng cho mọi key catalog, GD-145). Nếu vẫn lỗi, ghi log cảnh báo, vẫn báo thành công và không rollback. Điểm cũ có thể còn đến lần xóa thành công hoặc hết TTL. Trang chi tiết sản phẩm và trang yêu thích đọc trực tiếp từ DB.
- Thẻ chỉ hiện điểm trung bình, không hiện số lượt. Không có đánh giá đang hiển thị thì để trống chỗ điểm sao, không hiện 0.

## Alternative Flows
- **3a. Hiện lại:** Nhân viên chọn Hiện lại cho đánh giá ẩn. Sau kiểm tra ở bước 3, hệ thống đổi sang Hiển thị và tính lại điểm. UC-12 liệt kê và tính lại lượt này ngay lần tải tiếp theo.
- **3b. Trạng thái đã đúng yêu cầu:** giữ nguyên dữ liệu, không ghi lại đánh giá hay điểm.

## Exceptions
- **E1.** Chưa đăng nhập hoặc hết phiên, yêu cầu đăng nhập lại. Admin và Khách hàng không được xem danh sách hoặc đổi trạng thái.
- **E2.** Đánh giá không tồn tại, báo không tìm thấy.
- **E3.** Nhân viên không có quyền sửa nội dung, sửa số sao hoặc xóa đánh giá. Từ chối cả yêu cầu gửi trực tiếp.
- **Lỗi lưu:** rollback cả đánh giá và điểm, không gửi `DEL`, báo không lưu được.
- **Redis lỗi sau commit:** xử lý theo quy tắc điểm dùng chung.

## Postconditions
- Thành công, dữ liệu đánh giá và điểm đã lưu nhất quán. Lần tải tiếp theo của UC-12 phản ánh trạng thái mới.
- Nếu bị từ chối hoặc rollback, thao tác không thay đổi đánh giá hay điểm.

## Acceptance Criteria

### AC-1: Danh sách portal
Given: có 11 sản phẩm, riêng A có 21 đánh giá gửi ở 21 thời điểm khác nhau, lượt mới nhất đang ẩn
When: Nhân viên duyệt danh sách sản phẩm, chọn A và xem các trang đánh giá
Then: khung chính chia 10 và 1 sản phẩm, khung phụ chỉ có đánh giá của A theo thứ tự mới nhất trước, chia 10, 10 và 1 lượt, lượt ẩn đứng đầu

### AC-2: Nội dung từng dòng
Given: Nguyễn Văn An gửi 4 sao và “Vừa” cho A trong đơn D1 lúc 18:30 UTC ngày 24/12/2026
When: Nhân viên xem lượt này trước và sau khi ẩn
Then: dòng ghi A, D1, Nguyễn Văn An, 4 sao, “Vừa”, 01:30 ngày 25/12/2026, trạng thái đổi từ Hiển thị sang Ẩn

### AC-3: Ẩn và hiện lại
Given: A có 3 lượt 5, 4, 4 sao, điểm lưu 4,3
When: Nhân viên ẩn lượt 5 sao rồi hiện lại và khách tải UC-12 sau mỗi thao tác
Then: lần đầu chỉ còn 2 lượt 4 sao, điểm 4,0. Lần sau có đủ 3 lượt, lưu 4,3 và hiện 4,3

### AC-4: Ẩn lượt cuối
Given: B có 1 lượt 2 sao
When: Nhân viên ẩn lượt này thành công
Then: lưu 0, sau commit gửi DEL catalog:products, xóa key trang ưu đãi và key khối Đánh giá trang chủ, UC-12 còn 0 lượt và thẻ sau khi làm mới không hiện điểm

### AC-5: Lặp thao tác
Given: A có 1 lượt 3 sao
When: Nhân viên gửi 2 lần Ẩn rồi 2 lần Hiện lại
Then: lần thứ 2 của mỗi cặp không ghi dữ liệu, cuối cùng có đúng 1 lượt và điểm 3,0

### AC-6: Đánh giá không tồn tại
Given: không có đánh giá mang mã 99
When: Nhân viên gửi yêu cầu Ẩn hoặc Hiện lại đánh giá 99
Then: báo không tìm thấy, không tạo đánh giá hay đổi điểm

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
Then: cả 2 thao tác khóa dòng A trước khi tính điểm, còn 2 lượt hiển thị, lưu 4,0

### AC-12: Lỗi lưu
Given: A có 1 lượt 5 sao hiển thị
When: Nhân viên ẩn nhưng ghi điểm thất bại
Then: báo lỗi, lượt vẫn Hiển thị và điểm vẫn 5,0, không gửi DEL

### AC-13: Redis lỗi sau commit
Given: A chỉ có 1 lượt 4 sao đang ẩn
When: Nhân viên hiện lại, commit thành công nhưng DEL catalog:products thất bại cả lần đầu và 3 lần thử lại
Then: ghi 1 cảnh báo, báo thành công, UC-12 hiện ngay 1 lượt 4,0 sao, không rollback

### AC-14: Lọc đánh giá
Given: ngày 25/12/2026, A có 1 lượt 5 sao Ẩn, 1 lượt 4 sao Ẩn và 1 lượt 5 sao Hiển thị. A còn 1 lượt 5 sao Ẩn ngày 24/12/2026 và B có 1 lượt 5 sao Ẩn ngày 25/12/2026
When: Nhân viên lọc sản phẩm A, 5 sao, trạng thái Ẩn và ngày gửi 25/12/2026
Then: khung phụ chỉ hiện 1 lượt 5 sao Ẩn của A gửi ngày 25/12/2026

## Dependencies
- **Related:** [UC-46](UC-46-review-product.md).
- **Downstream UC:** [UC-09](../catalog/UC-09-view-home-page.md) đọc cùng dữ liệu cho khối đánh giá, [UC-12](../catalog/UC-12-view-product-detail.md) hiển thị đánh giá và điểm. [UC-10](../catalog/UC-10-browse-category.md), [UC-11](../catalog/UC-11-search-products.md) và [UC-38](../shopping/UC-38-manage-wishlist.md) dùng điểm trên thẻ.

## Notes
- Module `review` có schema riêng, lưu liên kết với đơn, sản phẩm và khách, số sao, nhận xét, thời điểm gửi UTC và trạng thái hiển thị.

### Quyết định đã chốt
- Nhân viên chỉ xem, ẩn và hiện lại đánh giá trong portal (đã chốt 25/12/2026).
- Chỉ tính đánh giá đang hiển thị. Ghi điểm qua `facade` của `catalog` trong cùng transaction với đánh giá (đã chốt 25/12/2026).
- Làm tròn điểm trung bình bằng `ROUND_HALF_UP` khi lưu. Lưu và hiện 1 chữ số thập phân. (GD-101, đã chốt 26/12/2026)
- Khung chính liệt kê sản phẩm, khung phụ hiện đánh giá của sản phẩm đang chọn, mới nhất trước, 10 dòng mỗi trang. Lọc theo số sao, trạng thái, sản phẩm và ngày gửi. (GD-106, đã chốt 26/12/2026)
- Xóa `catalog:products`, key trang ưu đãi và key khối Đánh giá trang chủ khi có đánh giá mới hoặc Nhân viên ẩn, hiện lại đánh giá. (GD-123, đã chốt 26/12/2026)
- Sau commit mới xóa key. Xóa lỗi thì thử lại tối đa 3 lần, vẫn lỗi thì ghi log cảnh báo, không rollback và chờ TTL. (GD-134, đã chốt 26/12/2026)
- Khi xóa key catalog lỗi, thử lại tối đa 3 lần cho mọi key catalog hiện có. (GD-145, đã chốt 26/12/2026)

Không còn giả định chờ duyệt.

## History
- v1 (2026-12-25): Đặc tả quản lý đánh giá theo BR-011 và BR-008.
- v2 (2026-12-26): Chia trang thành hai khung, thêm bộ lọc, cập nhật phân trang, điểm và xóa cache.
- v3 (2026-12-26): Chốt quy tắc thử lại khi xóa key.
- v4 (2026-12-26): xóa thêm key trang ưu đãi vì thẻ sản phẩm ở đó cũng hiện điểm sao.

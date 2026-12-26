# UC-46: Đánh giá sản phẩm

## Metadata
- **ID:** UC-46
- **Module:** review
- **Liên quan tới BR:** BR-011, BR-008 (BR-GIAIDOAN2)
- **Status:** draft
- **Phạm vi:** Giai đoạn 2

## Actor
Khách hàng

## Trigger
Khách bấm "Đánh giá" của một sản phẩm trong chi tiết đơn của mình tại UC-21 [GD-79].

## Preconditions
- Khách đã đăng nhập. Đơn "Giao thành công" và có sản phẩm cần đánh giá.
- Không giới hạn thời gian đánh giá hoặc sửa đánh giá.

## Main Flow
1. UC-21 hiển thị một nút "Đánh giá" cho mỗi sản phẩm trong đơn, kể cả khi mua nhiều size [GD-79]. Nếu khách chưa đánh giá sản phẩm trong đơn này, nút mở form trống. Nếu đã có, nút mở đánh giá đó để sửa hoặc xóa (1b, 1c). Trang trả `Cache-Control: no-store`. UC-12 chỉ để đọc.
2. `review` hỏi `ordering` qua `facade` để kiểm tra đơn thuộc khách, có sản phẩm và đang ở trạng thái "Giao thành công". Sản phẩm đã Ngừng bán vẫn đánh giá được [GD-111].
3. Khách chọn số sao nguyên từ 1 đến 5, có thể nhập nhận xét tối đa 1.000 ký tự, không kèm ảnh. Hệ thống cắt khoảng trắng hai đầu trước khi đếm và coi chuỗi rỗng là không có nhận xét [GD-102].
4. Khách gửi. Server kiểm tra lại phiên, các điều kiện ở bước 2 và dữ liệu ở bước 3, kể cả khi khách gửi trực tiếp không qua giao diện.
5. Hệ thống bảo đảm mỗi cặp đơn và sản phẩm chỉ có một đánh giá, kể cả khi gửi đồng thời. Hệ thống lưu đánh giá ở trạng thái Hiển thị và cập nhật điểm theo quy tắc bên dưới.
6. Sau commit, đánh giá hiện ngay, không chờ duyệt. Nhận xét là văn bản thuần, không chạy HTML. Hệ thống che tên trước khi trả HTML công khai, không gửi họ tên đầy đủ. Giữ từ đầu, thêm chữ cái đầu của từ cuối và dấu chấm. Tên một từ chỉ hiện chữ cái đầu và dấu chấm [GD-105].

### Điểm đánh giá dùng chung
- Điểm trung bình là trung bình số sao của các đánh giá đang hiển thị của sản phẩm. Số lượt là số đánh giá đang hiển thị. Đánh giá ẩn không góp vào hai số này và không có trong danh sách công khai.
- Khi thêm, sửa, xóa, ẩn hoặc hiện lại, `review` khóa dòng sản phẩm qua `facade` của `catalog` trước khi tính lại từ các đánh giá đang hiển thị. Qua cùng `facade`, hệ thống lưu điểm vào `product_total_score_review` (`numeric(3,2)`) trong cùng transaction với đánh giá. Không còn lượt nào thì lưu 0.
- [GD-101] Làm tròn `ROUND_HALF_UP` đến 2 chữ số thập phân khi lưu và đến 1 chữ số từ điểm đã lưu khi hiển thị. Với 5, 4, 4 sao, lưu 4,33 và hiện 4,3.
- Thẻ trên trang danh sách lấy điểm từ `catalog:products`. Chỉ sau khi commit mới gửi `DEL catalog:products`. Nếu Redis lỗi, ghi log cảnh báo, vẫn báo thành công và không rollback. Điểm cũ có thể còn đến lần xóa thành công hoặc hết TTL. Trang chi tiết sản phẩm và trang yêu thích đọc trực tiếp từ DB.
- Thẻ chỉ hiện điểm trung bình, không hiện số lượt. Không có đánh giá đang hiển thị thì để trống chỗ điểm sao, không hiện 0.

## Alternative Flows
- **1a. Mua lại:** khách chọn sản phẩm ở đơn khác đủ điều kiện và thực hiện từ bước 2. Cả hai đánh giá đang hiển thị đều tính điểm.
- **1b. Sửa:** khách mở đánh giá của mình, sửa số sao hoặc nhận xét theo bước 3. Server kiểm tra lại như bước 4 và kiểm tra quyền sở hữu, cập nhật đánh giá hiện có và tính lại điểm. Đánh giá ẩn vẫn ẩn và không làm đổi điểm [GD-103].
- **1c. Xóa:** khách chọn xóa đánh giá của mình, kể cả đánh giá ẩn [GD-103]. Nếu hủy xác nhận, giữ nguyên. Nếu xác nhận, server kiểm tra phiên và quyền sở hữu, xóa hẳn và tính lại điểm. Khách có thể viết lại cho cùng đơn và sản phẩm [GD-104].

## Exceptions
- **E1.** Hết phiên khi mở hoặc gửi thao tác, yêu cầu đăng nhập lại.
- **E2.** Không tìm thấy đơn, đơn thuộc người khác hoặc không chứa sản phẩm, báo không tìm thấy.
- **E3.** Đơn chưa giao thành công, "Giao không thành công" hoặc "Đã hủy", từ chối đánh giá.
- **E4.** Thiếu sao, sao không nguyên hoặc ngoài 1–5, nhận xét sau khi cắt dài hơn 1.000 ký tự hoặc có ảnh, báo lỗi đầu vào.
- **E5.** Gửi trùng, từ chối tạo thêm. Từ chối sửa hoặc xóa đánh giá của người khác.
- **Lỗi lưu:** rollback cả đánh giá và điểm, không gửi `DEL`, báo không lưu được.
- **Redis lỗi sau commit:** xử lý theo quy tắc điểm dùng chung.

## Postconditions
- Thành công, dữ liệu đánh giá và điểm đã lưu nhất quán. Lần tải tiếp theo của UC-12 phản ánh trạng thái mới.
- Nếu bị từ chối hoặc rollback, thao tác không thay đổi đánh giá hay điểm.

## Acceptance Criteria

### AC-1: Một nút mỗi sản phẩm [GD-79]
Given: đơn của khách giao thành công có A size S và M, B size S, chưa đánh giá
When: khách mở chi tiết đơn
Then: có đúng 2 nút Đánh giá, 1 cho A và 1 cho B, không có nút viết ở UC-12
And: sau khi khách đánh giá A 4 sao, đơn vẫn có 2 nút, nút của A mở lại đánh giá 4 sao để sửa hoặc xóa, nút của B mở form trống

### AC-2: Hiện ngay, không giới hạn thời gian
Given: đơn giao thành công 730 ngày trước, A chưa có lượt nào
When: khách gửi 1 sao không nhận xét
Then: UC-12 hiện ngay 1 lượt, 1,0 sao, không có nhận xét và không chờ duyệt

### AC-3: Kiểm tra đơn tại server
Given: khách gửi trực tiếp cho 1 đơn không tồn tại, 1 đơn của người khác hoặc 1 sản phẩm ngoài đơn
When: server kiểm tra lại qua ordering
Then: cả 3 lần báo không tìm thấy, thêm 0 lượt

### AC-4: Sai trạng thái
Given: đơn thuộc khách có A
When: khách gửi 5 sao khi đơn đang giao, Giao không thành công hoặc Đã hủy
Then: từ chối cả 3 trường hợp, không ghi đánh giá hay điểm

### AC-5: Sao bắt buộc và nguyên
Given: đơn hợp lệ chưa đánh giá
When: khách lần lượt bỏ trống, nhập 0, 1,5 và 6 sao
Then: cả 4 lần báo lỗi, không tạo đánh giá

### AC-6: Giới hạn nhận xét [GD-102]
Given: khách chọn 5 sao
When: khách thử 1.001 ký tự không trắng, thử gửi kèm 1 ảnh rồi gửi 1.000 chữ a có thêm khoảng trắng ở hai đầu
Then: 2 lần đầu báo lỗi, lần cuối lưu đúng 1.000 chữ a và 5 sao

### AC-7: Không có nhận xét [GD-102]
Given: đơn đủ điều kiện
When: khách gửi 3 sao và 5 dấu cách
Then: lưu 1 lượt 3 sao không có nhận xét

### AC-8: Bảo vệ tên và nội dung [GD-105]
Given: Nguyễn Văn Tâm và Lan mỗi người gửi 1 nhận xét “<b>Đẹp</b>”
When: người khác xem HTML công khai
Then: chỉ hiện Nguyễn T. và L., không có tên đầy đủ trong HTML, cả 2 nhận xét hiện nguyên văn, không tạo thẻ b

### AC-9: Gửi trùng
Given: A có 2 size trong 1 đơn, chưa có đánh giá
When: khách gửi đồng thời 2 yêu cầu 5 sao rồi gửi lại lần thứ 3
Then: chỉ lưu 1 lượt 5 sao, từ chối 2 yêu cầu trùng

### AC-10: Mua lại và tính điểm đồng thời [GD-101]
Given: A có 1 lượt 5 sao, cùng khách mua lại trong 2 đơn đã giao thành công
When: khách gửi đồng thời 4 sao cho từng đơn mới
Then: cả 2 transaction khóa dòng A trước khi tính lại, có 3 lượt, lưu 4,33 và hiện 4,3

### AC-11: Sửa sau 730 ngày
Given: A có đúng 1 đánh giá 2 sao từ 730 ngày trước
When: chủ đánh giá sửa thành 5 sao và nhận xét “Vừa”
Then: vẫn 1 lượt, hiện “Vừa” và 5,0 sao

### AC-12: Quyền sở hữu
Given: A có 1 đánh giá 4 sao của X
When: Y gửi trực tiếp yêu cầu sửa thành 1 sao rồi xóa đánh giá của X
Then: cả 2 bị từ chối, còn nguyên 1 lượt 4 sao

### AC-13: Sửa khi bị ẩn [GD-103]
Given: A có 1 lượt 5 sao hiển thị và 1 lượt 2 sao bị ẩn
When: chủ lượt ẩn sửa thành 3 sao
Then: lượt 3 sao vẫn ẩn, UC-12 chỉ có 1 lượt và 5,0 sao

### AC-14: Xác nhận xóa
Given: A có đúng 1 lượt 4 sao
When: chủ đánh giá hủy xác nhận rồi chọn xóa và xác nhận
Then: lần đầu còn 1 lượt 4 sao, lần sau còn 0 lượt, lưu 0 và thẻ để trống điểm khi cache được làm mới

### AC-15: Viết lại [GD-103] [GD-104]
Given: đánh giá duy nhất của A đã bị ẩn
When: chủ đánh giá xác nhận xóa rồi gửi lại 3 sao cho cùng đơn và A
Then: bản cũ bị xóa hẳn, 1 lượt mới hiện ngay với điểm 3,0

### AC-16: Hết phiên
Given: phiên hết hạn trước khi gửi
When: khách thử thêm, sửa hoặc xóa 1 đánh giá
Then: yêu cầu đăng nhập lại, 0 thay đổi với đánh giá và điểm

### AC-17: Rollback
Given: A có 1 lượt 4 sao
When: khách sửa thành 2 sao nhưng ghi điểm thất bại
Then: báo lỗi lưu, lượt cũ vẫn 4 sao, điểm vẫn 4,00 và không gửi DEL

### AC-18: Redis lỗi
Given: A chưa có đánh giá
When: gửi 5 sao thành công nhưng DEL catalog:products sau commit bị lỗi
Then: ghi 1 cảnh báo, báo thành công, UC-12 đọc được 1 lượt và 5,0 sao, không rollback

### AC-19: Làm tròn từ điểm đã lưu [GD-101]
Given: A có 7 lượt 4 sao và 1 lượt 5 sao
When: hệ thống tính điểm rồi khách gửi thêm 13 lượt 4 sao từ 13 đơn khác nhau đủ điều kiện
Then: với 8 lượt, trung bình 4,125 được lưu thành 4,13 và hiện 4,1
And: với 21 lượt, trung bình 85/21 được lưu thành 4,05 và hiện 4,1, không làm tròn trực tiếp 85/21 thành 4,0

### AC-20: Sản phẩm đã Ngừng bán [GD-111]
Given: đơn của khách đã giao thành công có A, sau đó A chuyển sang Ngừng bán
When: khách gửi 4 sao cho A
Then: lưu 1 lượt 4 sao và điểm 4,00, trang chi tiết A vẫn trả 404 theo UC-12 E1

## Dependencies
- **Related:** [UC-21](../ordering/UC-21-track-order.md), [UC-47](UC-47-moderate-reviews.md).
- **Downstream UC:** [UC-09](../catalog/UC-09-view-home-page.md) đọc cùng dữ liệu cho khối đánh giá, [UC-12](../catalog/UC-12-view-product-detail.md) hiển thị đánh giá và điểm. [UC-10](../catalog/UC-10-browse-category.md), [UC-11](../catalog/UC-11-search-products.md) và [UC-38](../shopping/UC-38-manage-wishlist.md) dùng điểm trên thẻ.

## Notes
- Module `review` có schema riêng, lưu liên kết với đơn, sản phẩm và khách, số sao, nhận xét, thời điểm gửi UTC và trạng thái hiển thị.

### Quyết định đã chốt
- Mỗi đơn đã giao thành công cho phép một đánh giá trên mỗi sản phẩm, không phân biệt size. Khách sửa và xóa đánh giá của mình (đã chốt 25/12/2026).
- Chỉ tính đánh giá đang hiển thị. Ghi điểm qua `facade` của `catalog` trong cùng transaction với đánh giá (đã chốt 25/12/2026).

### Giả định [GD]
- [GD-79] Khách viết đánh giá từ nút "Đánh giá" của từng sản phẩm trong chi tiết đơn "Giao thành công" (UC-21). UC-12 chỉ để đọc đánh giá.
- [GD-101] Làm tròn ROUND_HALF_UP hai lần, lưu 2 chữ số thập phân rồi hiện 1 chữ số từ điểm đã lưu.
- [GD-102] Cắt khoảng trắng hai đầu trước khi đếm ký tự, coi nhận xét toàn khoảng trắng là không có nhận xét.
- [GD-103] Sửa đánh giá ẩn vẫn giữ trạng thái ẩn và không đổi điểm. Khách vẫn được xóa.
- [GD-104] Xóa hẳn cho phép viết lại trên cùng đơn và sản phẩm. Khách có thể xóa đánh giá bị ẩn rồi viết lại, đánh giá mới hiện ngay.
- [GD-105] Giữ từ đầu của họ tên, thêm chữ cái đầu của từ cuối và dấu chấm. Tên một từ chỉ hiện chữ cái đầu và dấu chấm.
- [GD-111] Khách vẫn đánh giá, sửa và xóa được đánh giá của sản phẩm đã Ngừng bán, vì BR chỉ yêu cầu đơn đã giao thành công.

## History
- v1 (2026-12-25): Đặc tả đánh giá sản phẩm theo BR-011 và BR-008.

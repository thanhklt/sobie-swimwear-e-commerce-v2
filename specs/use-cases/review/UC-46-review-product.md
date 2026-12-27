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
Khách bấm "Đánh giá" của một sản phẩm trong chi tiết đơn của mình tại UC-21.

## Preconditions
- Khách đã đăng nhập. Đơn "Giao thành công" và có sản phẩm khách chưa từng đánh giá.
- Không giới hạn thời gian đánh giá.

## Main Flow
1. Trong chi tiết đơn “Giao thành công”, khách bấm “Đánh giá” để mở form trống. Chỉ sản phẩm khách chưa từng đánh giá mới có nút, mỗi sản phẩm một nút dù mua nhiều size. Khách đã đánh giá sản phẩm ở một đơn thì các đơn khác không còn nút cho sản phẩm đó. Khách không được sửa, xóa hoặc viết lại đánh giá đã tạo, kể cả khi bị ẩn. Trang trả `Cache-Control: no-store`. UC-12 chỉ để đọc.
2. `review` hỏi `ordering` qua `facade` để kiểm tra đơn thuộc khách, có sản phẩm và đang ở trạng thái "Giao thành công". Sản phẩm đã Ngừng bán vẫn đánh giá được.
3. Khách chọn số sao nguyên từ 1 đến 5, có thể nhập nhận xét tối đa 1.000 ký tự, không kèm ảnh. Hệ thống đếm trên nội dung khách gửi, kể cả khoảng trắng đầu và cuối. Trong giới hạn này, chuỗi rỗng hoặc toàn khoảng trắng được coi là không có nhận xét.
4. Khách gửi. Server kiểm tra lại phiên, các điều kiện ở bước 2 và dữ liệu ở bước 3, kể cả khi khách gửi trực tiếp không qua giao diện.
5. Hệ thống bảo đảm mỗi khách chỉ có một đánh giá cho mỗi sản phẩm, kể cả khi mua ở nhiều đơn hoặc gửi đồng thời. Hệ thống lưu đánh giá kèm đơn mà khách đã gửi từ đó, ở trạng thái Hiển thị và cập nhật điểm theo quy tắc bên dưới.
6. Sau commit, đánh giá hiện ngay, không chờ duyệt. Nhận xét là văn bản thuần, không chạy HTML. Với mọi khách, UC-09 và UC-12 chỉ hiện 8 ký tự đầu của `account_key` người đánh giá, ví dụ “3f9a1c7e”. HTML công khai không chứa họ tên hay `account_key` đầy đủ của người đánh giá. Portal UC-47 vẫn hiện họ tên đầy đủ.

### Điểm đánh giá dùng chung
- Điểm trung bình là trung bình số sao của các đánh giá đang hiển thị của sản phẩm. Số lượt là số đánh giá đang hiển thị. Đánh giá ẩn không góp vào hai số này và không có trong danh sách công khai.
- Khi thêm, ẩn hoặc hiện lại, `review` khóa dòng sản phẩm qua `facade` của `catalog` trước khi tính lại từ các đánh giá đang hiển thị. Qua cùng `facade`, hệ thống lưu điểm vào `product_total_score_review` trong cùng transaction với đánh giá. Không còn lượt nào thì lưu 0.
- Làm tròn điểm trung bình bằng `ROUND_HALF_UP` khi lưu. Lưu và hiện 1 chữ số thập phân. Với 5, 4, 4 sao, lưu và hiện 4,3.
- Thẻ trên trang danh sách lấy điểm từ `catalog:products`. Sau commit, xóa `catalog:products`, key trang ưu đãi (UC-43) và key khối Đánh giá trang chủ (UC-09) khi thêm, ẩn hoặc hiện lại đánh giá. Xóa key lỗi thì thử lại tối đa 3 lần (áp dụng cho mọi key catalog, GD-145). Nếu vẫn lỗi, ghi log cảnh báo, vẫn báo thành công và không rollback. Điểm cũ có thể còn đến lần xóa thành công hoặc hết TTL. Trang chi tiết sản phẩm và trang yêu thích đọc trực tiếp từ DB.
- Thẻ chỉ hiện điểm trung bình, không hiện số lượt. Không có đánh giá đang hiển thị thì để trống chỗ điểm sao, không hiện 0.

## Alternative Flows
- **1a. Mua lại:** nếu khách đã đánh giá sản phẩm, kể cả khi đánh giá đang bị ẩn, đơn mua sau không cho đánh giá thêm. Nếu chưa, khách đánh giá được từ bất kỳ đơn nào đã giao thành công có sản phẩm đó.

## Exceptions
- **E1.** Hết phiên khi mở hoặc gửi thao tác, yêu cầu đăng nhập lại.
- **E2.** Không tìm thấy đơn, đơn thuộc người khác hoặc không chứa sản phẩm, báo không tìm thấy.
- **E3.** Đơn chưa giao thành công, "Giao không thành công" hoặc "Đã hủy", từ chối đánh giá.
- **E4.** Thiếu sao, sao không nguyên hoặc ngoài 1–5, nhận xét khách gửi (kể cả khoảng trắng đầu và cuối) dài hơn 1.000 ký tự hoặc có ảnh, báo lỗi đầu vào.
- **E5.** Từ chối gửi thêm đánh giá cho sản phẩm khách đã đánh giá, kể cả từ đơn khác, và mọi yêu cầu sửa hoặc xóa đánh giá từ khách, kể cả yêu cầu trực tiếp.
- **Lỗi lưu:** rollback cả đánh giá và điểm, không gửi `DEL`, báo không lưu được.
- **Redis lỗi sau commit:** xử lý theo quy tắc điểm dùng chung.

## Postconditions
- Thành công, dữ liệu đánh giá và điểm đã lưu nhất quán. Lần tải tiếp theo của UC-12 phản ánh trạng thái mới.
- Nếu bị từ chối hoặc rollback, thao tác không thay đổi đánh giá hay điểm.

## Acceptance Criteria

### AC-1: Một nút mỗi sản phẩm
Given: đơn của khách giao thành công có A size S và M, B size S, chưa đánh giá
When: khách mở chi tiết đơn
Then: có đúng 2 nút Đánh giá, 1 cho A và 1 cho B, không có nút viết ở UC-12
And: sau khi đánh giá A 4 sao, khách không thể sửa, xóa hay viết lại cho A ở đơn này hay đơn khác, vẫn mở được form trống cho B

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

### AC-6: Giới hạn nhận xét
Given: khách chọn 5 sao
When: khách lần lượt gửi 999 chữ a kèm 1 dấu cách mỗi đầu, gửi kèm 1 ảnh rồi gửi 998 chữ a kèm 1 dấu cách mỗi đầu
Then: 2 lần đầu báo lỗi, lần cuối đủ 1.000 ký tự và lưu thành công với 5 sao

### AC-7: Không có nhận xét
Given: đơn đủ điều kiện
When: khách gửi 3 sao và 5 dấu cách
Then: lưu 1 lượt 3 sao không có nhận xét

### AC-8: Bảo vệ tên và nội dung
Given: hai khách có tên một từ và nhiều từ, khóa lần lượt bắt đầu bằng “3f9a1c7e” và “ab123456”, mỗi người gửi 1 nhận xét “<b>Đẹp</b>”
When: người khác xem HTML công khai
Then: chỉ hiện mã 3f9a1c7e và ab123456, HTML không chứa họ tên hay khóa đầy đủ của hai khách, cả 2 nhận xét hiện nguyên văn, không tạo thẻ b

### AC-9: Gửi trùng
Given: A có 2 size trong 1 đơn, chưa có đánh giá
When: khách gửi đồng thời 2 yêu cầu 5 sao rồi gửi lại lần thứ 3
Then: chỉ lưu 1 lượt 5 sao, từ chối 2 yêu cầu trùng

### AC-10: Mua lại không được đánh giá thêm
Given: khách X đã đánh giá A 5 sao, sau đó mua lại A trong đơn D2 đã giao thành công
When: X mở chi tiết D2 rồi gửi trực tiếp 4 sao cho A từ D2
Then: D2 không có nút Đánh giá cho A, yêu cầu bị từ chối, vẫn còn 1 lượt 5 sao

### AC-21: Gửi đồng thời từ hai đơn
Given: khách X có A trong 2 đơn đã giao thành công và chưa đánh giá A
When: X gửi đồng thời 5 sao từ đơn thứ nhất và 4 sao từ đơn thứ hai
Then: chỉ lưu 1 lượt, từ chối yêu cầu còn lại, điểm bằng số sao của lượt đã lưu

### AC-22: Hai khách đánh giá đồng thời
Given: A có 1 lượt 5 sao của X, Y và Z đều có đơn đã giao thành công chứa A
When: Y và Z đồng thời gửi 4 sao
Then: cả 2 transaction khóa dòng A trước khi tính lại, có 3 lượt, lưu 4,3 và hiện 4,3

### AC-11: Không cho sửa hoặc xóa đánh giá đã tạo
Given: A có đúng 1 đánh giá 2 sao từ 730 ngày trước
When: chủ đánh giá gửi trực tiếp yêu cầu sửa thành 5 sao rồi yêu cầu xóa
Then: cả 2 yêu cầu bị từ chối, vẫn còn 1 lượt 2 sao

### AC-12: Quyền sở hữu
Given: A có 1 đánh giá 4 sao của X
When: Y gửi trực tiếp yêu cầu sửa thành 1 sao rồi xóa đánh giá của X
Then: cả 2 bị từ chối, còn nguyên 1 lượt 4 sao

### AC-13: Đã bỏ vì khách không được sửa đánh giá ẩn.

### AC-14: Đã bỏ vì khách không có thao tác xóa đánh giá.

### AC-15: Không được viết lại khi bị ẩn
Given: đánh giá duy nhất của A đã bị ẩn
When: chủ đánh giá gửi lại 3 sao cho A từ cùng đơn rồi từ đơn khác đã giao thành công
Then: từ chối cả 2 lần, vẫn chỉ có 1 lượt ẩn, điểm lưu là 0

### AC-16: Hết phiên
Given: phiên hết hạn trước khi gửi
When: khách gửi 1 đánh giá
Then: yêu cầu đăng nhập lại, 0 thay đổi với đánh giá và điểm

### AC-17: Rollback
Given: A có 1 lượt 4 sao
When: khách khác đủ điều kiện gửi thêm 2 sao nhưng ghi điểm thất bại
Then: báo lỗi lưu, lượt cũ vẫn 4 sao, điểm vẫn 4,0 và không gửi DEL

### AC-18: Redis lỗi
Given: A chưa có đánh giá
When: gửi 5 sao thành công nhưng DEL catalog:products sau commit bị lỗi cả lần đầu và 3 lần thử lại
Then: ghi 1 cảnh báo, báo thành công, UC-12 đọc được 1 lượt và 5,0 sao, không rollback

### AC-19: Làm tròn một lần khi lưu
Given: A có 19 lượt 4 sao và 1 lượt 5 sao của 20 khách
When: hệ thống tính điểm rồi khách thứ 21 đủ điều kiện gửi thêm 1 lượt 4 sao
Then: với 20 lượt, trung bình 4,05 được lưu và hiện là 4,1
And: với 21 lượt, trung bình 85/21 được lưu và hiện là 4,0

### AC-20: Sản phẩm đã Ngừng bán
Given: đơn của khách đã giao thành công có A, sau đó A chuyển sang Ngừng bán
When: khách gửi 4 sao cho A
Then: lưu 1 lượt 4 sao và điểm 4,0, trang chi tiết A vẫn trả 404 theo UC-12 E1

## Dependencies
- **Related:** [UC-21](../ordering/UC-21-track-order.md), [UC-47](UC-47-moderate-reviews.md).
- **Downstream UC:** [UC-09](../catalog/UC-09-view-home-page.md) đọc cùng dữ liệu cho khối đánh giá, [UC-12](../catalog/UC-12-view-product-detail.md) hiển thị đánh giá và điểm. [UC-10](../catalog/UC-10-browse-category.md), [UC-11](../catalog/UC-11-search-products.md) và [UC-38](../shopping/UC-38-manage-wishlist.md) dùng điểm trên thẻ.

## Notes
- Module `review` có schema riêng, lưu liên kết với đơn, sản phẩm và khách, số sao, nhận xét, thời điểm gửi UTC và trạng thái hiển thị.

### Quyết định đã chốt
- Mỗi khách chỉ đánh giá một sản phẩm một lần, không phân biệt size hay số đơn đã mua. Đã đánh giá rồi thì đơn mua sau không được đánh giá nữa. Thay quyết định mỗi đơn một đánh giá ngày 25/12/2026. (GD-154, đã chốt 26/12/2026)
- Bảng `review.review` giữ mã đơn khách gửi đánh giá, chống trùng bằng ràng buộc duy nhất trên cặp khách và sản phẩm. Không lưu người ẩn và lúc ẩn. (GD-155, đã chốt 26/12/2026)
- Chỉ tính đánh giá đang hiển thị. Ghi điểm qua `facade` của `catalog` trong cùng transaction với đánh giá (đã chốt 25/12/2026).
- Khách viết đánh giá từ nút "Đánh giá" của từng sản phẩm trong chi tiết đơn "Giao thành công" (UC-21). UC-12 chỉ để đọc đánh giá. (GD-79, đã chốt 26/12/2026)
- Làm tròn điểm trung bình bằng `ROUND_HALF_UP` khi lưu. Lưu và hiện 1 chữ số thập phân. (GD-101, đã chốt 26/12/2026)
- Đếm tối đa 1.000 ký tự trên nhận xét khách gửi, kể cả khoảng trắng đầu và cuối. Nhận xét toàn khoảng trắng trong giới hạn được coi là không có nhận xét. (GD-102, đã chốt 26/12/2026)
- Khách không được sửa, xóa hay viết lại đánh giá, kể cả khi bị ẩn. Quyết định này thay GD-63, GD-103 hết áp dụng. (GD-104, đã chốt 26/12/2026)
- GD-105 đã được thay bởi GD-148.
- Với mọi khách, UC-09 và UC-12 chỉ hiện 8 ký tự đầu của `account_key` người đánh giá, ví dụ “3f9a1c7e”. HTML công khai không chứa họ tên hay `account_key` đầy đủ của người đánh giá. Portal UC-47 vẫn hiện họ tên đầy đủ. Thay GD-105 và GD-67. (GD-148, đã chốt 26/12/2026)
- Khách vẫn được đánh giá sản phẩm đã Ngừng bán. (GD-111, đã chốt 26/12/2026)
- Xóa `catalog:products`, key trang ưu đãi và key khối Đánh giá trang chủ khi có đánh giá mới hoặc Nhân viên ẩn, hiện lại đánh giá. (GD-123, đã chốt 26/12/2026)
- Sau commit mới xóa key. Xóa lỗi thì thử lại tối đa 3 lần, vẫn lỗi thì ghi log cảnh báo, không rollback và chờ TTL. (GD-134, đã chốt 26/12/2026)
- Khi xóa key catalog lỗi, thử lại tối đa 3 lần cho mọi key catalog hiện có. (GD-145, đã chốt 26/12/2026)

Không còn giả định chờ duyệt.

## History
- v1 (2026-12-25): Đặc tả đánh giá sản phẩm theo BR-011 và BR-008.
- v2 (2026-12-26): Bỏ quyền sửa, xóa và viết lại. Cập nhật cách đếm ký tự, hiện tên, lưu điểm và xóa cache.
- v3 (2026-12-26): Cập nhật cách hiện người đánh giá công khai, chốt quy tắc thử lại khi xóa key.
- v4 (2026-12-26): xóa thêm key trang ưu đãi vì thẻ sản phẩm ở đó cũng hiện điểm sao.
- v5 (2026-12-26): Mỗi khách chỉ đánh giá một sản phẩm một lần, mua lại không được đánh giá thêm (GD-154). Sửa AC-1, AC-10, AC-15, AC-17, AC-19, thêm AC-21 và AC-22.
- v6 (2026-12-27): ghi cấu trúc bảng `review.review` (GD-155).

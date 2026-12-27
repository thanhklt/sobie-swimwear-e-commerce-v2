# UC-21: Theo dõi đơn hàng

## Metadata
- **ID:** UC-21
- **Module:** ordering
- **Liên quan tới BR:** BR-003, BR-006, BR-008, BR-011 (BR-GIAIDOAN2)
- **Status:** draft

## Actor
Khách hàng

## Trigger
Khách mở trang "Đơn hàng của tôi" hoặc bấm "Tra cứu đơn hàng" ở footer.

## Preconditions
- Khách cần đăng nhập để xem đơn hàng. Nếu chưa đăng nhập, áp dụng 0a.

## Main Flow
1. Hệ thống hiển thị danh sách đơn của khách, mới nhất trước, 10 đơn/trang: mã đơn, ngày đặt, tổng thanh toán, phương thức thanh toán, trạng thái đơn, trạng thái thanh toán. Các tab theo thứ tự “Tất cả”, “Chưa xử lý”, “Đã xác nhận”, “Chờ lấy hàng”, “Đang giao”, “Giao thành công”, “Giao không thành công”, “Đã hủy” hiển thị số đơn tương ứng; phân trang giữ tab đang chọn. Số trang thiếu hoặc không hợp lệ về trang 1; số trang vượt giới hạn về trang cuối.
2. Khách chọn một đơn.
3. Hệ thống hiển thị chi tiết: các dòng hàng (tên, size, số lượng, đơn giá), tạm tính, mức giảm, phí vận chuyển, tổng thanh toán, thông tin nhận hàng, trạng thái đơn hiện tại.

## Alternative Flows
- **0a. Chưa đăng nhập:** khi khách bấm "Tra cứu đơn hàng" ở footer hoặc mở thẳng "Đơn hàng của tôi", hệ thống chuyển sang [UC-02](../identity/UC-02-login.md). Sau khi đăng nhập thành công, khách quay về "Đơn hàng của tôi" ở bước 1. Nếu khách mở thẳng chi tiết một đơn thì quay về đơn đó (UC-02 AC-29), vẫn áp dụng E1.
- **3a. Đơn QR:** chỉ hiện mã QR và hạn thanh toán khi đơn "Chưa xử lý", "Chưa thanh toán" và chưa đủ 24 giờ kể từ lúc đặt (UC-20). Trang đang hiện mã QR hỏi trạng thái đơn mỗi 5 giây. Khi UC-25 ghi nhận tiền khớp, trang tự hiện "Đã thanh toán" mà khách không phải tải lại. Khi đơn đã thanh toán, đã hủy hoặc đủ 24 giờ kể từ lúc đặt, trang ẩn mã QR và ngừng tự cập nhật. Từ lúc đủ 24 giờ đến khi UC-24 chạy (tối đa 1 phút), trang ẩn mã QR và báo đơn đã quá hạn thanh toán.
  - Lượt tự hỏi trạng thái thanh toán QR không gia hạn phiên. Hết phiên, trang QR ngừng tự hỏi và mời khách đăng nhập lại. Webhook UC-25 vẫn ghi nhận chuyển khoản khớp và chuyển đơn sang “Đã thanh toán” không phụ thuộc vào phiên đăng nhập. Sau khi đăng nhập lại, khách mở lại đơn để xem trạng thái mới hoặc mã QR nếu đơn còn “Chưa xử lý”, “Chưa thanh toán” và chưa đủ 24 giờ từ lúc đặt.
- **3b. Đơn "Chưa xử lý":** chi tiết hiển thị nút "Hủy đơn" (UC-22).
- **3c. Đơn "Giao thành công":** chi tiết hiển thị liên kết xem hóa đơn (UC-27). Mỗi sản phẩm khách chưa từng đánh giá có một nút "Đánh giá", kể cả khi khách mua nhiều size. Sản phẩm khách đã đánh giá, ở đơn này hay đơn khác, không có nút (GD-154). Nút dẫn sang [UC-46](../review/UC-46-review-product.md) để viết đánh giá, kể cả khi sản phẩm đã ngừng bán. Khách không được sửa hoặc xóa đánh giá đã tạo. Đơn ở trạng thái khác không có nút này.
- **3d. Đơn giao không thành công:** tiến trình đánh dấu các bước đã qua và hiển thị bước cuối “Giao không thành công” kèm thời điểm chuyển trạng thái nếu có.
- **1a. Chưa có đơn nào:** hiển thị "Bạn chưa có đơn hàng nào".

## Exceptions
- **E1. Xem đơn của người khác:** khách mở đơn không thuộc tài khoản mình → hệ thống từ chối, báo không tìm thấy đơn.
- **E2. Không tải được ảnh QR:** giữ nguyên đơn, hiện số tài khoản, số tiền và nội dung chuyển khoản dạng chữ (UC-20).

## Postconditions
- Việc xem đơn không thay đổi dữ liệu đơn hàng. Lượt tự hỏi trạng thái thanh toán QR không gia hạn phiên.
- UC-25 vẫn cập nhật thanh toán khi phiên đã hết hạn.

## Acceptance Criteria

### AC-1: Danh sách đơn của khách
Given: khách A có 3 đơn, khách B có 2 đơn
When: khách A mở "Đơn hàng của tôi"
Then: chỉ thấy 3 đơn của mình, đơn mới nhất ở đầu

### AC-2: Chi tiết đơn
Given: đơn của khách có 2 dòng hàng, mức giảm 50.000đ, phí vận chuyển mặc định 12.000đ
When: khách mở chi tiết đơn
Then: thấy đủ 2 dòng hàng, tạm tính, mức giảm, phí vận chuyển, tổng thanh toán và trạng thái đơn

### AC-3: Trạng thái cập nhật khi giao hàng
Given: đơn đang "Đã xác nhận"
When: Nhân viên bàn giao đơn cho vận chuyển (UC-40), sau đó Trang giả lập vận chuyển lần lượt bấm "Đã nhận hàng" và "Đã giao" (UC-36)
Then: khách mở lại chi tiết đơn sau mỗi bước lần lượt thấy trạng thái "Chờ lấy hàng", "Đang giao" rồi "Giao thành công"

### AC-4: Không xem được đơn của người khác
Given: đơn 4HZP8W1N thuộc khách B
When: khách A mở chi tiết 4HZP8W1N
Then: hệ thống báo không tìm thấy đơn

### AC-5: Nút hủy chỉ hiện khi "Chưa xử lý"
Given: đơn ở trạng thái "Đã xác nhận"
When: khách mở chi tiết đơn
Then: không có nút "Hủy đơn"

### AC-6: Tra cứu từ footer khi chưa đăng nhập
Given: khách chưa đăng nhập
When: khách bấm "Tra cứu đơn hàng" ở footer
Then: hệ thống chuyển sang UC-02 và sau khi đăng nhập thành công đưa khách về danh sách đơn của mình

### AC-7: Tra cứu khi đã đăng nhập
Given: khách có phiên còn hạn
When: khách bấm "Tra cứu đơn hàng" ở footer
Then: trang mở ngay danh sách đơn của khách

### AC-8: Cập nhật khi tiền về
Given: đơn QR "Chưa xử lý", "Chưa thanh toán" còn hạn
When: khách mở chi tiết đơn
Then: trang hiện mã QR và hạn thanh toán, hỏi trạng thái mỗi 5 giây
When: UC-25 ghi nhận thanh toán khớp
Then: lần hỏi kế tiếp tự hiện "Đã thanh toán", ẩn QR và ngừng hỏi mà không cần tải lại

### AC-9: Đơn bị hủy khi đang xem QR
Given: chi tiết đơn đang hiện mã QR
When: đơn bị hủy trước hạn
Then: trang ẩn QR, ngừng hỏi trạng thái và không hiện lại QR khi mở lại đơn

### AC-10: Đúng hạn thanh toán
Given: chi tiết đơn chưa thanh toán còn hiện QR sau 23 giờ 59 phút
When: đơn vừa đủ 24 giờ và UC-24 chưa chạy
Then: trang ẩn QR, ngừng hỏi trạng thái và báo quá hạn cho đến khi tự hủy

### AC-11: Phiên khi tự cập nhật
Given: phiên của khách hết hạn lúc 10:30, trang đang hiện QR
When: trang tự hỏi trạng thái lúc 10:29:55 và khách không thao tác thêm
Then: hạn phiên vẫn là 10:30
And: khi phiên hết hạn, trang ngừng tự hỏi và mời khách đăng nhập lại

### AC-12: Đánh giá từng sản phẩm
Given: đơn "Giao thành công" có hai sản phẩm khác nhau
When: khách mở chi tiết đơn
Then: mỗi sản phẩm có nút "Đánh giá" dẫn đến UC-46 cho đúng đơn và sản phẩm

### AC-13: Nhiều size cùng sản phẩm
Given: đơn "Giao thành công" có size M và L của cùng một sản phẩm
When: khách mở chi tiết đơn
Then: sản phẩm chỉ có một nút "Đánh giá"

### AC-14: Đơn chưa giao thành công
Given: đơn ở bất kỳ trạng thái nào khác "Giao thành công"
When: khách mở chi tiết đơn
Then: không có nút "Đánh giá"

### AC-15: Sản phẩm đã ngừng bán
Given: đơn "Giao thành công" có sản phẩm A đã ngừng bán
When: khách mở chi tiết đơn và chọn "Đánh giá" cho A
Then: khách được viết đánh giá cho A theo UC-46 và không được sửa hoặc xóa sau khi tạo

### AC-16: Chuyển khoản 5 giây trước khi hết phiên
Given: đơn QR 250.000đ đặt lúc 10:00, phiên hết hạn lúc 10:30
When: khách chuyển đúng số tiền và nội dung lúc 10:29:55, UC-25 nhận webhook khớp lúc 10:30:02
Then: lúc 10:30 trang ngừng tự hỏi và mời đăng nhập lại. UC-25 vẫn chuyển đơn sang “Đã thanh toán”
And: đăng nhập lại và mở đơn lúc 10:31, khách thấy “Đã thanh toán”, không còn mã QR

## Dependencies
- **Upstream UC:** UC-02 Đăng nhập, UC-19 Đặt hàng thanh toán COD, UC-20 Đặt hàng thanh toán chuyển khoản QR, UC-24 Tự hủy đơn chuyển khoản quá hạn, UC-25 Tự đối soát chuyển khoản qua webhook SePay, UC-23 Xác nhận đơn hàng, UC-40 Bàn giao đơn cho vận chuyển, UC-36 Cập nhật trạng thái giao hàng
- **Downstream UC:** UC-22 Hủy đơn hàng, UC-27 Xem hóa đơn, [UC-46 Đánh giá sản phẩm](../review/UC-46-review-product.md)
- **External Systems:** `img.vietqr.io` (ảnh VietQR theo UC-20)

## Notes
- Áp dụng constraint cache danh sách (BR-GIAIDOAN1, Constraints chung). Trạng thái đơn hiển thị phải phản ánh cập nhật mới nhất từ trang giả lập.
- Nhân viên xem và xử lý đơn qua UC-23; UC-21 chỉ dành cho Khách hàng xem các đơn thuộc tài khoản của mình.

### Quyết định đã chốt
- "Tra cứu đơn hàng" ở footer mở danh sách đơn của khách, qua đăng nhập nếu cần rồi trở về danh sách (đã chốt 25/12/2026).
- Chỉ hiện lại mã QR khi đơn "Chưa xử lý", "Chưa thanh toán" và chưa đủ 24 giờ từ lúc đặt. Trang tự hiện "Đã thanh toán" khi tiền về và khớp đơn. Khi đã thanh toán, đã hủy hoặc hết hạn, trang ẩn mã QR và ngừng tự cập nhật (đã chốt 25/12/2026).
- Chỉ khách có đơn "Giao thành công" mới được đánh giá sản phẩm trong đơn, mỗi khách một đánh giá cho mỗi sản phẩm dù mua nhiều size hay nhiều đơn (GD-154, đã chốt 26/12/2026).
- Trạng thái đơn: Chưa xử lý → Đã xác nhận → Chờ lấy hàng → Đang giao → Giao thành công | Giao không thành công; Đã hủy (đã chốt 15/11/2026, cập nhật 20/11/2026: thêm "Chờ lấy hàng", bỏ "Bị từ chối").
- Khách vào UC-46 từ nút "Đánh giá" của từng sản phẩm trong chi tiết đơn "Giao thành công". Trang chi tiết sản phẩm chỉ để đọc đánh giá (GD-79, đã chốt 26/12/2026).
- Trang đang hiện mã QR hỏi trạng thái đơn mỗi 5 giây (GD-81, đã chốt 26/12/2026).
- Lượt tự hỏi trạng thái thanh toán QR không gia hạn phiên (GD-82, đã chốt 26/12/2026).
- Trong tối đa 1 phút chờ UC-24 tự hủy, trang ẩn mã QR và báo đơn đã quá hạn thanh toán (GD-84, đã chốt 26/12/2026).
- Sau đăng nhập, khách quay về được cả danh sách đơn và chi tiết đơn (UC-02) (GD-93, đã chốt 26/12/2026).
- Khách không được sửa hoặc xóa đánh giá đã tạo (GD-104, đã chốt 26/12/2026).
- Khách vẫn được đánh giá sản phẩm đã ngừng bán (GD-111, đã chốt 26/12/2026).

- Hết phiên, trang QR ngừng tự hỏi và mời khách đăng nhập lại. Webhook UC-25 vẫn ghi nhận chuyển khoản khớp và chuyển đơn sang “Đã thanh toán” không phụ thuộc vào phiên đăng nhập. Sau khi đăng nhập lại, khách mở lại đơn để xem trạng thái mới hoặc mã QR nếu đơn còn “Chưa xử lý”, “Chưa thanh toán” và chưa đủ 24 giờ từ lúc đặt. (GD-150, đã chốt 26/12/2026)

### Giả định [GD]
Không còn giả định chờ duyệt.

## History
- v1 (2026-11-15): initial
- v2 (2026-11-15): chốt bộ trạng thái đơn
- v3 (2026-11-15): "Đang giao" do Nhân viên bàn giao (UC-40), trang giả lập chỉ cập nhật kết quả giao (UC-36); sửa AC-3
- v4 (2026-11-20): đồng bộ BR-GIAIDOAN1 — thêm trạng thái "Chờ lấy hàng", bỏ "Bị từ chối"; mã đơn ví dụ theo định dạng Crockford Base32
- v5 (2026-11-22): thống nhất phí vận chuyển mặc định 12.000đ khi hiển thị chi tiết đơn.
- v6 (2026-11-22): đồng bộ điều kiện hiển thị QR với UC-20, loại trừ đơn đã hủy.
- v7 (2026-11-30): bỏ thuộc tính màu, biến thể theo size.
- (2026-12-05): theo quyết định dev hiển thị 10 đơn mỗi trang, thông tin thanh toán và tab, bước giao thất bại.
- v8 (2026-12-09): đưa nhánh hiển thị lại VietQR và hạn thanh toán sang giai đoạn 2.
- v9 (2026-12-13): Dev quyết định thống nhất một nhãn cho mỗi trạng thái đơn và tách tab “Đang xử lý” thành “Đã xác nhận” và “Chờ lấy hàng”.
- v10 (2026-12-25): bổ sung tra cứu từ footer, tự cập nhật thanh toán QR, nút đánh giá và AC-6–AC-14.
- v11 (2026-12-26): chốt đích quay lại, theo dõi QR và viết đánh giá từ chi tiết đơn đã giao.
- v12 (2026-12-26): Làm rõ việc ghi nhận chuyển khoản khi hết phiên.
- v13 (2026-12-26): sửa AC-3 theo ba bước bàn giao, nhận hàng và giao hàng của UC-40, UC-36.
- v14 (2026-12-26): nút Đánh giá chỉ hiện với sản phẩm khách chưa từng đánh giá (GD-154).

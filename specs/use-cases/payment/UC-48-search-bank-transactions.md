# UC-48: Tra cứu giao dịch chuyển khoản

## Metadata
- **ID:** UC-48
- **Module:** payment
- **Liên quan tới BR:** BR-006 (BR-GIAIDOAN2)
- **Status:** draft
- **Phạm vi:** Giai đoạn 2

Use case này thuộc phạm vi nghiệm thu giai đoạn 2.

## Actor
Nhân viên

## Trigger
Nhân viên mở trang tra cứu giao dịch chuyển khoản trên portal quản trị.

## Preconditions
- Nhân viên đã đăng nhập portal quản trị.

## Main Flow
1. Hệ thống kiểm tra phiên đăng nhập và vai trò Nhân viên.
2. Hệ thống chọn bộ lọc "Tất cả" và để trống từ khóa. Mỗi lần tra cứu, hệ thống đọc trực tiếp từ DB, không cache kết quả.
3. Hệ thống hiển thị cả giao dịch "Khớp" và "Không khớp" do [UC-25](UC-25-confirm-bank-transfer.md) ghi nhận, mới nhất trước theo thời điểm nhận webhook, 10 giao dịch mỗi trang, bắt đầu từ trang 1.
4. Mỗi dòng hiện mã giao dịch SePay, mã tham chiếu, ngân hàng, số tài khoản nhận, số tiền, nội dung chuyển khoản, thời điểm giao dịch, thời điểm nhận webhook và kết quả "Khớp" hoặc "Không khớp". Nhân viên được xem dữ liệu gốc SePay gửi về (`raw_payload`), không được sửa. Mỗi giao dịch có nút “Dữ liệu gốc”. Phần này mặc định đóng, chỉ khi bấm mới hiện dữ liệu SePay dạng văn bản đã escape, chỉ đọc.
   - Hiện số tiền bằng số nguyên VND, hai thời điểm theo múi giờ `Asia/Ho_Chi_Minh`. Ngân hàng để trống thì hiện "—". Nội dung chuyển khoản hiển thị dạng chữ thuần.
   - Với giao dịch "Khớp", module payment lấy mã đơn qua `facade` của ordering và hiện mã đơn dưới dạng liên kết.
5. Nhân viên xem kết quả. Trang chỉ cho tra cứu, không có thao tác sửa, xóa, gắn giao dịch vào đơn bằng tay, xác nhận thanh toán hay hoàn tiền.

## Alternative Flows
- **2a. Lọc theo kết quả:** Nhân viên chọn "Khớp" hoặc "Không khớp" để chỉ xem giao dịch có kết quả tương ứng. Chọn "Tất cả" để bỏ điều kiện về kết quả.
- **2b. Tìm theo nội dung:** hệ thống bỏ khoảng trắng hai đầu từ khóa, tìm một phần trong nội dung chuyển khoản, không phân biệt hoa thường. Từ khóa trống sau khi bỏ khoảng trắng thì không giới hạn nội dung. Khi có cả hai điều kiện, giao dịch phải thỏa cả từ khóa và bộ lọc.
- **3a. Đổi trang:** giữ từ khóa và bộ lọc khi chuyển trang. Đổi từ khóa hoặc bộ lọc thì về trang 1.
- **3b. Không có kết quả:** nếu chưa có giao dịch hoặc không có giao dịch thỏa điều kiện, hệ thống hiển thị thông báo không có kết quả.
- **4a. Xem đơn:** Nhân viên chọn mã đơn của giao dịch "Khớp" để xem đúng đơn trên màn hình quản lý đơn hàng ([UC-23](../ordering/UC-23-confirm-order.md)). Giao dịch "Không khớp" không có liên kết sang đơn.
- **5a. Khoản tiền không khớp:** Nhân viên tra cứu để đối chiếu khi khách liên hệ. Việc giải quyết khoản tiền, kể cả hoàn tiền, thực hiện ngoài hệ thống.

## Exceptions
- **E1. Không có quyền:** người chưa đăng nhập portal, Khách hàng và Admin không được truy cập danh sách, kể cả khi yêu cầu trực tiếp. Admin chỉ quản lý tài khoản.
- **E2. Tham số không hợp lệ:** bộ lọc sai về "Tất cả", số trang sai về trang 1. Các điều kiện hợp lệ còn lại vẫn được áp dụng.
- **E3. Yêu cầu ghi trực tiếp:** hệ thống từ chối mọi yêu cầu ghi qua chức năng tra cứu, kể cả từ Nhân viên.

## Postconditions
- Dữ liệu giao dịch, liên kết với đơn và trạng thái thanh toán của đơn không thay đổi.

## Acceptance Criteria

### AC-1: Xem mọi giao dịch
Given: UC-25 đã lưu một giao dịch "Khớp" và một giao dịch "Không khớp"
When: Nhân viên mở trang tra cứu lần đầu
Then: bộ lọc là "Tất cả", từ khóa trống và danh sách hiện cả hai giao dịch

### AC-2: Lọc từng loại
Given: danh sách có cả hai loại giao dịch
When: Nhân viên chọn "Khớp"
Then: chỉ hiện giao dịch "Khớp"
When: Nhân viên chọn "Không khớp"
Then: chỉ hiện giao dịch "Không khớp"
When: Nhân viên chọn lại "Tất cả"
Then: danh sách hiện cả hai loại

### AC-3: Tìm một phần nội dung
Given: hai giao dịch có nội dung "MBVCB.123 sobie7k3m9q2x chuyen tien" và "tien ao boi"
When: Nhân viên tìm "  SOBIE7k3 " với bộ lọc "Tất cả"
Then: chỉ hiện giao dịch thứ nhất
When: Nhân viên nhập toàn khoảng trắng
Then: hiện cả hai giao dịch

### AC-4: Kết hợp tìm và lọc
Given: hai giao dịch khác kết quả cùng chứa "ao boi" và một giao dịch "Không khớp" chỉ ghi "chuyen tien"
When: Nhân viên tìm "ao boi" và chọn "Không khớp"
Then: chỉ hiện giao dịch "Không khớp" có nội dung chứa "ao boi"

### AC-5: Phân trang và đổi điều kiện
Given: có 11 giao dịch thỏa từ khóa và bộ lọc, nhận webhook ở 11 thời điểm khác nhau
When: Nhân viên xem trang 1 rồi sang trang 2
Then: trang 1 hiện 10 giao dịch theo thời điểm nhận giảm dần, trang 2 chỉ hiện giao dịch nhận sớm nhất và giữ nguyên hai điều kiện
When: từ trang 2, Nhân viên đổi riêng từ khóa hoặc đổi riêng bộ lọc
Then: mỗi lần đổi đều về trang 1 của kết quả mới

### AC-6: Không có kết quả
Given: chưa có giao dịch hoặc không giao dịch nào thỏa điều kiện tra cứu
When: Nhân viên xem danh sách
Then: trang thông báo không có kết quả và không hiện dòng giao dịch nào

### AC-7: Không có quyền
Given: người dùng chưa đăng nhập portal, là Khách hàng hoặc là Admin
When: người dùng truy cập trực tiếp trang tra cứu
Then: hệ thống từ chối truy cập và không trả dữ liệu giao dịch

### AC-8: Chỉ xem
Given: Nhân viên đang xem cả hai loại giao dịch
When: Nhân viên kiểm tra các thao tác trên trang
Then: không có thao tác sửa, xóa, gắn tay vào đơn, xác nhận thanh toán hay hoàn tiền
When: Nhân viên gửi trực tiếp từng yêu cầu trên qua chức năng tra cứu
Then: từng yêu cầu đều bị từ chối, giao dịch và đơn giữ nguyên, không phát sinh hoàn tiền

### AC-9: Liên kết đến đúng đơn
Given: một giao dịch khớp đơn 7K3M9Q2X và một giao dịch không khớp cũng chứa mã này trong nội dung
When: Nhân viên xem danh sách
Then: chỉ dòng "Khớp" có liên kết mang mã 7K3M9Q2X lấy qua `facade` của ordering
When: Nhân viên chọn liên kết
Then: màn hình quản lý đơn hàng (UC-23) hiện đúng đơn 7K3M9Q2X

### AC-10: Tham số sai
Given: Nhân viên đang tìm "ao boi"
When: yêu cầu có bộ lọc không thuộc ba giá trị cho phép và số trang bằng 0
Then: hệ thống tìm "ao boi" trên "Tất cả" ở trang 1
When: yêu cầu có bộ lọc "Khớp" và số trang không phải số
Then: hệ thống vẫn tìm "ao boi" trong giao dịch "Khớp" ở trang 1

### AC-11: Hiển thị dữ liệu đã lưu
Given: giao dịch 14.000đ có ngân hàng trống, nội dung `<b>ao boi</b>`, thời điểm giao dịch và nhận webhook lần lượt là 17:00 và 17:01 UTC ngày 24/12/2026
When: Nhân viên xem dòng giao dịch
Then: mã giao dịch SePay, mã tham chiếu, số tài khoản nhận và kết quả đối soát đúng như đã lưu, ngân hàng hiện "—", số tiền là 14.000đ, không có phần thập phân
And: thời điểm giao dịch là 00:00 và thời điểm nhận là 00:01 ngày 25/12/2026 theo giờ Việt Nam
And: nội dung hiện nguyên văn `<b>ao boi</b>`, không in đậm

### AC-12: Tra cứu lại sau khi nhận webhook
Given: Nhân viên vừa tra cứu và UC-25 sau đó lưu thêm giao dịch thỏa điều kiện
When: Nhân viên tra cứu lại cùng điều kiện
Then: hệ thống đọc trực tiếp từ DB, kết quả có giao dịch mới và phản hồi có `Cache-Control: no-store`

### AC-13: Xem dữ liệu gốc SePay
Given: giao dịch 14.000đ có `raw_payload` chứa `<b>ao boi</b>`
And: trước khi bấm, phần dữ liệu gốc đang đóng
When: Nhân viên bấm nút “Dữ liệu gốc” của giao dịch này
Then: hệ thống hiện dữ liệu gốc chỉ đọc, đoạn `<b>ao boi</b>` hiện nguyên văn, không in đậm

## Dependencies
- **Upstream UC:** [UC-25 Tự đối soát chuyển khoản qua webhook SePay](UC-25-confirm-bank-transfer.md)
- **Downstream UC:** [UC-23 Xác nhận đơn hàng](../ordering/UC-23-confirm-order.md) (xem đơn trên màn hình quản lý đơn hàng)
- **External Systems:** Không.

## Notes
- Module payment đọc giao dịch từ `payment.bank_transaction`, lấy mã đơn qua `facade` của ordering, không đọc bảng của ordering.
- Theo BR-GIAIDOAN1, danh sách portal đọc trực tiếp từ DB, không cache, trả `Cache-Control: no-store`. Thời gian lưu UTC, hiển thị theo `Asia/Ho_Chi_Minh`. Tiền dùng số nguyên VND.

### Quyết định đã chốt
- Chỉ Nhân viên được tra cứu mọi giao dịch trên portal, lọc theo kết quả đối soát và tìm theo nội dung chuyển khoản (đã chốt 25/12/2026).
- Màn hình chỉ để xem. Khoản tiền không khớp và việc hoàn tiền được giải quyết ngoài hệ thống (đã chốt 25/12/2026).
- Sắp xếp theo thời điểm nhận webhook, mới nhất trước, 10 giao dịch một trang. Đổi từ khóa hoặc bộ lọc thì về trang 1 (GD-88, đã chốt 26/12/2026).
- Hiện mã giao dịch SePay, mã tham chiếu, ngân hàng, số tài khoản nhận, số tiền, nội dung, thời điểm giao dịch, thời điểm nhận và kết quả "Khớp" hoặc "Không khớp". Chỉ giao dịch khớp có thêm mã đơn dẫn sang UC-23. Nhân viên được xem dữ liệu gốc SePay gửi về (`raw_payload`), không được sửa (GD-89, đã chốt 26/12/2026).
- Tìm một phần nội dung, không phân biệt hoa thường, bỏ khoảng trắng hai đầu từ khóa và kết hợp AND với bộ lọc kết quả (GD-90, đã chốt 26/12/2026).

- Mỗi giao dịch có nút “Dữ liệu gốc”. Phần này mặc định đóng, chỉ khi bấm mới hiện dữ liệu SePay dạng văn bản đã escape, chỉ đọc. (GD-151, đã chốt 26/12/2026)

### Giả định [GD]
Không còn giả định chờ duyệt.

## History
- v1 (2026-12-25): tạo use case tra cứu giao dịch chuyển khoản trên portal theo BR-006 của BR-GIAIDOAN2.
- v2 (2026-12-26): chốt phân trang, tìm lọc và liên kết đơn, cho xem dữ liệu gốc SePay và thêm AC-13.
- v3 (2026-12-26): Làm rõ nút “Dữ liệu gốc” của từng giao dịch.

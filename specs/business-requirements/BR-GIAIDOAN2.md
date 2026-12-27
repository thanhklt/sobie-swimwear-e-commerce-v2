# BR-GIAIDOAN2: Yêu cầu nghiệp vụ giai đoạn 2

> Format mỗi BR theo [BR-GIAIDOAN1](BR-GIAIDOAN1.md). Số BR mới đánh tiếp từ BR-007; BR-004 và BR-006 là phần bổ sung cho BR cùng số của giai đoạn 1.
> `[GD]`: giả định của agent, chờ developer quyết định. Các giả định còn chờ duyệt xem [danh mục UC](../use-cases/README.md#còn-chờ-developer). Mã `GD-xx` và `TT-xx` trong Open Questions dùng để tra lại câu hỏi đã gửi developer.
> "Thiết kế" trong tài liệu này là hai ảnh trang chủ developer gửi ngày 24/12/2026: một ảnh giao diện và một ảnh có ghi chú. Khi hai ảnh khác nhau thì theo ghi chú.

## Tổng quan

### Background

Giai đoạn 1 đã có trang chủ với sản phẩm bán chạy, hàng mới, banner bộ sưu tập và voucher. Developer đã thiết kế lại trang chủ theo nhận diện mới (logo người bơi, màu navy và xanh ngọc) và thêm mục bài viết "Góc SOBIE". Dự án chưa có chức năng bài viết.

BR-GIAIDOAN1 cũng hẹn sang giai đoạn 2 bốn hạng mục. Thanh toán chuyển khoản QR, quên mật khẩu và đánh giá sản phẩm được làm trong đợt này. Công cụ tính thử ưu đãi cho Nhân viên bị bỏ (đã chốt 25/12/2026).

### Goal

Trang chủ hiển thị đúng thiết kế mới bằng dữ liệu thật của cửa hàng, và Nhân viên tự quản lý được bài viết của Góc SOBIE. Khách trả tiền được bằng chuyển khoản QR, tự lấy lại được mật khẩu và đánh giá được sản phẩm đã mua.

### Success Metrics

- Must_acceptance_test_pass_rate = 100% cho các UC thuộc phạm vi giai đoạn 2 (đo qua bảng kết quả kiểm thử nghiệm thu)

### In Scope

- Nhận diện mới trên storefront: logo, favicon, header, footer, bộ màu.
- Thanh ưu đãi chạy chữ ở đầu trang.
- Trang chủ mới gồm 10 khối theo thứ tự ở BR-008.
- Nút "Lưu mã" sao chép mã voucher.
- Trang ưu đãi theo chiến dịch.
- Sản phẩm hiển thị kèm dưới từng banner bộ sưu tập, không giới hạn số bộ sưu tập.
- Góc SOBIE: Nhân viên tạo, sửa, ẩn, xóa và xếp thứ tự bài viết; khách xem danh sách và chi tiết bài viết.
- Thanh toán chuyển khoản QR: đặt đơn, tự đối soát qua SePay, tự hủy đơn quá hạn (UC-20, UC-24, UC-25), Nhân viên tra cứu giao dịch.
- Quên mật khẩu.
- Khách đánh giá sản phẩm.
- Popup tạo voucher và khuyến mãi theo hóa đơn ghi số tiền giảm.

### Out of Scope

- Chỉnh sửa trên hệ thống các nội dung cố định: banner đầu trang, thông tin giao hàng và chính sách, câu hỏi thường gặp, footer.
- Email marketing và đăng ký nhận ưu đãi qua email, chuyển sang [giai đoạn 3](BR-GIAIDOAN3.md).
- Công cụ tính thử ưu đãi cho Nhân viên.
- Hẹn giờ đăng, bình luận, chia sẻ, phân loại và tìm kiếm bài viết.
- Các mục Out of Scope khác của BR-GIAIDOAN1 giữ nguyên, trừ blog và thanh thông báo chạy.

### Constraints chung

Áp dụng cho mọi BR bên dưới.

- Theo *Constraints chung* của BR-GIAIDOAN1.
- **Quản lý nhánh:** đặc tả và mã nguồn giai đoạn 2 làm trực tiếp trên `main` (developer chốt 26/12/2026, thay quyết định dùng nhánh `feature/giaidoan2` ngày 25/12/2026). Vì vậy đặc tả trên `main` có thể đi trước hệ thống đang chạy. Tiến độ từng UC xem tại [TASKS.md](../../docs/TASKS.md).
- **Giao diện — Kéo ngang:** khối kéo ngang phải dùng được bằng chuột, cảm ứng và bàn phím. Thao tác kéo không được mở nhầm liên kết của thẻ.
- **Giao diện — Chuyển động:** nội dung tự chuyển động phải tạm dừng khi rê chuột hoặc focus vào, và đứng yên khi người dùng bật giảm chuyển động.
- **Giao diện — Điện thoại:** thiết kế chỉ có bản máy tính. Bản điện thoại giữ nguyên thứ tự khối, menu thu vào nút mở.
- **Timeline:** chưa chốt (TT-01).

**Quan hệ với giai đoạn 1**

- Khi hai tài liệu khác nhau, áp dụng BR-GIAIDOAN2.
- Phần không nhắc tới ở đây giữ theo BR-GIAIDOAN1, gồm kiến trúc 3 tầng, chiến lược cache, xác thực, quy tắc giá và khuyến mãi.
- (GD-134, đã chốt 26/12/2026) Trang ưu đãi dùng Redis theo cơ chế cache-aside. GET key, có thì dùng. Nếu thiếu hoặc Redis lỗi, SELECT PostgreSQL, SET kèm TTL rồi trả dữ liệu. Ghi log HIT hoặc MISS kèm tên key. Chỉ xóa key sau khi PostgreSQL commit. Xóa lỗi thì thử lại tối đa 3 lần, vẫn lỗi thì ghi log cảnh báo, không rollback và chờ TTL. Xóa key khi tạo hoặc ngừng chiến dịch hay ưu đãi, đổi thứ tự chiến dịch, đổi thứ tự voucher trang chủ, đặt hoặc hủy đơn làm đổi lượt hay ngân sách và khi sản phẩm liên quan thay đổi. Khi đặt hàng vẫn kiểm tra giá, lượt và ngân sách trong DB. Outbox table và background worker để giai đoạn 3.
- (GD-145, đã chốt 26/12/2026) Key trang ưu đãi, thanh ưu đãi và khối Đánh giá có TTL 5 phút, rút ngắn nếu sắp đến mốc bắt đầu hoặc kết thúc chiến dịch. Các key catalog cũ giữ TTL tối đa 1 giờ. Thử lại tối đa 3 lần khi xóa lỗi áp dụng cho mọi key catalog hiện có.

| Quy tắc giai đoạn 1 | Thay bằng | UC cần cập nhật |
|---|---|---|
| Blog và thanh thông báo chạy ngoài phạm vi | Đưa vào phạm vi | UC-09, UC-13, UC-44, UC-45 |
| Header có hotline, Zalo, "Trang chủ", "Sản phẩm", "Danh mục", "Bảng size", "Giới thiệu" | Menu theo giới tính, Bộ sưu tập, Góc SOBIE | UC-09, UC-10, UC-13 |
| Bốn ô: Đồ bơi nữ, nam, trẻ em, Danh mục | Ba ô theo giới tính | UC-09 |
| Bán chạy tối đa 4 sản phẩm | Tối đa 10, kéo ngang để xem thêm | UC-09 |
| Khối "Khám phá thêm" (8 sản phẩm mới nhất) | Bỏ khỏi trang chủ | UC-09, UC-14 |
| Bộ sưu tập: khung trượt, tối đa 5 | Xếp dọc, không giới hạn, kèm sản phẩm | UC-09, UC-17 |
| Voucher hiển thị mỗi mã một dòng, không giới hạn số mã | Tối đa 3 thẻ, có nút "Lưu mã" | UC-09, UC-30 |
| Trang bán chạy trong tuần tối đa 10 sản phẩm | Tối đa 15 | UC-11 |
| Sau đăng nhập chỉ quay lại trang chủ, trang sản phẩm, yêu thích hoặc checkout | Thêm trang đơn hàng của khách và trang ưu đãi | UC-02, UC-21, UC-43 |
| Trang Chính sách chưa ghi thời hạn đổi trả | 7 ngày, nội dung cố định | UC-13 |
| Checkout chỉ có COD, QR mờ với nhãn "Sắp ra mắt" | Khách chọn được COD hoặc QR | UC-19, UC-20 |
| UC-24 chỉ nói hoàn tồn kho và lượt khuyến mãi, chạy mỗi 5 phút | Hoàn cả ngân sách chiến dịch theo BR-004 chốt 19/12/2026, chạy mỗi 1 phút | UC-24 |
| Khách mở lại chi tiết đơn để thấy "Đã thanh toán" | Trang đơn tự cập nhật | UC-20, UC-21, UC-25 |
| Không có màn hình xem giao dịch không khớp | Nhân viên tra cứu được giao dịch | UC-25, UC-48 |
| Nút "Quên mật khẩu" chưa có hành động | Mở luồng đặt lại mật khẩu | UC-02, UC-42 |
| Chưa có đánh giá sản phẩm | Khách đánh giá sản phẩm đã mua, thẻ sản phẩm và trang chi tiết hiện điểm sao | UC-09, UC-10, UC-11, UC-12, UC-21, UC-38, UC-46, UC-47 |
| Chưa có trang ưu đãi | Trang ưu đãi theo chiến dịch | UC-09, UC-43 |
| Hẹn làm công cụ tính thử ưu đãi ở giai đoạn 2 | Bỏ. Popup tạo ưu đãi ghi số tiền giảm | UC-29, UC-30, UC-31 |

### Danh mục BR

| ID | Tên | Status |
|---|---|---|
| [BR-004](#br-004-khuyến-mãi-bổ-sung) | Khuyến mãi (bổ sung cho BR-004 của giai đoạn 1) | draft |
| [BR-006](#br-006-thanh-toán-chuyển-khoản-qr-bổ-sung) | Thanh toán chuyển khoản QR (bổ sung cho BR-006 của giai đoạn 1) | draft |
| [BR-008](#br-008-trang-chủ-và-nhận-diện-mới) | Trang chủ và nhận diện mới | draft |
| [BR-009](#br-009-góc-sobie) | Góc SOBIE | draft |
| [BR-010](#br-010-quên-mật-khẩu) | Quên mật khẩu | draft |
| [BR-011](#br-011-đánh-giá-sản-phẩm) | Đánh giá sản phẩm | draft |
| [BR-012](#br-012-trang-ưu-đãi) | Trang ưu đãi | draft |

### Open Questions chung

- [ ]  (TT-01) Hạn hoàn thành và các mốc demo của giai đoạn 2 là khi nào?
- [ ]  GD-140 chờ developer duyệt tại [danh mục UC](../use-cases/README.md#còn-chờ-developer).
- [X]  (GD-01) Bốn hạng mục BR-GIAIDOAN1 hẹn sang giai đoạn 2 có làm trong đợt này không? → Làm thanh toán QR, quên mật khẩu và đánh giá sản phẩm. Bỏ công cụ tính thử ưu đãi, xem BR-004 (đã chốt 25/12/2026).
- [X]  (GD-13) Hai ảnh thiết kế khác nhau thì theo ảnh nào? → Theo ghi chú. Khối Bán chạy hiện 5 sản phẩm cùng lúc (đã chốt 25/12/2026).
- [X]  (GD-26) Bản điện thoại làm thế nào khi thiết kế chỉ có bản máy tính? → Giữ thứ tự khối, menu thu vào nút mở (đã chốt 25/12/2026).
- [X]  (GD-27) Khối kéo ngang và thanh chạy dùng được bằng cách nào? → Chuột, cảm ứng và bàn phím; thanh chạy dừng được (đã chốt 25/12/2026).
- [X]  (GD-41) Đo giai đoạn 2 hoàn thành bằng gì? → 100% kiểm thử nghiệm thu đạt (đã chốt 25/12/2026).

---

## BR-004: Khuyến mãi (bổ sung)

### Metadata

- **ID:** BR-004
- **Status:** draft

### Background

Khi tạo khuyến mãi theo sản phẩm, Nhân viên xem được giá sau giảm của từng size. Khi tạo voucher và khuyến mãi theo hóa đơn, popup xác nhận chỉ ghi phần trăm giảm và đơn tối thiểu.

### Goal

Nhân viên biết số tiền khách được giảm trước khi xác nhận tạo ưu đãi, vì ưu đãi đã tạo thì không sửa được.

### Success Metrics

- Must_acceptance_test_pass_rate của nhóm tính năng khuyến mãi (UC-29, UC-30) = 100% (đo qua bảng kết quả kiểm thử nghiệm thu)

### Constraints

- Theo *Constraints chung*.
- Popup xác nhận của voucher và khuyến mãi theo hóa đơn ghi số tiền giảm tính theo đơn tối thiểu, ví dụ "Đơn 500.000đ được giảm 50.000đ".
- Khuyến mãi theo sản phẩm có hiệu lực theo thời gian chiến dịch và có trạng thái "Sắp diễn ra".
- Nhân viên ngừng được cả chiến dịch đã qua ngày kết thúc để gỡ khỏi trang ưu đãi.
- Thứ tự chiến dịch trên trang ưu đãi do Nhân viên kéo thả ở portal. Chiến dịch mới nằm cuối. Chiến dịch bắt đầu, kết thúc hay hết ngân sách không làm đổi vị trí.
- Danh sách sắp xếp gồm mọi chiến dịch chưa ngừng, có thêm nút Lên/Xuống cho bàn phím và cảm ứng, bấm Lưu mới áp dụng. Khi lưu, hệ thống khóa các chiến dịch trong danh sách bằng `SELECT ... FOR UPDATE`, so với thứ tự lúc Nhân viên mở trang rồi mới ghi, tất cả trong một transaction. Nếu thứ tự đã đổi thì không ghi, báo Nhân viên tải lại.
- Tên cột mới là `campaign_display_order_no` trong `promotion.campaign`. Dữ liệu mẫu đánh thứ tự theo mã chiến dịch tăng dần.
- Đơn tối thiểu là 0đ thì ghi ví dụ cho đơn 500.000đ.
- Số tiền làm tròn `ROUND_HALF_UP` như UC-31.
- Không làm công cụ tính thử ưu đãi riêng.

### Open Questions

- [X]  (GD-71) Công cụ tính thử ưu đãi nhận đầu vào gì? → Bỏ công cụ này. Popup tạo voucher và khuyến mãi theo hóa đơn ghi số tiền giảm (đã chốt 25/12/2026).
- [X]  (GD-78) Đơn tối thiểu là 0đ thì popup ghi số tiền nào? → Lấy ví dụ đơn 500.000đ (đã chốt 25/12/2026).

---

## BR-006: Thanh toán chuyển khoản QR (bổ sung)

### Metadata

- **ID:** BR-006
- **Status:** draft

### Background

Quy tắc thanh toán QR đã chốt ở [BR-006 của BR-GIAIDOAN1](BR-GIAIDOAN1.md#br-006-vận-chuyển-mô-phỏng-và-thanh-toán-chuyển-khoản-tự-động) và [UC-20](../use-cases/ordering/UC-20-place-order-qr.md), [UC-24](../use-cases/ordering/UC-24-auto-cancel-overdue-qr-order.md), [UC-25](../use-cases/payment/UC-25-confirm-bank-transfer.md). Mục này chỉ ghi phần bổ sung.

Hiện trạng mã nguồn ngày 25/12/2026:

| Phần | Hiện trạng |
|---|---|
| Đặt đơn QR và hiện mã VietQR | Đã có, đang tắt bằng cờ `QR_PAYMENT_ENABLED` |
| Nhân viên lọc và xác nhận đơn QR đã thanh toán | Đã có |
| Lưu ý hoàn tiền khi hủy đơn QR đã thanh toán (UC-22) | Đã có |
| Nhận webhook SePay và đối soát | Chưa có, bảng `payment.bank_transaction` đã tạo |
| Tự hủy đơn quá hạn | Chưa có |
| Sản phẩm demo giá 2.000đ | Có trong dữ liệu mẫu, mã `SP-0199` (27/12/2026) |

### Goal

Khách trả tiền bằng cách quét mã QR và đơn tự chuyển "Đã thanh toán" mà không ai phải bấm xác nhận.

### Success Metrics

- Must_acceptance_test_pass_rate của nhóm tính năng thanh toán QR (UC-20, UC-24, UC-25, tra cứu giao dịch và các ca QR trong UC-21, UC-22, UC-23, UC-27) = 100% (đo qua bảng kết quả kiểm thử nghiệm thu)

### Constraints

- Theo *Constraints chung*.
- Chỉ mở QR cho khách khi đã xong cả đặt đơn, đối soát và tự hủy. Khách vẫn chọn được COD.
- Trang đơn đang hiện mã QR tự chuyển sang "Đã thanh toán" khi tiền về, khách không phải tải lại. Trang ngừng tự cập nhật khi đơn đã thanh toán, đã hủy hoặc quá hạn.
- Trang hỏi trạng thái mỗi 5 giây, không gia hạn phiên. Hết phiên, trang QR ngừng tự hỏi và mời khách đăng nhập lại. Webhook UC-25 vẫn ghi nhận chuyển khoản khớp và chuyển đơn sang “Đã thanh toán” không phụ thuộc vào phiên đăng nhập. Sau khi đăng nhập lại, khách mở lại đơn để xem trạng thái mới hoặc mã QR nếu đơn còn “Chưa xử lý”, “Chưa thanh toán” và chưa đủ 24 giờ từ lúc đặt.
- Ảnh QR lỗi thì giữ đơn và hiện thông tin chuyển khoản dạng chữ. Quá 24 giờ, trong lúc chờ tự hủy, ẩn QR và báo quá hạn.
- Nhân viên có màn hình tra cứu giao dịch: xem mọi giao dịch, lọc khớp hoặc không khớp và tìm theo nội dung. Màn hình chỉ để xem; hoàn tiền làm ngoài hệ thống.
- Giao dịch mới nhất trước, 10 giao dịch mỗi trang. Tìm một phần nội dung, không phân biệt hoa thường, kết hợp AND với bộ lọc.
- Portal hiện dữ liệu gốc SePay (`raw_payload`), chỉ xem. Chỉ giao dịch khớp có liên kết sang đơn. Mỗi giao dịch có nút “Dữ liệu gốc”. Phần này mặc định đóng, chỉ khi bấm mới hiện dữ liệu SePay dạng văn bản đã escape, chỉ đọc.
- Hệ thống nhận ra mã đơn dù ngân hàng thêm chữ trước, sau hoặc đổi hoa thường. Giao dịch không khớp vẫn báo đã nhận để SePay không gửi lại.
- Tác vụ tự hủy đơn quá hạn chạy mỗi 1 phút. Hàng của đơn quá hạn được trả về kho ở lần chạy kế tiếp.
- Tự hủy đơn quá hạn phải hoàn tồn kho, lượt khuyến mãi và ngân sách chiến dịch, theo BR-004 (chốt 19/12/2026).
- Ảnh mã QR lấy từ dịch vụ `img.vietqr.io`.
- Có công cụ gửi webhook mẫu để dự phòng khi demo, chỉ bật ở môi trường dev.
- Đặt đơn QR xong thì trừ ngay lượt khuyến mãi và xóa các dòng đã đặt khỏi giỏ.
- Khách chỉ xem lại được mã QR khi đơn chưa xử lý, chưa thanh toán và còn trong 24 giờ.
- Nhân viên không xác nhận được đơn QR chưa thanh toán.

### Open Questions

- [ ]  (TT-06) Ngân hàng, số tài khoản và tên chủ tài khoản nhận tiền đã liên kết SePay là gì? API key của SePay điền thẳng vào `.env`, không ghi vào tài liệu.
- [X]  (GD-50) Khi nào mở QR cho khách? → Khi đã xong cả đặt đơn, đối soát và tự hủy. COD vẫn giữ (đã chốt 25/12/2026).
- [X]  (GD-51) Trang đơn chuyển sang "Đã thanh toán" thế nào? → Trang tự cập nhật khi tiền về (đã chốt 25/12/2026).
- [X]  (GD-52) Nhân viên có màn hình xem giao dịch không khớp không? → Có màn hình tra cứu giao dịch, chỉ xem và lọc (đã chốt 25/12/2026).
- [X]  (GD-53) Nhận mã đơn trong nội dung chuyển khoản thế nào? → Tìm mã trong nội dung, chấp nhận chữ thừa và hoa thường. Giao dịch không khớp vẫn báo đã nhận cho SePay (đã chốt 25/12/2026).
- [X]  (GD-54) Tác vụ tự hủy đơn quá hạn chạy bao lâu một lần? → Mỗi 1 phút (đã chốt 25/12/2026).
- [X]  (GD-55) Ảnh mã QR lấy từ đâu? → Dịch vụ `img.vietqr.io` (đã chốt 25/12/2026).
- [X]  (GD-56) Có công cụ gửi webhook mẫu để dự phòng khi demo không? → Có, chỉ bật ở môi trường dev (đã chốt 25/12/2026).
- [X]  (GD-72) Lượt khuyến mãi và giỏ hàng xử lý lúc nào khi đặt đơn QR? → Trừ lượt và xóa các dòng đã đặt khỏi giỏ ngay khi đặt đơn (đã chốt 25/12/2026).
- [X]  (GD-73) Khi nào khách xem lại được mã QR? → Khi đơn chưa xử lý, chưa thanh toán và còn trong 24 giờ (đã chốt 25/12/2026).
- [X]  (GD-74) Nhân viên có xác nhận được đơn QR chưa thanh toán không? → Không (đã chốt 25/12/2026).

---

## BR-008: Trang chủ và nhận diện mới

### Metadata

- **ID:** BR-008
- **Status:** draft

### Background

Trang chủ là nơi khách tiếp cận ưu đãi, sản phẩm và bộ sưu tập. Bố cục cũ chỉ hiển thị banner của bộ sưu tập mà không kèm sản phẩm, và giới hạn 4 sản phẩm bán chạy.

### Goal

Từ trang chủ, khách xem được ưu đãi đang chạy, lấy được mã giảm giá, và đi tới sản phẩm theo giới tính, mức bán chạy hoặc bộ sưu tập.

### Success Metrics

- Must_acceptance_test_pass_rate của nhóm tính năng trang chủ và nhận diện (UC-09 và các UC ở bảng *Quan hệ với giai đoạn 1*) = 100% (đo qua bảng kết quả kiểm thử nghiệm thu)

### Constraints

- Theo *Constraints chung*.

**Thứ tự khối**

| # | Khối | Nguồn dữ liệu | Số lượng |
|---|---|---|---|
| 1 | Banner đầu trang | Cố định | 1 |
| 2 | Thẻ giảm giá | Voucher Nhân viên chọn (UC-30) | 0–3 |
| 3 | Ô theo giới tính | Cố định | 3 |
| 4 | Bán chạy nhất | Xếp hạng của `reporting` | 0–10 |
| 5 | Bộ sưu tập | Bộ sưu tập Nhân viên chọn (UC-17) | 0–không giới hạn |
| 6 | Giao hàng, chính hãng, đổi trả, thanh toán | Cố định | 4 |
| 7 | Đánh giá | Đánh giá của khách (BR-011) | 0–6 |
| 8 | Góc SOBIE | Bài viết (BR-009) | 0–3 |
| 9 | Câu hỏi thường gặp | Cố định | 3 |
| 10 | Footer | Cố định | 1 |

Khối lấy dữ liệu động mà không có dữ liệu thì ẩn cả khối, không để khoảng trống.

**Nhận diện**

- Logo và favicon lấy từ `sobie-metadata/logo.png` và `sobie-metadata/favicon.svg` trên R2.
- Logo hiện có chữ màu navy nên cần thêm bản trắng cho footer nền navy.
- Giao diện các màn hình theo [báo cáo giao diện giai đoạn 2](../../docs/design/giai-doan-2/README.md) (đã duyệt 25/12/2026). Khi ảnh khác BR hoặc UC thì theo BR và UC.
- Bảng màu storefront (đã chốt 25/12/2026):

| Màu | Mã | Dùng cho |
|---|---|---|
| Navy | `#001F44` | Chữ, nút chính, thanh trên cùng, footer |
| Xanh ngọc | `#00BDCD` | Nét sóng, mục đang chọn, điểm nhấn |
| Xanh ngọc nhạt | `#B2F6FA` | Nền thẻ voucher |
| Vàng | `#F8C027` | Sao đánh giá |
| Xám nhạt | `#EEEFF3` | Nền ảnh sản phẩm |

- Bộ màu mới áp dụng cho toàn bộ storefront vì header và footer dùng chung mọi trang. Portal quản trị giữ nguyên (đã chốt 25/12/2026).

**Thanh ưu đãi chạy**

- Chữ tự chạy từ trái qua phải, hiển thị phần trăm giảm và giá trị đơn tối thiểu.
- Thanh hiện các voucher đang có trong khối thẻ giảm giá (tối đa 3) và toàn bộ khuyến mãi theo hóa đơn đang hiệu lực, còn lượt và chiến dịch còn ngân sách. Voucher ghi kèm mã, khuyến mãi theo hóa đơn ghi "tự động áp dụng".
- Không có ưu đãi nào đủ điều kiện thì ẩn thanh.
- Trang chủ và thanh ưu đãi chỉ hiện voucher dùng được, tự ẩn khi hết lượt, hết hạn, bị ngừng hoặc chiến dịch hết ngân sách.
- Thanh ưu đãi lấy cả voucher và khuyến mãi theo hóa đơn qua Redis theo GD-134. Cả Redis và DB lỗi thì ẩn thanh.
- Thanh xuất hiện ở mọi trang storefront.
- "Xem chi tiết" mở trang ưu đãi (BR-012).

**Header**

- Menu chỉ gồm Đồ bơi nữ, Đồ bơi nam, Trẻ em, Bộ sưu tập, Góc SOBIE. Ba mục đầu mở trang sản phẩm lọc theo giới tính.
- Bên phải có tìm kiếm, tài khoản, yêu thích và giỏ hàng. Số lượng trên yêu thích và giỏ hàng giữ như giai đoạn 1.
- Bấm biểu tượng tìm kiếm thì mở ô nhập từ khóa.
- Khung tìm kiếm mở từ biểu tượng trên header. Phía trên là các từ khóa chọn nhanh, mỗi dòng có biểu tượng tìm kiếm. Phía dưới là “Sản phẩm gợi ý”, tối đa 8 sản phẩm có ảnh, tên và giá trên một hàng ngang. Giữ chuột kéo hoặc lướt ngón tay để cuộn trái/phải. Kéo không mở chi tiết.
- Ngừng gõ 1 giây thì hiện tên danh mục và bộ sưu tập khớp chữ đang gõ cùng sản phẩm khớp theo UC-11. Gõ tiếp thì bỏ kết quả cũ. Nếu không có sản phẩm khớp, hiện “Không tìm thấy sản phẩm phù hợp”.
- Ô trống hiện các từ khóa vừa tìm trong `localStorage` và sản phẩm khớp từ khóa gần nhất. Khách chưa từng tìm thì không hiện từ khóa, hiện tối đa 8 sản phẩm bán chạy trong tuần.
- Bấm từ khóa mở kết quả của từ khóa đó. Bấm sản phẩm mở chi tiết. Enter hoặc nút tìm mở trang kết quả kể cả khi ô trống. Tải lỗi thì ẩn phần gợi ý, vẫn tìm được bằng Enter.
- Hiện tối đa 3 từ khóa chọn nhanh. Khi khách gửi tìm kiếm có nội dung, `localStorage` giữ 3 từ khóa gần nhất, đưa từ trùng lên đầu. Nếu không dùng được `localStorage`, coi như khách mới. Khi ô trống mà từ khóa gần nhất không khớp sản phẩm nào, ẩn phần “Sản phẩm gợi ý”, chỉ hiện từ khóa.
- "Bộ sưu tập" mở menu danh sách bộ sưu tập như hiện nay.
- Khách lọc theo danh mục tại trang sản phẩm.
- Nút "Khám phá ngay" trên banner đầu trang mở trang ưu đãi (BR-012).

**Thẻ giảm giá**

- Hiển thị tối đa 3 voucher đang hiệu lực, còn lượt, chiến dịch còn ngân sách và có thứ tự trang chủ. Có nhiều hơn 3 thì lấy 3 voucher có thứ tự nhỏ nhất. Điều kiện chọn giữ theo UC-09 và UC-30.
- "Giảm giá đơn" trong ghi chú là voucher có mã (loại CODE). Khuyến mãi theo hóa đơn (loại ORDER) tự áp dụng nên không có mã để lưu.
- "Lưu mã" sao chép mã vào bộ nhớ tạm, chỉ báo đã sao chép khi thành công. Sao chép thất bại thì không báo gì, mã vẫn hiện trên thẻ. Hệ thống không lưu mã vào tài khoản.
- Khi đơn tối thiểu là 0đ, thẻ, thanh ưu đãi và thông báo áp dụng khuyến mãi lúc đặt hàng vẫn ghi “cho đơn từ 0đ”.
- Khách vãng lai bấm "Lưu mã" được ngay, không bị chuyển trang. Đặt hàng vẫn cần tài khoản như giai đoạn 1.

**Bán chạy nhất**

- Lấy tối đa 10 sản phẩm hợp lệ trong top 15 của `reporting`. Cách xếp hạng 7 ngày, điều kiện hợp lệ và ưu tiên còn hàng giữ theo UC-09.
- Khách giữ chuột kéo trái hoặc phải để xem thêm.
- Màn hình máy tính hiện 5 sản phẩm cùng lúc theo ghi chú. Ảnh giao diện vẽ 6.
- "Xem thêm" mở trang bán chạy trong tuần. Trang "Bán chạy trong tuần" hiện tối đa 15 sản phẩm trên một trang, không phân trang. Các danh sách sản phẩm khác vẫn 12 sản phẩm mỗi trang.

**Bộ sưu tập**

- Hiển thị mọi bộ sưu tập Nhân viên đã chọn, theo thứ tự đã lưu, xếp dọc. Không giới hạn số bộ ở giao diện, máy chủ và database.
- Mỗi bộ gồm banner, nút "Xem bộ sưu tập" và tối đa 4 sản phẩm.
- Bốn sản phẩm được chọn tự động: còn hàng trước, sau đó mới nhất.
- Bộ có ít hơn 4 sản phẩm thì hiện số thực có; bộ chưa có sản phẩm chỉ hiện banner.
- Tên bộ nằm trong ảnh. "Mô tả banner" hiện đè lên ảnh trên trang chủ ở vị trí như giao diện trước, thiếu mô tả thì để trống. Developer sẽ xem thực tế rồi chỉnh sau. Tên bộ vẫn là văn bản thay thế của ảnh.
- Đổi tên bộ sưu tập mà không chọn ảnh mới thì vẫn lưu, giữ ảnh cũ, không nhắc, không chặn.
- Ảnh bộ sưu tập lưu trên R2 tại `sobie-collections/<tên bộ không dấu>/`. Đổi tên bộ không chuyển ảnh cũ. (GD-143, đã chốt 26/12/2026)

**Thẻ sản phẩm**

- Giá, giá khuyến mãi, nhãn "Hết hàng" và ảnh mặc định giữ theo UC-09.
- Giữ nút yêu thích và thêm nhanh vào giỏ trên mọi thẻ. Thiết kế chỉ vẽ nút yêu thích ở khối Bán chạy và không vẽ nút thêm nhanh.
- Thẻ hiện điểm sao trung bình. Sản phẩm chưa có đánh giá thì để trống.

**Đánh giá**

- Hiện tối đa 6 đánh giá thật từ BR-011, mỗi lần 2 đánh giá, kéo ngang để xem tiếp.
- Chỉ lấy đánh giá đang hiển thị từ 4 sao trở lên, sao cao nhất trước. Cùng số sao thì đánh giá có nhận xét đứng trước, sau đó tới đánh giá mới nhất.
- Chưa đủ 6 thì hiện số thực có. Chưa có đánh giá nào thì ẩn khối.
- Khối Đánh giá trang chủ đọc qua Redis theo GD-134. Xóa key khi có đánh giá mới hoặc Nhân viên ẩn hay hiện lại đánh giá. Tải lỗi thì chỉ ẩn khối này.
- Bản demo dùng đánh giá trong dữ liệu mẫu. Không đưa đánh giá mẫu lên hệ thống bán thật.

**Nội dung cố định**

- Ba câu hỏi trên trang chủ: chọn size, bơi luyện tập thường xuyên, chính sách đổi trả. Trang FAQ phải có cùng câu trả lời.
- Thông tin đổi trả trên trang chủ phải khớp với trang Chính sách.
- Thời hạn đổi trả cố định 7 ngày, ghi cứng trong mã nguồn (đã chốt 25/12/2026). Trang Chính sách chưa ghi thời hạn nên cập nhật cùng lúc.
- Mục thanh toán luôn ghi "Nhiều hình thức". Nội dung này chỉ đúng khi đã mở QR, nên QR phải mở trước hoặc cùng lúc với trang chủ mới.

**Footer**

- Gồm giới thiệu ngắn, mạng xã hội, Hỗ trợ khách hàng, Chính sách và ô nhận ưu đãi.
- Giữ các liên kết Giới thiệu, FAQ và Chính sách.
- "Liên hệ với chúng tôi" mở phần liên hệ của trang Giới thiệu, nơi có hotline và Zalo.
- "Tra cứu đơn hàng" mở danh sách đơn của khách, yêu cầu đăng nhập. Khách chưa đăng nhập thì đăng nhập xong được đưa về trang đơn hàng (đã chốt 25/12/2026).
- Sau đăng nhập, khách được quay lại cả danh sách đơn và chi tiết đơn.
- Cột "Hỗ trợ khách hàng" có liên kết Bảng size (đã chốt 25/12/2026).
- Trang đăng nhập portal đang dùng chung footer với storefront và dùng luôn footer mới (đã chốt 25/12/2026).
- Ô nhận ưu đãi chỉ báo "Tính năng sắp ra mắt" khi gửi. Hệ thống không lưu email và không báo đăng ký thành công. Chức năng thật làm ở [giai đoạn 3](BR-GIAIDOAN3.md).

**Tài nguyên cần chuẩn bị**

| Tài nguyên | Hiện trạng (24/12/2026) |
|---|---|
| Logo màu | Có trên R2. Nặng 437 KB và có viền trống lớn, cần cắt và nén |
| Logo trắng | Chưa có |
| Favicon | Có trên R2 |
| Ảnh banner đầu trang, 3 ô giới tính theo thiết kế | Chưa thấy trên R2 |
| Banner bộ sưu tập có sẵn tên bộ, theo khổ ngang mới | Chưa thấy trên R2 |
| Ảnh đại diện mặc định cho bài viết không có ảnh | Có trên R2 tại `default-image.webp` (27/12/2026) |
| Ảnh và nội dung bài viết mẫu | Thiết kế có 3 tiêu đề |
| Nội dung chính sách bảo hành | Chưa có |
| Địa chỉ Facebook và Instagram | Chưa có |

### Open Questions

- [ ]  (TT-02) Điều kiện đổi trả và nội dung chính sách bảo hành là gì?
- [ ]  (TT-03) Địa chỉ Facebook và Instagram là gì?
- [ ]  (TT-04) Developer gửi các ảnh còn thiếu trong bảng *Tài nguyên cần chuẩn bị* khi nào?
- [X]  (TT-05, GD-141) Mã màu cụ thể của bộ nhận diện mới là gì? → Theo bảng màu ở mục *Nhận diện*, đo từ ảnh thiết kế và favicon (đã chốt 25/12/2026).
- [X]  (GD-142) Ba màn hình portal mới (Giao dịch, Đánh giá, Góc SOBIE) đặt ở đâu trong menu? → Nhóm "Bán hàng" (đã chốt 25/12/2026).
- [ ]  (TT-07) Câu trả lời cho câu hỏi "bơi luyện tập thường xuyên" ở FAQ và trang chủ là gì?
- [X]  (GD-02) Có giữ khối "Khám phá thêm" không? → Bỏ khỏi trang chủ (đã chốt 25/12/2026).
- [X]  (GD-03) "Giảm giá đơn" trong ghi chú là loại khuyến mãi nào? → Voucher có mã (CODE) (đã chốt 25/12/2026).
- [X]  (GD-04, GD-46, GD-47) "Lưu mã" hoạt động thế nào và có cần đăng nhập không? → Sao chép mã vào bộ nhớ tạm, khách vãng lai bấm được ngay. Đặt hàng vẫn cần tài khoản (đã chốt 25/12/2026).
- [X]  (GD-48, GD-49) Có danh sách mã đã lưu hoặc màn hình "Mã của tôi" không? → Không, vì hệ thống không lưu mã. Khách nhập tay hoặc dán mã (đã chốt 25/12/2026).
- [X]  (GD-05) Trang chủ hiện những bộ sưu tập nào? → Bộ Nhân viên đã chọn, không giới hạn số bộ (đã chốt 25/12/2026).
- [X]  (GD-06) Ai chọn 4 sản phẩm dưới mỗi banner bộ sưu tập? → Hệ thống tự chọn: còn hàng trước, sau đó mới nhất (đã chốt 25/12/2026).
- [X]  (GD-23) Bộ sưu tập có ít hơn 4 sản phẩm thì sao? → Hiện số thực có, bộ trống chỉ hiện banner (đã chốt 25/12/2026).
- [X]  (GD-24) Tên bộ sưu tập trên banner lấy từ đâu? → Chữ có sẵn trong ảnh tải lên (đã chốt 25/12/2026).
- [X]  (GD-07) Ô nhận ưu đãi qua email ở footer làm gì? → Chức năng thật chuyển sang giai đoạn 3. Giai đoạn 2 vẫn hiện ô nhập và báo "Tính năng sắp ra mắt" (đã chốt 25/12/2026).
- [X]  (GD-14) Ghi chú "FOOTER HARDCODE" nói về phần nào? → Footer cuối trang (đã chốt 25/12/2026).
- [X]  (GD-15) Bộ màu mới áp dụng tới đâu? → Toàn bộ storefront, portal giữ nguyên (đã chốt 25/12/2026).
- [X]  (GD-16) Các mục cũ trên header xử lý thế nào? → Bỏ hotline, Zalo, "Trang chủ", "Sản phẩm", "Danh mục", "Bảng size", "Giới thiệu" (đã chốt 25/12/2026).
- [X]  (GD-17) Bấm biểu tượng tìm kiếm thì sao? → Mở ô nhập từ khóa (đã chốt 25/12/2026).
- [X]  (GD-18) Bấm "Bộ sưu tập" trên header thì sao? → Mở menu danh sách (đã chốt 25/12/2026).
- [X]  (GD-19) Thanh ưu đãi chạy hiện ở đâu? → Mọi trang storefront (đã chốt 25/12/2026).
- [X]  (GD-20) Thanh ưu đãi chạy hiện những ưu đãi nào? → Voucher đang có trên trang chủ (tối đa 3) và toàn bộ khuyến mãi theo hóa đơn đang hiệu lực. Khối thẻ chỉ hiện voucher (đã chốt 25/12/2026).
- [X]  (GD-22) Nút "Khám phá ngay" mở đâu? → Trang ưu đãi (BR-012) (đã chốt 25/12/2026).
- [X]  (GD-25) Thẻ sản phẩm có những nút nào? → Yêu thích và thêm nhanh vào giỏ, trên mọi thẻ (đã chốt 25/12/2026).
- [X]  (GD-42) Trang bán chạy trong tuần hiện bao nhiêu sản phẩm? → Tối đa 15 (đã chốt 25/12/2026).
- [X]  (GD-28, GD-70, GD-75) Khối đánh giá trên trang chủ lấy nội dung từ đâu? → Đánh giá thật từ 4 sao, sao cao nhất trước. Cùng số sao thì ưu tiên đánh giá có nhận xét. Chưa đủ 6 thì hiện số thực có (đã chốt 25/12/2026).
- [X]  (GD-29) Trang FAQ có cần khớp 3 câu hỏi trên trang chủ không? → Có, bổ sung các câu còn thiếu vào FAQ (đã chốt 25/12/2026).
- [X]  (GD-30) Thời hạn đổi trả là bao lâu? → Cố định 7 ngày, ghi cứng trong mã nguồn (đã chốt 25/12/2026).
- [X]  (GD-31) Mục thanh toán trên trang chủ ghi gì? → Luôn ghi "Nhiều hình thức" theo ảnh (đã chốt 25/12/2026).
- [X]  (GD-32) "Liên hệ với chúng tôi" mở đâu? → Phần liên hệ của trang Giới thiệu (đã chốt 25/12/2026).
- [X]  (GD-33, GD-43) "Tra cứu đơn hàng" hoạt động thế nào? → Mở danh sách đơn của khách. Khách chưa đăng nhập thì đăng nhập xong được đưa về trang đơn hàng (đã chốt 25/12/2026).
- [X]  (GD-44) Trang đăng nhập portal dùng footer nào? → Dùng chung footer mới với storefront (đã chốt 25/12/2026).
- [X]  (GD-45) Liên kết Bảng size đặt ở đâu khi header không còn? → Cột "Hỗ trợ khách hàng" của footer mới (đã chốt 25/12/2026).

---

## BR-009: Góc SOBIE

### Metadata

- **ID:** BR-009
- **Status:** draft

### Background

Khách cần hướng dẫn chọn size, chất liệu và cách bảo quản đồ bơi. Các trang thông tin của giai đoạn 1 có nội dung cố định, Nhân viên không tự thêm được bài.

### Goal

Nhân viên tự đăng, sửa, ẩn, xóa và xếp thứ tự bài viết; khách đọc được bài từ trang chủ, header và trang danh sách.

### Success Metrics

- Must_acceptance_test_pass_rate của nhóm tính năng Góc SOBIE = 100% (đo qua bảng kết quả kiểm thử nghiệm thu)

### Constraints

- Theo *Constraints chung*.

**Quyền**

- Chỉ Nhân viên tạo, sửa, ẩn, xóa và xếp thứ tự bài viết, tại portal quản trị. Admin không có quyền này, theo phân quyền giai đoạn 1.
- Mọi người xem được bài đang hiển thị mà không cần đăng nhập.

**Nội dung bài viết**

- Bắt buộc có tiêu đề tối đa 255 ký tự và nội dung. Nhân viên gỡ được ảnh đại diện. Bài không có ảnh đại diện thì dùng ảnh mặc định của bài viết trên R2 (GD-166). Hệ thống lưu thời điểm tạo và cập nhật.
- Nội dung hỗ trợ đề mục, chữ đậm, chữ nghiêng, danh sách, liên kết và ảnh. Máy chủ lọc nội dung trước khi lưu để không chạy được mã lạ trên trang của khách.
- Giữ ảnh ngoài trong nội dung bài nếu địa chỉ dùng HTTP hoặc HTTPS. Loại mọi kiểu địa chỉ ảnh ngoài khác, kể cả `javascript:` và `data:`. Ảnh HTTP có thể không hiện khi trang chạy HTTPS.
- Ảnh tải lên lưu trên R2, theo cùng quy tắc với ảnh sản phẩm: JPEG, PNG hoặc WebP, tối đa 5 MB.
- Địa chỉ bài viết sinh từ tiêu đề, không trùng nhau và đổi theo khi sửa tiêu đề. Địa chỉ cũ trả trang 404.

**Trạng thái**

- Bài viết có 2 trạng thái: Ẩn và Hiển thị. Bài mới tạo ở trạng thái Ẩn, Nhân viên bỏ ẩn thì bài mới hiện trên storefront (đã chốt 25/12/2026).
- Nhân viên ẩn lại bài đang hiển thị bất cứ lúc nào. Khách mở địa chỉ của bài đang ẩn thì nhận trang 404.
- Nhân viên xóa hẳn được bài viết sau khi xác nhận (đã chốt 25/12/2026). Bài đã xóa không khôi phục được.

**Thứ tự hiển thị**

- Nhân viên đổi được thứ tự bài viết.
- Trang chủ và trang danh sách dùng chung một thứ tự. Trang chủ lấy 3 bài đang hiển thị đầu tiên.
- Bài mới tạo đứng cuối thứ tự. Mỗi lần chuyển từ Ẩn sang Hiển thị, bài xuống cuối. Nhân viên tự đưa bài lên nếu muốn hiện ở trang chủ.
- "Xem tất cả bài viết" và mục Góc SOBIE trên header mở trang danh sách. Trang danh sách có phân trang, 12 bài mỗi trang. Bài nổi bật lấy theo thứ tự đã lưu (UC-44).

**Kỹ thuật**

- Bài viết thuộc module mới `content`, có schema riêng. Trang chủ lấy bài viết qua `facade` của module này.
- Lỗi khi tải bài viết không được làm hỏng các khối khác của trang chủ.
- Trang chi tiết bài viết đọc thẳng DB và hiện ngày tạo. Trang danh sách và khối Góc SOBIE trên trang chủ đọc chung một danh sách cache ở Redis, thẻ bài không hiện ngày tạo (developer chốt 26/12/2026). Xóa cache sau khi lưu thành công thay đổi nội dung, trạng thái hoặc thứ tự bài.

### Open Questions

- [X]  (GD-117, GD-118) Portal xếp thứ tự và trang danh sách chia trang thế nào? → Portal hiện mọi bài trên một trang, kéo thả hoặc dùng nút Lên/Xuống rồi Lưu. Trang danh sách có 12 bài mỗi trang (đã chốt 27/12/2026).
- [X]  (GD-164, GD-165) Trang Góc SOBIE theo giao diện nào? → Theo bản thiết kế mới ghi ở UC-44, thay ảnh 12 và 13. Banner không có ba thẻ giới tính (đã chốt 27/12/2026).

- [X]  (GD-08) Bài viết nằm trong module nào? → Module mới `content` (đã chốt 25/12/2026).
- [X]  (GD-09) Nhân viên soạn bài được đến mức nào? → Có đề mục, chữ đậm, chữ nghiêng, danh sách, liên kết và ảnh (đã chốt 25/12/2026).
- [X]  (GD-10, GD-11) Bài viết có những trạng thái nào và Nhân viên làm được gì? → Nhân viên thêm, sửa, ẩn và xóa. Bài mới tạo ở trạng thái Ẩn, bỏ ẩn thì mới hiện trên storefront (đã chốt 25/12/2026).
- [X]  (GD-12) Trang chủ và trang danh sách có dùng chung thứ tự không? → Dùng chung (đã chốt 25/12/2026).
- [X]  (GD-34) Bài viết bắt buộc có những gì? → Tiêu đề và nội dung. Thiếu ảnh đại diện thì dùng ảnh mặc định của Sobie (đã chốt 25/12/2026).
- [X]  (GD-35) Địa chỉ bài viết có đổi khi sửa tiêu đề không? → Có, liên kết cũ không mở được nữa (đã chốt 25/12/2026).
- [X]  (GD-36) Bài mới và bài hiện lại nằm ở đâu trong thứ tự? → Cuối thứ tự (đã chốt 25/12/2026).
- [X]  (GD-37) Trang danh sách có phân trang không? → Có (đã chốt 25/12/2026).
- [X]  (GD-38) Có làm hẹn giờ đăng, bình luận, chia sẻ, phân loại và tìm kiếm bài viết không? → Không, chuyển vào Out of Scope (đã chốt 25/12/2026).
- [X]  (GD-39) Quy tắc ảnh bài viết là gì? → Như ảnh sản phẩm: lưu trên R2, JPEG, PNG hoặc WebP, tối đa 5 MB (đã chốt 25/12/2026).
- [X]  (GD-40) Danh sách bài viết trên trang chủ có cache không? → Có. Khi lỗi hoặc chưa có bài thì chỉ ẩn khối Góc SOBIE (đã chốt 25/12/2026).

---

## BR-010: Quên mật khẩu

### Metadata

- **ID:** BR-010
- **Status:** draft

### Background

Trang đăng nhập storefront có nút "Quên mật khẩu" nhưng chưa có hành động. Admin cũng không đặt lại mật khẩu cho người khác được (UC-07), nên khách quên mật khẩu không vào lại được tài khoản, trừ khi dùng Google.

### Goal

Khách tự đặt lại được mật khẩu khi còn truy cập được email đã đăng ký.

### Success Metrics

- Must_acceptance_test_pass_rate của nhóm tính năng quên mật khẩu = 100% (đo qua bảng kết quả kiểm thử nghiệm thu)

### Constraints

- Theo *Constraints chung*.
- Chỉ Khách hàng dùng được, ở storefront. Portal không có nút này.
- Khách đang đăng nhập mở địa chỉ quên mật khẩu thì về trang chủ.
- Khách nhập email và xác minh bằng mã OTP. Mã có hiệu lực 5 phút, nhập sai tối đa 5 lần và gửi lại được sau 5 phút, theo UC-01.
- Không gửi mã cho email không tồn tại hoặc tài khoản bị khóa. Email Nhân viên và Admin xử lý như email không tồn tại. Dù không gửi mã, màn hình, đồng hồ, giới hạn nhập sai và thông báo lỗi vẫn giống hệt trường hợp gửi mã.
- Gửi email lỗi thì ghi log và hiện thông báo chung.
- Khách có 5 phút để đặt mật khẩu mới sau khi nhập đúng mã. Nếu tài khoản bị khóa trước khi lưu, không lưu mật khẩu mới và báo rõ tài khoản đã bị khóa.
- Tài khoản chỉ dùng Google được tạo mật khẩu Sobie qua luồng này, sau đó đăng nhập được bằng cả hai cách.
- Mật khẩu mới theo quy tắc UC-05. Đặt lại xong thì mọi phiên của tài khoản kết thúc và khách được đưa về trang đăng nhập.

### Open Questions

- [X]  (GD-57) Ai dùng được chức năng này? → Chỉ Khách hàng, ở storefront (đã chốt 25/12/2026).
- [X]  (GD-58) Xác minh bằng cách nào? → Mã OTP qua email theo quy tắc của UC-01 (đã chốt 25/12/2026).
- [X]  (GD-59) Email không có tài khoản hoặc tài khoản bị khóa thì báo gì? → Cùng một thông báo với email hợp lệ (đã chốt 25/12/2026).
- [X]  (GD-60) Tài khoản chỉ dùng Google thì sao? → Được tạo mật khẩu Sobie qua luồng này (đã chốt 25/12/2026).
- [X]  (GD-61) Đặt lại mật khẩu xong thì sao? → Mọi phiên kết thúc và khách đăng nhập lại (đã chốt 25/12/2026).

---

## BR-011: Đánh giá sản phẩm

### Metadata

- **ID:** BR-011
- **Status:** draft

### Background

Khách chưa có cách nào biết người mua trước nhận xét gì về sản phẩm. `catalog.product` đã có cột điểm trung bình `product_total_score_review` nhưng chưa dùng.

### Goal

Khách đã mua đánh giá được sản phẩm, và người xem đọc được các đánh giá đó trước khi mua.

### Success Metrics

- Must_acceptance_test_pass_rate của nhóm tính năng đánh giá sản phẩm = 100% (đo qua bảng kết quả kiểm thử nghiệm thu)

### Constraints

- Theo *Constraints chung*.
- Chỉ khách có đơn "Giao thành công" chứa sản phẩm đó được đánh giá.
- Khách viết đánh giá từ chi tiết đơn đã giao, kể cả khi sản phẩm đã ngừng bán.
- Mỗi khách chỉ đánh giá một sản phẩm một lần, dù mua nhiều size hay nhiều đơn. Đã đánh giá rồi thì đơn mua sau không được đánh giá nữa (GD-154, đã chốt 26/12/2026). Khách không được sửa, xóa hay viết lại đánh giá đã tạo, kể cả khi bị ẩn. Thay GD-63. GD-103 hết áp dụng.
- Bắt buộc chọn 1 đến 5 sao. Nhận xét tùy chọn, không kèm ảnh. Đếm tối đa 1.000 ký tự trên nhận xét khách gửi, kể cả khoảng trắng đầu và cuối.
- Đánh giá hiện ngay sau khi gửi. Nhân viên ẩn và hiện lại được tại portal, không sửa nội dung của khách.
- Trang Đánh giá trên portal có danh sách chính là sản phẩm, danh sách con là đánh giá của sản phẩm đang chọn. Mỗi trang 10 dòng, đánh giá mới nhất trước. Lọc theo số sao, trạng thái, sản phẩm và ngày gửi.
- Trang chi tiết sản phẩm hiện điểm trung bình, số lượt và danh sách đánh giá. Thẻ sản phẩm hiện điểm trung bình.
- Trang sản phẩm hiện sẵn 3 đánh giá mới nhất. Bấm "Xem thêm" mới hiện bộ lọc theo số sao, có nhận xét và danh sách 5 đánh giá mỗi trang.
- Chưa có đánh giá thì trang chi tiết ghi "Chưa có đánh giá nào", không hiện điểm 0.
- Với mọi khách, UC-09 và UC-12 chỉ hiện 8 ký tự đầu của `account_key` người đánh giá, ví dụ “3f9a1c7e”. HTML công khai không chứa họ tên hay `account_key` đầy đủ của người đánh giá. Portal UC-47 vẫn hiện họ tên đầy đủ.
- Điểm trung bình chỉ tính đánh giá đang hiển thị, lưu ở `product_total_score_review` và cập nhật cùng transaction với đánh giá. Điểm trung bình làm tròn theo `ROUND_HALF_UP`, lưu và hiện 1 chữ số thập phân.
- Đánh giá thuộc module mới `review`, có schema riêng. Module này hỏi `ordering` về đơn đã giao và cập nhật điểm qua `facade` của `catalog`.

### Open Questions

- [X]  (GD-62) Ai được đánh giá sản phẩm? → Khách có đơn "Giao thành công" chứa sản phẩm đó (đã chốt 25/12/2026).
- [X]  GD-63 đã được thay bởi GD-104 (26/12/2026). Mỗi khách một đánh giá cho mỗi sản phẩm (GD-154), khách không được sửa, xóa hay viết lại.
- [X]  (GD-64) Một đánh giá gồm những gì? → Bắt buộc 1 đến 5 sao; nhận xét tùy chọn, tối đa 1.000 ký tự, không kèm ảnh (đã chốt 25/12/2026).
- [X]  (GD-65) Khi nào đánh giá hiện lên trang sản phẩm? → Hiện ngay. Nhân viên ẩn và hiện lại được, không sửa nội dung (đã chốt 25/12/2026).
- [X]  (GD-66) Điểm sao hiện ở đâu? → Trang chi tiết và thẻ sản phẩm (đã chốt 25/12/2026).
- [X]  GD-67 và GD-105 đã được thay bởi GD-148 (26/12/2026).
- [X]  (GD-68) Đánh giá bị ẩn có tính vào điểm trung bình không? → Không (đã chốt 25/12/2026).
- [X]  (GD-69) Đánh giá nằm trong module nào? → Module mới `review` (đã chốt 25/12/2026).

---

## BR-012: Trang ưu đãi

### Metadata

- **ID:** BR-012
- **Status:** draft

### Background

Khách chỉ thấy tối đa 3 voucher trên trang chủ và không biết cửa hàng đang có những chiến dịch nào. Khuyến mãi theo hóa đơn tự áp dụng nên khách thường chỉ biết khi đã vào giỏ hàng.

### Goal

Khách xem được mọi ưu đãi công khai của cửa hàng ở một trang.

### Success Metrics

- Must_acceptance_test_pass_rate của nhóm tính năng trang ưu đãi = 100% (đo qua bảng kết quả kiểm thử nghiệm thu)

### Constraints

- Theo *Constraints chung*.
- Mọi người xem được, không cần đăng nhập.
- Trang thuộc module `promotion`, nhóm ưu đãi theo chiến dịch. Chiến dịch xếp theo thứ tự Nhân viên đặt ở UC-28, không tự đổi vị trí. Chiến dịch sắp diễn ra ghi rõ ngày bắt đầu.
- Khách chưa đăng nhập bấm tim trên trang ưu đãi thì đăng nhập xong quay lại trang này.
- Thẻ sản phẩm hết khuyến mãi chỉ hiện giá gốc, không làm mờ, không có nhãn "Đã hết" (27/12/2026). Các dòng về mục "Đã hết" bên dưới áp dụng cho voucher và khuyến mãi theo hóa đơn.
- Trang ưu đãi vẫn hiện mờ ưu đãi hết lượt, hết hạn hoặc thuộc chiến dịch hết ngân sách với nhãn "Đã hết". Chỉ ẩn khi Nhân viên ngừng ưu đãi hoặc chiến dịch. Chỉ công khai voucher có thứ tự trang chủ.
- Mục "Đã hết" và chiến dịch hết hạn giữ nguyên vị trí, chỉ hiện mờ. Mục "Đã hết" không có nút "Lưu mã". Sản phẩm hết khuyến mãi hiện giá gốc. Không hiện chiến dịch không có ưu đãi.
- Hiện hết, không phân trang, giữ thứ tự từng loại theo UC-43. Trang đọc qua Redis theo GD-134. Nếu Redis không có dữ liệu hoặc lỗi và DB cũng lỗi thì hiện trang lỗi chung của hệ thống.
- Mỗi chiến dịch hiện voucher, khuyến mãi theo hóa đơn và sản phẩm được giảm giá.
- Chỉ hiện voucher Nhân viên đã chọn lên trang chủ, không giới hạn 3. Voucher khác không hiện ở đây, để cửa hàng giữ được mã chỉ gửi cho một số khách.
- Voucher có nút "Lưu mã" như trên trang chủ, áp dụng cùng quy tắc sao chép. Mục "Đã hết" không có nút này. Khuyến mãi theo hóa đơn ghi "Tự động áp dụng". Đơn tối thiểu 0đ vẫn ghi "cho đơn từ 0đ".
- Voucher của chiến dịch sắp diễn ra vẫn hiện mã. Khách nhập mã trước ngày bắt đầu thì hệ thống báo mã chưa có hiệu lực, theo UC-31.
- Sản phẩm của chiến dịch sắp diễn ra hiện giá gốc và ghi mức giảm cùng ngày bắt đầu, ví dụ "Giảm 10% từ 01/01".
- Nhân viên luôn duy trì ít nhất một chiến dịch đang chạy. Hệ thống không tạo chiến dịch mặc định; khi không có chiến dịch nào, trang báo "Hiện chưa có ưu đãi".

### Open Questions

- [X]  (GD-21) Nút "Xem chi tiết" trên thanh ưu đãi chạy mở đâu? → Trang ưu đãi riêng, nhóm theo chiến dịch kể cả chiến dịch hết hạn chưa ngừng. Voucher không chọn lên trang chủ thì không hiện (đã chốt 26/12/2026).
- [X]  (GD-76) Sản phẩm của chiến dịch sắp diễn ra hiện thế nào? → Giá gốc kèm ngày bắt đầu giảm (đã chốt 25/12/2026).
- [X]  (GD-77) Trang ưu đãi xử lý thế nào khi không có chiến dịch? → Nhân viên luôn duy trì ít nhất một chiến dịch đang chạy, hệ thống không tạo chiến dịch mặc định (đã chốt 25/12/2026).

---

## History

- v1 (2026-12-24): bản đầu theo thiết kế trang chủ mới của developer. Thêm BR-008 và BR-009.
- v2 (2026-12-24): gom mọi giả định vào mục "Giả định chờ duyệt" (GD-01 → GD-41), tách từng quyết định, bổ sung giả định trước đó chưa gắn tag. Thay các mục Open Questions.
- v3 (2026-12-25): developer chốt GD-01, GD-04, GD-10, GD-11, GD-15, GD-19, GD-30 và GD-42 đến GD-45. Đưa thanh toán QR, quên mật khẩu, đánh giá sản phẩm và công cụ tính thử ưu đãi vào phạm vi: bổ sung BR-006, thêm BR-010, BR-011, BR-012. Thêm giả định GD-46 đến GD-74, thông tin cần cung cấp TT-05 và TT-06. Đổi tên tài liệu. Ghi quy tắc nhánh `feature/giaidoan2`.
- v4 (2026-12-25): developer duyệt lần lượt toàn bộ giả định còn lại, thêm GD-75 đến GD-78. Bỏ tag `[GD]` và viết các BR theo quyết định. "Lưu mã" chỉ sao chép mã và không cần đăng nhập, thay cách hiểu GD-04 ở v3. Bỏ công cụ tính thử ưu đãi; BR-012 đổi thành Trang ưu đãi; thêm BR-004 bổ sung. Khối đánh giá trang chủ lấy đánh giá thật. Chuyển đăng ký nhận ưu đãi qua email sang BR-GIAIDOAN3.
- v5 (2026-12-25): sửa format theo BR-GIAIDOAN1, không đổi yêu cầu. Chuyển bảng quyết định và thông tin cần cung cấp vào Open Questions của từng BR, chuyển "Quan hệ với giai đoạn 1" vào Constraints chung, xếp BR theo số.
- v6 (2026-12-25): thay "UC mới" bằng mã UC-42 đến UC-48, bổ sung UC bị ảnh hưởng (UC-14, UC-21, UC-38) vào bảng *Quan hệ với giai đoạn 1*. Thêm TT-07 và câu hỏi về các giả định GD-79 trở đi. Không đổi yêu cầu.
- v7 (2026-12-25): developer duyệt giao diện giai đoạn 2. Thêm bảng màu storefront (TT-05), vị trí ba mục mới trong menu portal và liên kết báo cáo giao diện.
- v8 (2026-12-26): cập nhật cache, khuyến mãi, QR, giao dịch, trang chủ, Góc SOBIE, quên mật khẩu, đánh giá và trang ưu đãi theo quyết định của developer.
- v9 (2026-12-26): Cập nhật tìm kiếm, đánh giá, ảnh bài viết, thanh toán QR, dữ liệu SePay và thông báo ưu đãi. Nhân viên sắp thứ tự chiến dịch, chốt TTL 5 phút.
- v10 (2026-12-26): làm giai đoạn 2 trực tiếp trên `main`, chốt danh sách Góc SOBIE đọc Redis, ngày tạo chỉ hiện ở trang bài viết, xóa key khi đổi thứ tự chiến dịch.
- v11 (2026-12-26): mỗi khách chỉ đánh giá một sản phẩm một lần, mua lại không được đánh giá thêm (GD-154).
- v12 (2026-12-27): chốt GD-117, GD-118 và giao diện Góc SOBIE, ảnh mặc định của bài viết, sản phẩm demo QR, thẻ sản phẩm hết khuyến mãi trên trang ưu đãi.

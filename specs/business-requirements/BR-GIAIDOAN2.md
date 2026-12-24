# BR-GIAIDOAN2: Trang chủ mới và Góc SOBIE

> Format mỗi BR theo [BR-GIAIDOAN1](BR-GIAIDOAN1.md). Số BR đánh tiếp từ BR-007.
> `[GD-xx]`: giả định của agent, chờ developer duyệt. Toàn bộ giả định nằm ở mục [Giả định chờ duyệt](#giả-định-chờ-duyệt). Chưa tạo hoặc sửa UC nào cho tới khi mục này được duyệt.
> "Thiết kế" trong tài liệu này là hai ảnh trang chủ developer gửi ngày 24/12/2026: một ảnh giao diện và một ảnh có ghi chú. `[GD-13]` Khi hai ảnh khác nhau thì theo ghi chú.

## Tổng quan

### Background

Giai đoạn 1 đã có trang chủ với sản phẩm bán chạy, hàng mới, banner bộ sưu tập và voucher. Developer đã thiết kế lại trang chủ theo nhận diện mới (logo người bơi, màu navy và xanh ngọc) và thêm mục bài viết "Góc SOBIE". Dự án chưa có chức năng bài viết.

### Goal

Trang chủ hiển thị đúng thiết kế mới bằng dữ liệu thật của cửa hàng, và Nhân viên tự quản lý được bài viết của Góc SOBIE.

### Success Metrics

- `[GD-41]` Must_acceptance_test_pass_rate = 100% cho các UC thuộc BR-008 và BR-009 (đo qua bảng kết quả kiểm thử nghiệm thu)

### In Scope

- Nhận diện mới trên storefront: logo, favicon, header, footer, bộ màu.
- Thanh voucher chạy chữ ở đầu trang.
- Trang chủ mới gồm 10 khối theo thứ tự ở BR-008.
- Nút "Lưu mã" trên thẻ voucher.
- Sản phẩm hiển thị kèm dưới từng banner bộ sưu tập, không giới hạn số bộ sưu tập.
- Góc SOBIE: Nhân viên tạo, sửa và xếp thứ tự bài viết; khách xem danh sách và chi tiết bài viết.

### Out of Scope

- Chức năng khách viết đánh giá sản phẩm. Khối đánh giá trên trang chủ là nội dung cố định.
- Chỉnh sửa trên hệ thống các nội dung cố định: banner đầu trang, thông tin giao hàng và chính sách, đánh giá, câu hỏi thường gặp, footer.
- Email marketing.
- `[GD-38]` Hẹn giờ đăng, bình luận, chia sẻ, phân loại và tìm kiếm bài viết.
- `[GD-01]` Các hạng mục BR-GIAIDOAN1 đã hẹn sang giai đoạn 2 không thuộc đợt này: thanh toán chuyển khoản QR (UC-20, UC-24, UC-25), quên mật khẩu, đánh giá sản phẩm, công cụ tính thử ưu đãi cho Nhân viên.
- Các mục Out of Scope khác của BR-GIAIDOAN1 giữ nguyên, trừ blog và thanh thông báo chạy.

### Quan hệ với giai đoạn 1

- Khi hai tài liệu khác nhau, áp dụng BR-GIAIDOAN2.
- Phần không nhắc tới ở đây giữ theo BR-GIAIDOAN1, gồm kiến trúc 3 tầng, chiến lược cache, xác thực, quy tắc giá và khuyến mãi.

| Quy tắc giai đoạn 1 | Thay bằng | UC cần cập nhật |
|---|---|---|
| Blog và thanh thông báo chạy ngoài phạm vi | Đưa vào phạm vi | UC-09, UC-13, UC mới |
| Header có hotline, Zalo, "Trang chủ", "Sản phẩm", "Danh mục", "Bảng size", "Giới thiệu" | Menu theo giới tính, Bộ sưu tập, Góc SOBIE `[GD-16]` | UC-09, UC-10, UC-13 |
| Bốn ô: Đồ bơi nữ, nam, trẻ em, Danh mục | Ba ô theo giới tính | UC-09 |
| Bán chạy tối đa 4 sản phẩm | Tối đa 10, kéo ngang để xem thêm | UC-09 |
| Khối "Khám phá thêm" (8 sản phẩm mới nhất) | Bỏ khỏi trang chủ `[GD-02]` | UC-09 |
| Bộ sưu tập: khung trượt, tối đa 5 | Xếp dọc, không giới hạn, kèm sản phẩm | UC-09, UC-17 |
| Voucher hiển thị mỗi mã một dòng, không giới hạn số mã | Tối đa 3 thẻ, có nút "Lưu mã" | UC-09, UC-30 |

### Constraints chung

- Theo *Constraints chung* của BR-GIAIDOAN1.
- `[GD-27]` Khối kéo ngang phải dùng được bằng chuột, cảm ứng và bàn phím. Thao tác kéo không được mở nhầm liên kết của thẻ.
- `[GD-27]` Nội dung tự chuyển động phải tạm dừng khi rê chuột hoặc focus vào, và đứng yên khi người dùng bật giảm chuyển động.
- Thiết kế chỉ có bản máy tính. `[GD-26]` Bản điện thoại giữ nguyên thứ tự khối, menu thu vào nút mở.
- **Timeline:** chưa chốt (TT-01).

### Danh mục BR

| ID | Tên | Status |
|---|---|---|
| [BR-008](#br-008-trang-chủ-và-nhận-diện-mới) | Trang chủ và nhận diện mới | draft |
| [BR-009](#br-009-góc-sobie) | Góc SOBIE | draft |

---

## Giả định chờ duyệt

Cách duyệt: trả lời "duyệt hết", hoặc "duyệt hết trừ GD-xx" kèm lựa chọn của bạn. Giả định được duyệt sẽ bỏ tag và ghi thành quyết định đã chốt.

### Nhóm A: phạm vi và dữ liệu

Nhóm này quyết định có những UC nào và database thay đổi ra sao.

| Mã | Giả định | Căn cứ | Phương án khác | Duyệt |
|---|---|---|---|---|
| GD-01 | Thanh toán QR, quên mật khẩu, khách viết đánh giá và công cụ tính thử ưu đãi để đợt sau | Thiết kế chỉ nói về trang chủ, dù BR-GIAIDOAN1 hẹn các mục này sang giai đoạn 2 | Đưa vào đợt này và viết thêm BR | Chờ |
| GD-02 | Bỏ khối "Khám phá thêm" (8 sản phẩm mới nhất) | Không có trong cả hai ảnh | Giữ khối này | Chờ |
| GD-03 | "Giảm giá đơn" là voucher có mã (CODE) | Thẻ có nút "Lưu mã", còn khuyến mãi theo hóa đơn (ORDER) tự áp dụng và không có mã | Dùng ORDER và bỏ nút "Lưu mã" | Chờ |
| GD-04 | "Lưu mã" sao chép mã và hiện thông báo; khách vãng lai dùng được | Dự án chưa có nơi lưu mã theo tài khoản | Lưu vào tài khoản: thêm bảng, màn hình "Mã của tôi" và yêu cầu đăng nhập | Chờ |
| GD-05 | Trang chủ chỉ hiện bộ sưu tập Nhân viên đã chọn | Giữ cách làm của UC-17, chỉ bỏ giới hạn 5 | Tự động hiện mọi bộ sưu tập | Chờ |
| GD-06 | Hệ thống tự chọn 4 sản phẩm dưới mỗi banner: còn hàng trước, sau đó mới nhất | Ảnh vẽ 4 sản phẩm nhưng không nói cách chọn | Nhân viên tự chọn 4 sản phẩm cho từng bộ | Chờ |
| GD-07 | Ô nhận ưu đãi báo "Tính năng sắp ra mắt", không lưu email | Ghi chú nói footer hardcode; email marketing ngoài phạm vi | Lưu danh sách email vào database | Chờ |
| GD-08 | Bài viết nằm trong module mới `content`, có schema riêng | Bài viết không thuộc nghiệp vụ sản phẩm | Đặt trong module `catalog` | Chờ |
| GD-09 | Nội dung bài có đề mục, chữ đậm, chữ nghiêng, danh sách, liên kết và ảnh | Bài hướng dẫn chọn size và giặt đồ bơi cần hình minh họa | Chỉ văn bản thuần | Chờ |
| GD-10 | Bài viết có 2 trạng thái Nháp và Đã đăng; khách chỉ thấy bài Đã đăng | Ghi chú chỉ nói Nhân viên tạo và sửa | Lưu là hiển thị ngay | Chờ |
| GD-11 | Nhân viên được xóa hẳn bài viết sau khi xác nhận | Ghi chú không nói về xóa | Chỉ cho chuyển về Nháp | Chờ |
| GD-12 | Trang chủ và trang danh sách dùng chung một thứ tự bài viết | Ghi chú nói Nhân viên sửa được thứ tự nhưng không nói ở đâu | Thứ tự riêng cho 3 bài trên trang chủ | Chờ |

### Nhóm B: giao diện trang chủ

| Mã | Giả định | Căn cứ | Phương án khác | Duyệt |
|---|---|---|---|---|
| GD-13 | Khi hai ảnh khác nhau thì theo ghi chú, nên khối Bán chạy hiện 5 sản phẩm cùng lúc | Ghi chú ghi 5, ảnh giao diện vẽ 6 | Hiện 6 sản phẩm | Chờ |
| GD-14 | Ghi chú "FOOTER HARDCODE" nói về footer cuối trang | Ghi chú này nằm cạnh khối bộ sưu tập, nhưng khối đó đã có ghi chú riêng là danh sách động | Banner bộ sưu tập là nội dung cố định | Chờ |
| GD-15 | Bộ màu mới áp dụng cho toàn bộ storefront, portal giữ nguyên | Header và footer dùng chung cho mọi trang storefront | Chỉ đổi màu trang chủ | Chờ |
| GD-16 | Header bỏ hotline, Zalo, "Trang chủ", "Sản phẩm", "Danh mục", "Bảng size", "Giới thiệu" | Không có trong ảnh | Giữ lại mục bạn chọn | Chờ |
| GD-17 | Bấm biểu tượng tìm kiếm thì mở ô nhập từ khóa | Ảnh chỉ có biểu tượng | Chuyển thẳng tới trang tìm kiếm | Chờ |
| GD-18 | "Bộ sưu tập" trên header mở menu danh sách như hiện nay | Ảnh không vẽ trạng thái mở | Cuộn tới khối bộ sưu tập trên trang chủ | Chờ |
| GD-19 | Thanh voucher chạy hiện ở mọi trang storefront | Ghi chú đặt thanh này trong khung header | Chỉ hiện ở trang chủ | Chờ |
| GD-20 | Thanh chạy và khối thẻ dùng cùng tối đa 3 voucher, lấy theo thứ tự trang chủ nhỏ nhất | Ghi chú giới hạn 3 cho khối thẻ nhưng không nói cho thanh chạy | Thanh chạy hiện mọi voucher đang hiệu lực | Chờ |
| GD-21 | "Xem chi tiết" dẫn tới khối thẻ giảm giá trên trang chủ | Ảnh không nói đích | Mở trang danh sách ưu đãi riêng | Chờ |
| GD-22 | "Khám phá ngay" mở toàn bộ sản phẩm | Giống nút trên banner hiện nay | Mở một bộ sưu tập | Chờ |
| GD-23 | Bộ có ít hơn 4 sản phẩm thì hiện số thực có; bộ trống chỉ hiện banner | UC-09 vẫn hiện banner của bộ trống | Ẩn bộ trống | Chờ |
| GD-24 | Hệ thống hiển thị tên bộ sưu tập trên ảnh, nên ảnh banner tải lên không chứa chữ | Cách trang chủ hiện nay đang làm | Dùng ảnh đã có sẵn chữ | Chờ |
| GD-25 | Mọi thẻ sản phẩm có nút yêu thích và thêm nhanh vào giỏ | Giữ chức năng hiện có; ảnh chỉ vẽ nút yêu thích ở khối Bán chạy | Bỏ đúng theo ảnh | Chờ |
| GD-26 | Bản điện thoại giữ thứ tự khối, menu thu vào nút mở | Thiết kế chỉ có bản máy tính | Bạn gửi thiết kế điện thoại | Chờ |
| GD-27 | Khối kéo ngang dùng được cả cảm ứng và bàn phím; thanh chạy dừng khi rê chuột và khi người dùng bật giảm chuyển động | Theo cách khung trượt hiện nay hoạt động | Chỉ hỗ trợ kéo chuột | Chờ |

### Nhóm C: nội dung cố định và footer

| Mã | Giả định | Căn cứ | Phương án khác | Duyệt |
|---|---|---|---|---|
| GD-28 | 6 đánh giá là nội dung mẫu cho demo, phải thay bằng đánh giá thật trước khi mở bán | Ghi chú nói hardcode | Bạn cung cấp đánh giá thật ngay từ đầu | Chờ |
| GD-29 | Trang FAQ được bổ sung để khớp 3 câu hỏi trên trang chủ | Trang FAQ hiện chưa có câu về bơi luyện tập và đổi trả | Chỉ đặt câu trả lời ở trang chủ | Chờ |
| GD-30 | Thời hạn đổi trả là 7 ngày, trang Chính sách cập nhật theo | Ảnh ghi "Trong 7 ngày"; trang Chính sách chưa ghi thời hạn | Thời hạn khác hoặc bỏ con số | Chờ |
| GD-31 | Khi chỉ mở COD, mục thanh toán ghi "Thanh toán khi nhận hàng" | Ảnh ghi "Nhiều hình thức" nhưng hiện chỉ có COD | Giữ chữ theo ảnh | Chờ |
| GD-32 | "Liên hệ với chúng tôi" mở phần liên hệ của trang Giới thiệu, nơi có hotline và Zalo | Đã có sẵn nội dung | Làm trang liên hệ riêng | Chờ |
| GD-33 | "Tra cứu đơn hàng" mở danh sách đơn của khách, cần đăng nhập | Khách phải đăng nhập mới đặt được hàng | Tra cứu bằng mã đơn, không cần đăng nhập | Chờ |

### Nhóm D: Góc SOBIE và nghiệm thu

| Mã | Giả định | Căn cứ | Phương án khác | Duyệt |
|---|---|---|---|---|
| GD-34 | Bài viết bắt buộc có tiêu đề, ảnh đại diện và nội dung | Thẻ bài viết trong ảnh có ảnh và tiêu đề | Cho phép thiếu ảnh và dùng ảnh mặc định | Chờ |
| GD-35 | Địa chỉ bài sinh từ tiêu đề và không đổi khi sửa tiêu đề | Tránh hỏng liên kết đã chia sẻ | Địa chỉ đổi theo tiêu đề | Chờ |
| GD-36 | Bài vừa đăng đứng đầu danh sách | Ghi chú không nói vị trí của bài mới | Đứng cuối, Nhân viên tự đưa lên | Chờ |
| GD-37 | Trang danh sách bài viết có phân trang | Giống danh sách sản phẩm | Hiện tất cả trên một trang | Chờ |
| GD-38 | Chưa làm hẹn giờ đăng, bình luận, chia sẻ, phân loại và tìm kiếm bài viết | Không có trong thiết kế | Thêm mục bạn cần | Chờ |
| GD-39 | Ảnh bài viết theo quy tắc ảnh sản phẩm: lưu trên R2, JPEG, PNG hoặc WebP, tối đa 5 MB | Dùng lại quy tắc đang chạy | Giới hạn khác | Chờ |
| GD-40 | Danh sách bài đã đăng được cache; khi lỗi hoặc chưa có bài thì chỉ ẩn khối Góc SOBIE | Theo chiến lược cache và quy tắc ẩn khối rỗng của giai đoạn 1 | Không cache | Chờ |
| GD-41 | Đo kết quả bằng tỷ lệ kiểm thử nghiệm thu đạt 100% | Giống giai đoạn 1 | Thêm chỉ số khác | Chờ |

### Thông tin cần developer cung cấp

Các mục này agent không tự giả định được.

- [ ] **TT-01.** Hạn hoàn thành và các mốc demo của giai đoạn 2.
- [ ] **TT-02.** Điều kiện đổi trả và nội dung chính sách bảo hành.
- [ ] **TT-03.** Địa chỉ Facebook và Instagram.
- [ ] **TT-04.** Các ảnh còn thiếu trong bảng *Tài nguyên cần chuẩn bị* của BR-008.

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

- `[GD-41]` 100% kiểm thử nghiệm thu của UC-09 và các UC cập nhật theo bảng thay đổi đều đạt

### Constraints

**Thứ tự khối**

| # | Khối | Nguồn dữ liệu | Số lượng |
|---|---|---|---|
| 1 | Banner đầu trang | Cố định | 1 |
| 2 | Thẻ giảm giá | Voucher Nhân viên chọn (UC-30) | 0–3 |
| 3 | Ô theo giới tính | Cố định | 3 |
| 4 | Bán chạy nhất | Xếp hạng của `reporting` | 0–10 |
| 5 | Bộ sưu tập | Bộ sưu tập Nhân viên chọn (UC-17) | 0–không giới hạn |
| 6 | Giao hàng, chính hãng, đổi trả, thanh toán | Cố định | 4 |
| 7 | Đánh giá | Cố định | 6 |
| 8 | Góc SOBIE | Bài viết (BR-009) | 0–3 |
| 9 | Câu hỏi thường gặp | Cố định | 3 |
| 10 | Footer | Cố định `[GD-14]` | 1 |

Khối lấy dữ liệu động mà không có dữ liệu thì ẩn cả khối, không để khoảng trống.

**Nhận diện**

- Logo và favicon lấy từ `sobie-metadata/logo.png` và `sobie-metadata/favicon.svg` trên R2.
- Logo hiện có chữ màu navy nên cần thêm bản trắng cho footer nền navy.
- `[GD-15]` Bộ màu mới áp dụng cho toàn bộ storefront vì header và footer dùng chung mọi trang. Portal quản trị giữ nguyên.

**Thanh voucher chạy**

- Chữ tự chạy từ trái qua phải, hiển thị phần trăm giảm và giá trị đơn tối thiểu của voucher.
- Không có voucher đủ điều kiện thì ẩn thanh.
- `[GD-19]` Thanh xuất hiện ở mọi trang storefront.
- `[GD-20]` Thanh dùng cùng danh sách tối đa 3 voucher với khối thẻ giảm giá.
- `[GD-21]` "Xem chi tiết" dẫn tới khối thẻ giảm giá trên trang chủ.

**Header**

- `[GD-16]` Menu chỉ gồm Đồ bơi nữ, Đồ bơi nam, Trẻ em, Bộ sưu tập, Góc SOBIE. Ba mục đầu mở trang sản phẩm lọc theo giới tính.
- Bên phải có tìm kiếm, tài khoản, yêu thích và giỏ hàng. Số lượng trên yêu thích và giỏ hàng giữ như giai đoạn 1.
- `[GD-17]` Bấm biểu tượng tìm kiếm thì mở ô nhập từ khóa.
- `[GD-18]` "Bộ sưu tập" mở menu danh sách bộ sưu tập như hiện nay.
- Khách lọc theo danh mục tại trang sản phẩm.
- `[GD-22]` Nút "Khám phá ngay" trên banner đầu trang mở toàn bộ sản phẩm.

**Thẻ giảm giá**

- Hiển thị tối đa 3 voucher đang hiệu lực, còn lượt và có thứ tự trang chủ. `[GD-20]` Có nhiều hơn 3 thì lấy 3 voucher có thứ tự nhỏ nhất. Điều kiện chọn giữ theo UC-09 và UC-30.
- `[GD-03]` "Giảm giá đơn" trong ghi chú là voucher có mã (loại CODE). Khuyến mãi theo hóa đơn (loại ORDER) tự áp dụng nên không có mã để lưu.
- `[GD-04]` "Lưu mã" sao chép mã vào bộ nhớ tạm và hiện thông báo có ghi mã. Nếu trình duyệt không cho sao chép, vẫn hiện mã để khách tự chép. Khách vãng lai dùng được và hệ thống không ghi dữ liệu.

**Bán chạy nhất**

- Lấy tối đa 10 sản phẩm hợp lệ trong top 15 của `reporting`. Cách xếp hạng 7 ngày, điều kiện hợp lệ và ưu tiên còn hàng giữ theo UC-09.
- Khách giữ chuột kéo trái hoặc phải để xem thêm.
- `[GD-13]` Màn hình máy tính hiện 5 sản phẩm cùng lúc theo ghi chú. Ảnh giao diện vẽ 6.
- "Xem thêm" mở danh sách bán chạy trong tuần hiện có.

**Bộ sưu tập**

- `[GD-05]` Hiển thị mọi bộ sưu tập Nhân viên đã chọn, theo thứ tự đã lưu, xếp dọc. Không giới hạn số bộ ở giao diện, máy chủ và database.
- Mỗi bộ gồm banner, nút "Xem bộ sưu tập" và tối đa 4 sản phẩm.
- `[GD-06]` Bốn sản phẩm được chọn tự động: còn hàng trước, sau đó mới nhất.
- `[GD-23]` Bộ có ít hơn 4 sản phẩm thì hiện số thực có; bộ chưa có sản phẩm chỉ hiện banner.
- `[GD-24]` Tên bộ sưu tập là chữ do hệ thống hiển thị trên ảnh, nên ảnh banner tải lên không được chứa sẵn chữ.

**Thẻ sản phẩm**

- Giá, giá khuyến mãi, nhãn "Hết hàng" và ảnh mặc định giữ theo UC-09.
- `[GD-25]` Giữ nút yêu thích và thêm nhanh vào giỏ trên mọi thẻ. Thiết kế chỉ vẽ nút yêu thích ở khối Bán chạy và không vẽ nút thêm nhanh.

**Nội dung cố định**

- Khối đánh giá có 6 đánh giá, hiện 2 đánh giá mỗi lần, kéo ngang để xem tiếp. Khối này không liên quan tới `product_total_score_review`.
- `[GD-28]` Đánh giá trong bản demo là nội dung mẫu. Trước khi mở bán thật phải thay bằng đánh giá có thật và được khách đồng ý cho đăng.
- Ba câu hỏi trên trang chủ: chọn size, bơi luyện tập thường xuyên, chính sách đổi trả. `[GD-29]` Trang FAQ phải có cùng câu trả lời.
- Thông tin đổi trả và thanh toán trên trang chủ phải khớp với trang Chính sách và phương thức thanh toán đang mở.
- `[GD-30]` Thời hạn đổi trả là 7 ngày theo thiết kế. Trang Chính sách hiện chưa ghi thời hạn nên cần cập nhật cùng lúc.
- `[GD-31]` Khi chỉ mở COD, mục thanh toán ghi "Thanh toán khi nhận hàng" thay cho "Nhiều hình thức".

**Footer**

- Gồm giới thiệu ngắn, mạng xã hội, Hỗ trợ khách hàng, Chính sách và ô nhận ưu đãi.
- `[GD-32]` "Liên hệ với chúng tôi" mở phần liên hệ của trang Giới thiệu, nơi có hotline và Zalo.
- `[GD-33]` "Tra cứu đơn hàng" mở danh sách đơn của khách, yêu cầu đăng nhập.
- `[GD-07]` Ô nhận ưu đãi chỉ báo "Tính năng sắp ra mắt" khi gửi. Hệ thống không lưu email và không báo đăng ký thành công.

**Tài nguyên cần chuẩn bị**

| Tài nguyên | Hiện trạng (24/12/2026) |
|---|---|
| Logo màu | Có trên R2. Nặng 437 KB và có viền trống lớn, cần cắt và nén |
| Logo trắng | Chưa có |
| Favicon | Có trên R2 |
| Ảnh banner đầu trang, 3 ô giới tính theo thiết kế | Chưa thấy trên R2 |
| Banner bộ sưu tập không chứa chữ, theo khổ ngang mới | Chưa thấy trên R2 |
| Ảnh và nội dung 6 đánh giá | Thiết kế có 2 |
| Ảnh và nội dung bài viết mẫu | Thiết kế có 3 tiêu đề |
| Nội dung chính sách bảo hành | Chưa có |
| Địa chỉ Facebook và Instagram | Chưa có |

---

## BR-009: Góc SOBIE

### Metadata

- **ID:** BR-009
- **Status:** draft

### Background

Khách cần hướng dẫn chọn size, chất liệu và cách bảo quản đồ bơi. Các trang thông tin của giai đoạn 1 có nội dung cố định, Nhân viên không tự thêm được bài.

### Goal

Nhân viên tự đăng, sửa và xếp thứ tự bài viết; khách đọc được bài từ trang chủ, header và trang danh sách.

### Success Metrics

- `[GD-41]` 100% kiểm thử nghiệm thu của các UC Góc SOBIE đều đạt

### Constraints

**Quyền**

- Chỉ Nhân viên tạo, sửa và xếp thứ tự bài viết, tại portal quản trị. Admin không có quyền này, theo phân quyền giai đoạn 1.
- Mọi người xem được bài đã đăng mà không cần đăng nhập.

**Nội dung bài viết**

- `[GD-34]` Bắt buộc có tiêu đề, ảnh đại diện và nội dung. Hệ thống lưu thời điểm tạo và cập nhật.
- `[GD-09]` Nội dung hỗ trợ đề mục, chữ đậm, chữ nghiêng, danh sách, liên kết và ảnh. Máy chủ lọc nội dung trước khi lưu để không chạy được mã lạ trên trang của khách.
- `[GD-39]` Ảnh tải lên lưu trên R2, theo cùng quy tắc với ảnh sản phẩm: JPEG, PNG hoặc WebP, tối đa 5 MB.
- `[GD-35]` Địa chỉ bài viết sinh từ tiêu đề, không trùng nhau và không đổi khi sửa tiêu đề, để liên kết cũ vẫn dùng được.

**Trạng thái**

- `[GD-10]` Bài viết có 2 trạng thái: Nháp và Đã đăng. Khách chỉ thấy bài Đã đăng; mở địa chỉ của bài Nháp thì nhận trang 404. Muốn ẩn bài đã đăng thì chuyển về Nháp.
- `[GD-11]` Nhân viên xóa được bài viết sau khi xác nhận. Bài đã xóa không khôi phục được.

**Thứ tự hiển thị**

- Nhân viên đổi được thứ tự bài viết.
- `[GD-12]` Trang chủ và trang danh sách dùng chung một thứ tự. Trang chủ lấy 3 bài Đã đăng đầu tiên.
- `[GD-36]` Bài vừa đăng đứng đầu danh sách.
- "Xem tất cả bài viết" và mục Góc SOBIE trên header mở trang danh sách. `[GD-37]` Trang danh sách có phân trang.

**Kỹ thuật**

- `[GD-08]` Bài viết thuộc module mới `content`, có schema riêng. Trang chủ lấy bài viết qua `facade` của module này.
- `[GD-40]` Lỗi khi tải bài viết không được làm hỏng các khối khác của trang chủ.
- `[GD-40]` Danh sách bài đã đăng là dữ liệu công khai nên được cache theo chiến lược của BR-GIAIDOAN1. Khi bài viết hoặc thứ tự thay đổi, xóa cache sau khi lưu thành công.

---

## History

- v1 (2026-12-24): bản đầu theo thiết kế trang chủ mới của developer. Thêm BR-008 và BR-009.
- v2 (2026-12-24): gom mọi giả định vào mục "Giả định chờ duyệt" (GD-01 → GD-41), tách từng quyết định, bổ sung giả định trước đó chưa gắn tag. Thay các mục Open Questions.

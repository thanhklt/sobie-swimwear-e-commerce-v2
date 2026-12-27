# UC-09: Xem trang chủ

## Metadata
- **ID:** UC-09
- **Module:** catalog
- **Liên quan tới BR:** BR-002 (BR-GIAIDOAN1), BR-008, BR-009, BR-011, BR-012 (BR-GIAIDOAN2)
- **Status:** draft

## Actor
Khách vãng lai, Khách hàng

## Trigger
Người dùng truy cập địa chỉ gốc của website (`/`).

## Preconditions
- Website đang hoạt động.
- Thanh toán QR (UC-20, UC-24, UC-25) phải mở trước hoặc cùng lúc với trang chủ mới vì mục thanh toán luôn ghi "Nhiều hình thức".

## Main Flow
1. Người dùng mở trang chủ website.
2. Hệ thống hiển thị thanh ưu đãi và header dùng chung trên mọi trang storefront.
3. Hệ thống hiển thị các khối theo thứ tự sau:

| # | Khối | Nguồn dữ liệu | Số lượng |
|---|---|---|---|
| 1 | Banner đầu trang | Cố định | 1 |
| 2 | Thẻ giảm giá | Voucher Nhân viên chọn (UC-30) | 0–3 |
| 3 | Ô theo giới tính | Cố định | 3 |
| 4 | Bán chạy nhất | Xếp hạng của `reporting` | 0–10 |
| 5 | Bộ sưu tập | Bộ Nhân viên chọn (UC-17) | Từ 0, không giới hạn |
| 6 | Giao hàng, chính hãng, đổi trả, thanh toán | Cố định | 4 |
| 7 | Đánh giá | Đánh giá của khách (BR-011) | 0–6 |
| 8 | Góc SOBIE | Bài viết (BR-009) | 0–3 |
| 9 | Câu hỏi thường gặp | Cố định | 3 |
| 10 | Footer | Cố định | 1 |

**Nhận diện và điều hướng chung**

- Toàn storefront dùng navy và xanh ngọc (mã màu theo bảng màu ở BR-008). Logo màu ở header và favicon lấy từ R2 tại `sobie-metadata/logo.png` và `sobie-metadata/favicon.svg`. Footer nền navy dùng logo trắng. Logo màu cần cắt viền và nén. Logo trắng, ảnh banner, ô giới tính và ảnh bài viết còn thiếu chờ TT-04.
- **Thanh ưu đãi:** chữ chạy từ trái qua phải, tạm dừng khi rê chuột hoặc focus vào thanh, đứng yên khi bật giảm chuyển động. Hiện đúng các voucher của khối thẻ kèm mã và toàn bộ khuyến mãi theo hóa đơn (ORDER) đang bật, đang hiệu lực, còn lượt, chiến dịch đang hoạt động và còn ngân sách. ORDER ghi "tự động áp dụng". Mỗi ưu đãi ghi phần trăm giảm và đơn tối thiểu. Không có ưu đãi đủ điều kiện thì ẩn thanh. "Xem chi tiết" mở trang ưu đãi (UC-43, module `promotion`).
- **Header:** sau logo là đúng 5 mục Đồ bơi nữ, Đồ bơi nam, Trẻ em, Bộ sưu tập, Góc SOBIE. Ba mục đầu lọc theo giới tính như khối 3. Bộ sưu tập mở menu danh sách như hiện nay, chọn bộ để lọc theo tên. Góc SOBIE mở danh sách bài viết (UC-44). Khách lọc danh mục tại trang sản phẩm (UC-10). Bỏ hotline, Zalo và các mục Trang chủ, Sản phẩm, Danh mục, Bảng size, Giới thiệu khỏi header.
- Bên phải có tìm kiếm, tài khoản (tên Khách hàng hoặc Đăng nhập, Đăng ký cho Khách vãng lai), yêu thích và giỏ hàng. Bấm biểu tượng tìm kiếm để mở ô nhập, gửi được cả từ khóa trống (UC-11). Yêu thích đếm mọi sản phẩm đã lưu (UC-38). Giỏ hàng tính tổng số lượng các dòng còn bán từ tài khoản hoặc `localStorage` của Khách vãng lai (UC-18).
- Khung tìm kiếm mở từ biểu tượng trên header. Phía trên là các từ khóa chọn nhanh, mỗi dòng có biểu tượng tìm kiếm. Phía dưới là “Sản phẩm gợi ý”, tối đa 8 sản phẩm có ảnh, tên và giá trên một hàng ngang. Giữ chuột kéo hoặc lướt ngón tay để cuộn trái/phải. Kéo không mở chi tiết.
- Ngừng gõ 1 giây thì hiện tên danh mục và bộ sưu tập khớp chữ đang gõ cùng sản phẩm khớp theo UC-11. Gõ tiếp thì bỏ kết quả cũ. Nếu không có sản phẩm khớp, hiện “Không tìm thấy sản phẩm phù hợp”.
- Ô trống hiện các từ khóa vừa tìm trong `localStorage` và sản phẩm khớp từ khóa gần nhất. Khách chưa từng tìm thì không hiện từ khóa, hiện tối đa 8 sản phẩm bán chạy trong tuần.
- Hiện tối đa 3 từ khóa chọn nhanh. Khi khách gửi tìm kiếm có nội dung, `localStorage` giữ 3 từ khóa gần nhất, đưa từ trùng lên đầu. Nếu không dùng được `localStorage`, coi như khách mới. Khi ô trống mà từ khóa gần nhất không khớp sản phẩm nào, ẩn phần “Sản phẩm gợi ý”, chỉ hiện từ khóa.
- Bấm từ khóa mở kết quả của từ khóa đó. Bấm sản phẩm mở chi tiết. Enter hoặc nút tìm mở trang kết quả kể cả khi ô trống.
- Trên điện thoại, menu thu vào nút mở và thứ tự khối không đổi. Cả Bán chạy và Đánh giá đều kéo ngang được bằng chuột, cảm ứng và bàn phím. Kéo không mở liên kết trên thẻ.

**Quy tắc từng khối**

1. **Banner đầu trang:** "Khám phá ngay" mở trang ưu đãi (UC-43).
2. **Thẻ giảm giá:** chỉ lấy voucher CODE có thứ tự trang chủ, đang bật, đang hiệu lực, còn lượt và thuộc chiến dịch đang hoạt động, còn ngân sách. Hiệu lực của cả CODE và ORDER là `start <= now < end`, mốc ngày theo `Asia/Ho_Chi_Minh`, lưu UTC. Lấy 3 mã đầu theo thứ tự trang chủ tăng dần rồi `promotion_id` tăng dần. Thẻ ghi mã, phần trăm giảm (bỏ số 0 thừa, dùng dấu phẩy thập phân) và đơn tối thiểu. Trên thẻ và thanh, vẫn ghi "cho đơn từ 0đ" khi đơn tối thiểu bằng 0đ. "Lưu mã" chỉ sao chép vào bộ nhớ tạm và báo đã sao chép, không ghi lên máy chủ, không chuyển trang, không cần đăng nhập. Đặt hàng vẫn cần tài khoản.
3. **Ba ô giới tính:** Đồ bơi nữ, Đồ bơi nam và Đồ bơi trẻ em mở trang sản phẩm chỉ với `gender` lần lượt là Nữ, Nam, Trẻ em đã mã hóa (UC-11).
4. **Bán chạy nhất:** lấy top 15 của `reporting` theo tổng số lượng bán từ đơn chuyển sang "Giao thành công" trong 168 giờ UTC gần nhất. Nếu bằng nhau, ưu tiên lần giao thành công gần nhất rồi `product_id` tăng dần. Kiểm tra trực tiếp trạng thái hiện hành từ DB, xếp còn hàng trước, giữ hạng trong từng nhóm rồi lấy tối đa 10. Máy tính hiện 5 thẻ cùng lúc. "Xem thêm" mở `/products?best_sellers=week` với tối đa 15 sản phẩm hợp lệ trên một trang, không phân trang. Các danh sách khác của UC-11 vẫn 12 sản phẩm mỗi trang.
5. **Bộ sưu tập:** xếp dọc tất cả bộ đã chọn theo vị trí đã lưu, không giới hạn ở giao diện, máy chủ hay DB. Mỗi bộ có banner, nút "Xem bộ sưu tập" mở trang sản phẩm với `collection` là tên đã mã hóa và tối đa 4 sản phẩm do hệ thống chọn. Ưu tiên còn hàng, sau đó `product_created_at DESC, product_id ASC`. Không có sản phẩm hợp lệ thì chỉ hiện banner. Tên bộ có sẵn trong ảnh, dùng làm văn bản thay thế. Đổi tên mà không chọn ảnh mới vẫn lưu, giữ ảnh cũ, không nhắc hay chặn (UC-17). Hiện "Mô tả banner" đè trên ảnh ở vị trí như giao diện trước. Không có mô tả thì để trống.
6. **Bốn mục cố định:** giao hàng, chính hãng, đổi trả 7 ngày, thanh toán "Nhiều hình thức". Thời hạn ghi cứng trong mã nguồn, khớp Chính sách và FAQ (UC-13). Điều kiện, mốc tính và bảo hành chờ TT-02.
7. **Đánh giá:** lấy tối đa 6 đánh giá đang hiển thị từ 4 sao, sao cao trước. Cùng sao ưu tiên có nhận xét rồi mới nhất. Hiện mỗi lần 2. Với mọi khách, UC-09 và UC-12 chỉ hiện 8 ký tự đầu của `account_key` người đánh giá, ví dụ “3f9a1c7e”. HTML công khai không chứa họ tên hay `account_key` đầy đủ của người đánh giá. Portal UC-47 vẫn hiện họ tên đầy đủ. Chỉ dùng đánh giá mẫu khi demo, không đưa lên hệ thống bán thật.
8. **Góc SOBIE:** lấy 3 bài đang hiển thị đầu tiên theo thứ tự chung qua `facade` của `content`. Thiếu ảnh đại diện dùng ảnh mặc định của bài viết ghi ở UC-44 (GD-166). Chọn bài để đọc, "Xem tất cả bài viết" mở danh sách (UC-44).
9. **FAQ:** dùng chung nguồn cố định với UC-13 cho ba câu hỏi và câu trả lời về chọn size, bơi luyện tập thường xuyên (chờ developer cung cấp câu trả lời) và chính sách đổi trả.
10. **Footer:** giới thiệu ngắn, mạng xã hội (Facebook và Instagram chờ TT-03), Hỗ trợ khách hàng, Chính sách và ô nhận ưu đãi. Trang đăng nhập portal dùng chung footer mới, header và bộ màu portal giữ nguyên.
    - Hỗ trợ khách hàng có "Liên hệ với chúng tôi" mở phần liên hệ của trang Giới thiệu (gọi hotline hoặc mở Zalo theo cấu hình), "Tra cứu đơn hàng" mở danh sách đơn của khách (UC-21) và Bảng size (UC-13).
    - Liên kết Giới thiệu ở phần giới thiệu ngắn, FAQ trong Hỗ trợ khách hàng và Chính sách trong cột Chính sách.
    - Gửi ô nhận ưu đãi chỉ báo "Tính năng sắp ra mắt", không lưu email hay báo đăng ký thành công.

**Thẻ sản phẩm**

Bán chạy và từng bộ sưu tập chỉ lấy sản phẩm Đang bán (`product_status = ACTIVE`) có ít nhất một biến thể với `variant_sell_price > 0`. Lọc trước khi giới hạn số thẻ.

Mỗi sản phẩm trong các khối hiển thị dưới dạng thẻ sản phẩm gồm:
   - Ảnh đại diện của sản phẩm (ảnh có thứ tự `gallery_order_no = 1` trong gallery; nếu sản phẩm chưa có ảnh thì hiển thị ảnh mặc định placeholder).
   - Tên sản phẩm.
   - Giá bán: lấy mức thấp nhất trong các biến thể có `variant_sell_price > 0`, kể cả khi size đó hết hàng.
   - Giá sau khuyến mãi theo sản phẩm: Nếu giá thấp nhất đủ điều kiện khuyến mãi và ngân sách theo UC-28 và AC-BUDGET, hiển thị cả giá gốc và giá sau giảm (tính theo % giảm trên giá thấp nhất nói trên, làm tròn số nguyên VND theo `ROUND_HALF_UP`).
   - Nhãn "Hết hàng": hiển thị khi mọi biến thể có giá hợp lệ đều hết tồn. Tồn của size chưa có giá không tính vào khả năng mua.
   - Điểm sao trung bình lấy từ `product_total_score_review`, chỉ tính đánh giá đang hiển thị, lưu theo `ROUND_HALF_UP` và hiện một chữ số thập phân (UC-46). Bằng 0 thì để trống.
   - Mọi thẻ ở Bán chạy và Bộ sưu tập đều có nút yêu thích (UC-38) và thêm nhanh (UC-18 1a). Thẻ hết hàng không có khung thêm nhanh (UC-18 AC-20). Bấm vào sản phẩm để xem chi tiết (UC-12).

## Alternative Flows
- **3a. Khối rỗng:** Ẩn riêng từng khối không có dữ liệu (thẻ giảm giá, Bán chạy, Bộ sưu tập, Đánh giá, Góc SOBIE), không để khoảng trống. Chỉ ẩn cả khối Bộ sưu tập khi không có bộ nào được chọn.
- **3b. Thiếu dữ liệu:** Hiện số thực có, kể cả khi chỉ còn 1–9 sản phẩm bán chạy. Không lấy ngoài top 15.
- **3c. Sản phẩm ACTIVE không có giá dương:** Tạm ẩn, không đổi trạng thái DB, bù bằng sản phẩm hợp lệ tiếp theo trong cùng tập.
- **3d. Sản phẩm hiển thị nhãn Hết hàng:** Thẻ sản phẩm vẫn hiển thị ảnh, tên, giá bán và nhãn "Hết hàng"; người dùng vẫn có thể bấm vào thẻ để xem chi tiết sản phẩm (UC-12) nhưng không thể đặt hàng (đã chốt 22/11/2026).
- **10a. Tra cứu đơn hàng khi chưa đăng nhập:** Chuyển tới đăng nhập storefront kèm `return_url` nội bộ về danh sách đơn. UC-02 kiểm tra đích và đưa khách về danh sách đơn của mình sau đăng nhập.

## Exceptions
- **E1. Lỗi khi tải dữ liệu sản phẩm:** Hệ thống vẫn hiển thị khung trang chủ (header, footer, menu) và hiển thị thông báo lỗi "Không tải được sản phẩm, vui lòng thử lại" ở vùng nội dung chính.
- **E2. Redis không khả dụng hoặc lỗi kết nối cache:** Hệ thống tự động fallback gọi các `facade` liên quan để truy vấn dữ liệu trực tiếp từ cơ sở dữ liệu, render trang chủ bình thường mà không làm gián đoạn trải nghiệm người dùng (đã chốt 22/11/2026).
- **E3. Không tải được thanh ưu đãi:** Redis không có dữ liệu dùng được và DB lỗi thì ẩn thanh, trang vẫn hiển thị.
- **E4. Không tải được voucher hoặc đánh giá:** Chỉ ẩn khối tương ứng. Nếu thiếu dữ liệu voucher cho thanh thì áp dụng E3.
- **E5. Lỗi tải bài viết:** Chỉ ẩn Góc SOBIE.
- **E6. Sao chép thất bại:** Không báo gì, kể cả thông báo đã sao chép. Giữ mã trên thẻ.
- **E7. Lỗi tải gợi ý:** Tải lỗi thì ẩn phần gợi ý, vẫn tìm được bằng Enter.

## Postconditions
- Xem trang, sao chép mã và gửi ô nhận ưu đãi không thay đổi dữ liệu nghiệp vụ.

## Acceptance Criteria

### AC-1: Hiển thị sản phẩm đang bán
Given: có sản phẩm ở trạng thái Đang bán (ACTIVE) có biến thể có giá > 0 và sản phẩm ở trạng thái Ngừng bán (INACTIVE)
When: Khách vãng lai hoặc Khách hàng mở trang chủ
Then: chỉ sản phẩm Đang bán hợp lệ được hiển thị trong các khối
And: mỗi thẻ hiển thị đúng ảnh đại diện (`gallery_order_no = 1`), tên sản phẩm và giá bán

### AC-2: Hiển thị giá khuyến mãi theo sản phẩm
Given: sản phẩm A đang có khuyến mãi theo sản phẩm giảm 10% còn hiệu lực, giá biến thể thấp nhất là 300.000đ
When: người dùng mở trang chủ
Then: thẻ sản phẩm A hiển thị giá gốc 300.000đ và giá sau giảm 270.000đ

### AC-3: Nhãn hết hàng khi mọi biến thể hết tồn kho
Given: sản phẩm B có duy nhất size S giá 200.000đ với tồn kho bằng 0.
When: người dùng mở trang chủ
Then: thẻ sản phẩm B hiển thị nhãn "Hết hàng"
And: người dùng vẫn có thể bấm vào thẻ sản phẩm B để chuyển sang UC-12

### AC-4: Không hiển thị nhãn hết hàng khi còn ít nhất một biến thể còn hàng
Given: sản phẩm C có size M có giá 200.000đ và tồn kho bằng 0, size L có giá 220.000đ và tồn kho bằng 2
When: người dùng mở trang chủ
Then: thẻ sản phẩm C không hiển thị nhãn "Hết hàng"

### AC-5: Hotline và link Zalo
Given: cửa hàng đã cấu hình hotline và Zalo
When: khách bấm "Liên hệ với chúng tôi" ở footer
Then: trang Giới thiệu mở tại phần liên hệ với đúng số gọi và liên kết Zalo đã cấu hình

### AC-6: Ẩn khối rỗng
Given: không có voucher, hạng bán chạy, bộ được chọn, đánh giá hay bài hiển thị
When: khách mở trang chủ
Then: chỉ còn các khối 1, 3, 6, 9, 10 nối tiếp nhau, không có tiêu đề hay khoảng trống của năm khối còn lại

### AC-7: Lỗi tải dữ liệu sản phẩm
Given: hệ thống gặp lỗi kết nối cơ sở dữ liệu khi lấy danh sách sản phẩm
When: người dùng mở trang chủ
Then: trang vẫn hiển thị khung header, footer và thông báo "Không tải được sản phẩm, vui lòng thử lại", không trả về trang trắng

### AC-8: Khối bán chạy xếp theo tổng số lượng bán trong 168 giờ
Given: trong 168 giờ gần nhất tính từ thời điểm tác vụ tính, có 3 đơn chuyển sang "Giao thành công": đơn 1 mua 5 cái sản phẩm SP-0001 (A), đơn 2 và đơn 3 mỗi đơn mua 1 cái sản phẩm SP-0002 (B); cả A và B đều Đang bán hợp lệ
When: tác vụ tính bán chạy đã chạy ghi cache và người dùng mở trang chủ
Then: khối bán chạy hiển thị A trước B (tổng A = 5, tổng B = 2)

### AC-9: Chỉ tính đơn chuyển sang Giao thành công trong 168 giờ gần nhất (UTC)
Given: sản phẩm C chỉ có một đơn chuyển sang "Giao thành công" cách thời điểm tác vụ tính 170 giờ; sản phẩm D có một đơn đặt cách thời điểm đó 180 giờ nhưng chuyển sang "Giao thành công" cách 2 giờ; cả C và D đều Đang bán hợp lệ
When: tác vụ tính bán chạy đã chạy ghi cache và người dùng mở trang chủ
Then: C không nằm trong khối bán chạy và D được tính vào khối

### AC-10: Tối đa 10 sản phẩm bán chạy
Given: R1–R15 đều hợp lệ, còn hàng theo thứ tự hạng tuần
When: khách mở trang chủ
Then: khối Bán chạy chứa đúng R1–R10 theo thứ tự

### AC-11: Sản phẩm ngừng bán biến mất ngay khỏi khối bán chạy mà không chờ tác vụ 10 phút
Given: sản phẩm SP-0001 (A) đang nằm trong 10 sản phẩm bán chạy hiển thị trên trang chủ và hạng 11 còn hàng, hợp lệ
When: Nhân viên chuyển sản phẩm A sang trạng thái Ngừng bán (UC-14), rồi người dùng tải lại trang chủ ngay sau đó
Then: sản phẩm A không còn xuất hiện trong khối bán chạy
And: hệ thống hiển thị sản phẩm hợp lệ tiếp theo trong top 15 đã cache mà không cần chờ lần chạy tiếp theo của tác vụ định kỳ 10 phút

### AC-12: Trạng thái đơn được tính vào khối bán chạy
Given: trong 168 giờ gần nhất tính từ thời điểm tác vụ tính:
  - Sản phẩm SP-0004 (D) có đơn chuyển sang "Giao thành công"
  - Sản phẩm SP-0005 (E) chỉ có đơn ở trạng thái "Chưa xử lý", "Đã xác nhận", "Chờ lấy hàng" hoặc "Đang giao"
  - Sản phẩm SP-0006 (F) chỉ có đơn ở trạng thái "Đã hủy" hoặc "Giao không thành công"
When: tác vụ tính bán chạy đã chạy ghi cache và người dùng mở trang chủ
Then: số lượng mua của sản phẩm D được tính vào khối bán chạy
And: số lượng mua của sản phẩm E và sản phẩm F không được tính vào khối bán chạy

### AC-13: Tiêu chí phụ khi hòa số lượng bán trong khối bán chạy (Tie-breaker)
**Kịch bản 1: Hòa số lượng bán, khác thời điểm giao thành công gần nhất**
Given: trong 168 giờ gần nhất, sản phẩm SP-0001 (A) và sản phẩm SP-0002 (B) đều có tổng số lượng bán là 4; đơn giao thành công gần nhất của A chuyển trạng thái lúc 10:00 UTC, của B lúc 09:00 UTC cùng ngày
When: tác vụ tính bán chạy đã chạy ghi cache và người dùng mở trang chủ
Then: sản phẩm A được xếp trước sản phẩm B trong khối bán chạy

**Kịch bản 2: Hòa số lượng bán và cùng thời điểm giao thành công gần nhất**
Given: trong 168 giờ gần nhất, sản phẩm SP-0001 và sản phẩm SP-0002 đều có tổng số lượng bán là 3; đơn giao thành công gần nhất của cả hai sản phẩm chuyển trạng thái cùng lúc 10:00 UTC (nằm trong cùng một đơn hàng)
When: tác vụ tính bán chạy đã chạy ghi cache và người dùng mở trang chủ
Then: sản phẩm SP-0001 được xếp trước sản phẩm SP-0002 do có mã `product_id` nhỏ hơn

### AC-14: Khối bán chạy còn 1–9 sản phẩm
Given: sau khi lọc top 15 còn lần lượt 1, 5 hoặc 9 sản phẩm hợp lệ
When: khách mở trang chủ với từng bộ dữ liệu
Then: khối hiện tương ứng 1, 5 hoặc 9 thẻ, không có ô trống

### AC-15: Khối Hàng mới ưu tiên còn hàng trước khi lấy tối đa 8 (bỏ ở giai đoạn 2, 25/12/2026)
Trang chủ đã bỏ khối Hàng mới (Khám phá thêm).

### AC-16: Bộ sưu tập xếp dọc không giới hạn
Given: Nhân viên đã lưu 6 bộ theo thứ tự B6 đến B1
When: khách mở trang chủ
Then: cả 6 banner xếp dọc từ B6 đến B1, không tự chuyển và không có nút chuyển hay chấm vị trí

### AC-17: Thẻ sản phẩm hiển thị giá bán thấp nhất từ các biến thể có giá > 0
Given: sản phẩm A có các biến thể: size S giá 250.000đ, size M giá 280.000đ, size L giá 300.000đ
When: người dùng xem thẻ sản phẩm A trên trang chủ
Then: thẻ sản phẩm A hiển thị giá bán là 250.000đ

### AC-18: Hiển thị ảnh mặc định khi sản phẩm chưa có ảnh
Given: sản phẩm SP-0007 ở trạng thái Đang bán hợp lệ nhưng chưa có bản ghi ảnh nào trong `catalog.gallery`
When: người dùng mở trang chủ
Then: thẻ sản phẩm SP-0007 hiển thị ảnh mặc định (placeholder), không bị lỗi vỡ giao diện

### AC-19: Dự phòng khi Redis lỗi
Given: DB có 11 sản phẩm bán chạy hợp lệ, 1 bộ được chọn và 4 voucher hợp lệ, Redis mất kết nối
When: khách tải trang chủ
Then: trang trả HTTP 200 với 10 sản phẩm bán chạy, 1 bộ và 3 thẻ mã từ DB, hệ thống ghi log cảnh báo

### AC-20: Điều hướng xem sản phẩm theo danh mục (bỏ ở giai đoạn 2, 25/12/2026)
Khách lọc danh mục tại trang sản phẩm, header không còn menu Danh mục.

### AC-21: Mở ô tìm kiếm
Given: khách đang xem header trang chủ
When: khách bấm biểu tượng tìm kiếm
Then: ô nhập từ khóa mở để khách nhập hoặc gửi từ khóa trống

### AC-22: Điều hướng xem chi tiết sản phẩm
Given: thẻ sản phẩm SP-0001 hiển thị trong một khối trên trang chủ
When: người dùng bấm vào thẻ sản phẩm SP-0001
Then: hệ thống chuyển hướng người dùng sang trang chi tiết sản phẩm của SP-0001 (UC-12)

### AC-23: Size chưa có giá còn tồn kho
Given: sản phẩm SP-0010 đang bán. Size S chưa có giá và tồn 5, size M có giá 200.000đ và tồn 0
When: khách mở trang chủ
Then: thẻ hiển thị giá 200.000đ và nhãn "Hết hàng"

### AC-24: Tạm ẩn sản phẩm cha ACTIVE không còn biến thể có giá > 0 và bù suất hiển thị
**Kịch bản 1: Bù suất trong bộ sưu tập**
Given: bộ Hè có 5 sản phẩm ACTIVE từ mới đến cũ A–E, A chưa có giá, B–E đều còn hàng với giá 200.000đ
When: khách mở trang chủ
Then: bộ Hè hiện đúng B, C, D, E và A vẫn ACTIVE trong DB

**Kịch bản 2: Banner khi sản phẩm thuộc bộ sưu tập không còn hợp lệ**
Given: Hè 2026 được chọn lên trang chủ và mọi sản phẩm của bộ sưu tập đều mất biến thể hợp lệ
When: người dùng mở trang chủ
Then: banner Hè 2026 là nội dung duy nhất của bộ, không có nút hay thẻ sản phẩm

### AC-25: Kiểm tra trạng thái hiện hành từ Database khi render khối Bán chạy và giới hạn Top 15
**Kịch bản 1: Loại bỏ sản phẩm không hợp lệ trong top 15, bù bằng ranks tiếp theo**
Given: tác vụ reporting đã ghi nhận danh sách top 15 bán chạy vào Redis theo thứ tự xếp hạng từ rank 1 đến rank 15 (sản phẩm R1 đến R15); sau đó sản phẩm ở rank 1 (R1) bị Nhân viên chuyển sang Ngừng bán (`product_status = INACTIVE`), còn 14 sản phẩm từ rank 2 đến rank 15 (R2 đến R15) đều Đang bán hợp lệ và còn hàng
When: người dùng mở trang chủ (kể cả khi việc xóa key `catalog:products` ở Redis gặp sự cố hoặc chưa hoàn tất)
Then: khi render trang chủ, module `catalog` kiểm tra trực tiếp trạng thái hiện hành từ cơ sở dữ liệu, loại bỏ ngay sản phẩm R1 khỏi danh sách hiển thị
And: khối Bán chạy hiển thị đúng 10 sản phẩm hợp lệ tiếp theo (R2 đến R11)

**Kịch bản 2: Toàn bộ top 15 bị loại bỏ và có sản phẩm hợp lệ ở rank 16 trong Database**
Given: tác vụ reporting đã ghi nhận top 15 sản phẩm bán chạy vào Redis (R1 đến R15); trong cơ sở dữ liệu có sản phẩm R16 xếp hạng 16 về số lượng bán và đang ở trạng thái Đang bán hợp lệ; tại thời điểm render trang chủ, toàn bộ 15 sản phẩm trong top 15 đã cache (R1 đến R15) đều bị Ngừng bán hoặc không còn biến thể hợp lệ
When: người dùng mở trang chủ
Then: hệ thống lọc bỏ toàn bộ 15 sản phẩm không hợp lệ trong top 15 và ẩn hoàn toàn khối Bán chạy khỏi trang chủ
And: hệ thống tuyệt đối không truy vấn lấy thêm sản phẩm ngoài top 15 (sản phẩm rank 16 không được đưa vào khối Bán chạy)

### AC-26: Bộ sưu tập không được chọn không hiển thị banner
Given: Hè được chọn nhưng trống, Demo có 2 sản phẩm hợp lệ nhưng không được chọn
When: khách mở trang chủ
Then: khối Bộ sưu tập chỉ có banner Hè

### AC-27: Chọn tối đa 3 voucher theo thứ tự
Given: bốn voucher đủ điều kiện có `promotion_id` từ KM-0001 đến KM-0004 có thứ tự lần lượt 2, 1, 1, 3 và cùng giảm 12,50%
When: khách mở trang chủ
Then: thẻ và thanh chỉ hiện ba voucher theo `promotion_id` KM-0002, KM-0003, KM-0001, ghi 12,5%

### AC-28: Xem thêm sản phẩm bán chạy trong tuần
Given: cả 15 hạng tuần đều hợp lệ
When: khách bấm "Xem thêm" ở Bán chạy
Then: mở /products?best_sellers=week với cả 15 sản phẩm trên một trang, không phân trang (UC-11)

### AC-29: Ưu tiên còn hàng trước khi lấy 10 trong top 15
Given: R1–R15 đều hợp lệ, chỉ R2, R7, R15 còn hàng
When: khách mở trang chủ
Then: khối Bán chạy hiện đúng R2, R7, R15, R1, R3, R4, R5, R6, R8, R9

### AC-30: Điều kiện mở trang chủ
Given: UC-20 và UC-25 đã sẵn sàng nhưng UC-24 chưa chạy
When: kiểm tra điều kiện phát hành
Then: chưa mở trang chủ mới cho đến khi cả ba luồng QR hoạt động

### AC-31: Thanh ưu đãi chung
Given: có thẻ mã HE giảm 10% từ 300.000đ và hai ORDER đủ điều kiện giảm 5% từ 200.000đ, 8% từ 400.000đ
When: khách mở từng trang storefront, kể cả FAQ và giỏ hàng
Then: thanh ghi đủ ba mức giảm và ngưỡng tương ứng, kèm HE cho voucher và "tự động áp dụng" cho cả hai ORDER

### AC-32: Ẩn thanh
Given: chỉ có khuyến mãi sản phẩm giảm 10%, không có CODE hay ORDER
When: khách mở trang sản phẩm
Then: không có thanh ưu đãi hay khoảng trống dành cho thanh

### AC-33: ORDER hết lượt
Given: hai ORDER cùng hiệu lực và còn ngân sách, A đã dùng 5/5 lượt, B dùng 4/5
When: khách mở FAQ
Then: thanh chỉ hiện B

### AC-34: ORDER hết ngân sách
Given: ORDER còn 1 lượt, chiến dịch còn 0đ và không có ưu đãi khác
When: khách mở trang chủ
Then: thanh ưu đãi bị ẩn

### AC-35: Biên hiệu lực
Given: một CODE đã chọn và một ORDER cùng bật, còn lượt và ngân sách, hiệu lực từ 00 giờ ngày 25 đến trước 00 giờ ngày 26 tháng 12 năm 2026 giờ Việt Nam
When: tải trang đúng từng mốc
Then: đầu ngày 25 có cả hai trên thanh và một thẻ CODE, đầu ngày 26 không còn thanh hay thẻ

### AC-36: Loại mã không đủ điều kiện
Given: A chưa đặt thứ tự, B đã ngừng, C hết lượt, D hết ngân sách, E hợp lệ, các điều kiện khác đều đạt
When: khách mở trang chủ
Then: thẻ và thanh chỉ có E

### AC-37: Đơn tối thiểu bằng 0
Given: mã HE và một ORDER đều giảm 10% từ 0đ
When: khách xem thẻ và thanh
Then: cả hai nơi ghi 10% và "cho đơn từ 0đ"

### AC-38: Tạm dừng thanh
Given: thanh đang chạy từ trái qua phải
When: khách lần lượt rê chuột vào thanh hoặc đưa focus tới "Xem chi tiết"
Then: chữ dừng tại chỗ trong từng trường hợp và chạy tiếp khi cả chuột và focus đã rời thanh

### AC-39: Giảm chuyển động
Given: thiết bị bật giảm chuyển động và có mã HE
When: khách mở trang chủ
Then: chữ trên thanh đứng yên ngay từ đầu

### AC-40: Mở ưu đãi từ thanh
Given: khách vãng lai đang xem FAQ có thanh ưu đãi
When: bấm "Xem chi tiết"
Then: mở trang ưu đãi UC-43 không yêu cầu đăng nhập

### AC-41: Mở ưu đãi từ banner
Given: khách vãng lai mở trang chủ
When: bấm "Khám phá ngay" trên banner đầu trang
Then: mở trang ưu đãi UC-43

### AC-42: Sao chép mã
Given: khách vãng lai thấy mã HE10 và được phép sao chép
When: bấm "Lưu mã"
Then: bộ nhớ tạm chứa HE10, trang báo đã sao chép, không chuyển trang hay gửi yêu cầu lưu mã lên máy chủ

### AC-43: Sao chép thất bại
Given: trình duyệt chặn sao chép mã HE10
When: khách bấm "Lưu mã"
Then: không hiện thông báo nào, HE10 vẫn hiện và chọn được

### AC-44: Menu storefront
Given: khách mở trang chủ trên máy tính
When: xem header
Then: sau logo chỉ có Đồ bơi nữ, Đồ bơi nam, Trẻ em, Bộ sưu tập, Góc SOBIE theo thứ tự, bên phải là tìm kiếm, Đăng nhập, Đăng ký, yêu thích và giỏ hàng, không có hotline hay Zalo

### AC-45: Lọc giới tính
Given: khối 3 có đúng ba ô nữ, nam và trẻ em
When: chọn từng ô hoặc mục tương ứng trên header
Then: trang sản phẩm chỉ lọc gender tương ứng Nữ, Nam hoặc Trẻ em

### AC-46: Menu bộ sưu tập
Given: danh sách có bộ Hè 2026
When: khách mở menu Bộ sưu tập rồi chọn Hè 2026
Then: trang sản phẩm lọc collection theo tên Hè 2026 đã mã hóa

### AC-47: Gửi tìm kiếm
Given: khách đã mở ô tìm kiếm
When: nhập "áo bơi tay dài" rồi nhấn Enter hoặc bấm nút tìm
Then: trang kết quả UC-11 nhận đúng từ khóa "áo bơi tay dài"

### AC-48: Số lượng theo tài khoản
Given: khách An có 2 sản phẩm yêu thích gồm 1 sản phẩm ngừng bán và 2 dòng giỏ còn bán với số lượng 1 và 3
When: An tải trang chủ
Then: header hiện An, yêu thích 2 và giỏ hàng 4

### AC-49: Giỏ vãng lai
Given: localStorage có 1 dòng còn bán với số lượng 3
When: khách vãng lai mở FAQ
Then: giỏ hàng trên header hiện 3

### AC-50: Thứ tự trên điện thoại
Given: cả 10 khối có dữ liệu
When: khách mở trang chủ trên điện thoại
Then: menu nằm trong nút mở, các khối giữ đúng thứ tự 1 đến 10 như bảng

### AC-51: Số thẻ cùng lúc
Given: khối Bán chạy có 10 sản phẩm
When: khách mở trang trên máy tính
Then: nhìn thấy 5 thẻ đầu cùng lúc

### AC-52: Kéo ngang Bán chạy
Given: có 10 thẻ R1–R10
When: dùng riêng từng cách giữ chuột kéo trái rồi phải, vuốt cảm ứng hoặc điều hướng bàn phím
Then: xem được R10 rồi trở về R1, không mở chi tiết sản phẩm

### AC-53: Bộ có hai sản phẩm
Given: Hè 2026 có đúng hai sản phẩm hợp lệ A và B
When: khách xem bộ này
Then: có banner, nút "Xem bộ sưu tập" và đúng hai thẻ A, B

### AC-54: Mở bộ từ trang chủ
Given: bộ Hè 2026 có một thẻ
When: bấm "Xem bộ sưu tập"
Then: trang sản phẩm lọc collection theo tên Hè 2026 đã mã hóa

### AC-55: Bộ có năm sản phẩm
Given: A–E hợp lệ, A mới nhất nhưng hết hàng, B và C cùng ngày tạo với mã B nhỏ hơn C, D rồi E cũ hơn, B–E còn hàng
When: khách mở trang chủ
Then: thứ tự dưới banner là B, C, D, E

### AC-56: Tên trong banner
Given: ảnh đã ghi Hè 2026 và portal có mô tả "Mẫu hè"
When: khách xem banner
Then: văn bản thay thế là Hè 2026, tên bộ nằm trong ảnh và "Mẫu hè" đè trên ảnh ở vị trí như giao diện trước

### AC-57: Bốn mục cố định
Given: COD và QR đã mở
When: khách xem khối 6
Then: hiện lần lượt giao hàng, chính hãng, đổi trả 7 ngày và thanh toán "Nhiều hình thức"

### AC-58: Thứ tự đánh giá
Given: A–H đang hiển thị, A, B có nhận xét 5 sao, B mới hơn A, C 5 sao mới nhất không nhận xét, D–G có nhận xét 4 sao từ mới tới cũ, H 3 sao, I 5 sao bị ẩn
When: khách xem trang chủ
Then: chỉ có B, A, C, D, E, F theo thứ tự

### AC-59: Kéo ngang Đánh giá
Given: có ba đánh giá hợp lệ A, B, C theo thứ tự
When: khách dùng riêng chuột, cảm ứng hoặc bàn phím để xem tiếp
Then: ban đầu hiện A và B, xem được C mà không mở liên kết

### AC-60: Mã người đánh giá
Given: tài khoản có `account_key` bắt đầu bằng “3f9a1c7e” có một đánh giá 4 sao đang hiển thị
When: khách đọc khối Đánh giá
Then: hiện “3f9a1c7e”, HTML không chứa họ tên hay khóa đầy đủ của người đánh giá

### AC-61: Dữ liệu bán thật
Given: bản demo có 6 đánh giá mẫu và cửa hàng chưa có đánh giá thật
When: triển khai hệ thống bán thật
Then: không nhập 6 đánh giá mẫu và khối Đánh giá bị ẩn

### AC-62: Thứ tự Góc SOBIE
Given: danh sách A–E có B bị ẩn và C thiếu ảnh
When: khách mở trang chủ
Then: chỉ hiện A, C, D theo thứ tự, C dùng ảnh mặc định của Sobie

### AC-63: Mở danh sách bài
Given: trang chủ có 3 bài
When: chọn "Xem tất cả bài viết" hoặc "Góc SOBIE" trên header
Then: cả hai mở cùng danh sách UC-44

### AC-64: Mở bài
Given: bài A đang hiển thị ở Góc SOBIE
When: khách vãng lai chọn A
Then: mở chi tiết A theo UC-44

### AC-65: Lỗi content
Given: cả 10 khối có dữ liệu nhưng facade content báo lỗi
When: khách mở trang chủ
Then: chỉ khối 8 bị ẩn, FAQ nối ngay sau Đánh giá

### AC-66: FAQ dùng chung
Given: UC-13 có đủ ba câu trả lời
When: đối chiếu khối 9 với FAQ
Then: đúng ba câu chọn size, bơi luyện tập thường xuyên và chính sách đổi trả có cùng câu trả lời từng cặp

### AC-67: Footer chung
Given: khách mở trang chủ và trang đăng nhập portal
When: so sánh hai footer
Then: cùng có giới thiệu ngắn kèm Giới thiệu, mạng xã hội, Hỗ trợ khách hàng gồm liên hệ, tra cứu đơn, Bảng size và FAQ, cột Chính sách có liên kết Chính sách và ô nhận ưu đãi

### AC-68: Tra cứu khi chưa đăng nhập
Given: khách vãng lai bấm "Tra cứu đơn hàng" và được yêu cầu đăng nhập storefront
When: đăng nhập thành công bằng tài khoản An
Then: UC-02 đưa khách về danh sách đơn của An theo UC-21

### AC-69: Tra cứu khi có phiên
Given: An đã đăng nhập và có 2 đơn, Bình có 1 đơn
When: An bấm "Tra cứu đơn hàng"
Then: danh sách chỉ có 2 đơn của An

### AC-70: Ô nhận ưu đãi
Given: khách nhập an@example.com ở footer
When: gửi ô nhận ưu đãi
Then: chỉ báo "Tính năng sắp ra mắt", không lưu email và không báo đăng ký thành công

### AC-71: Nhận diện storefront
Given: đã có tài nguyên TT-04 và bảng màu ở BR-008
When: kiểm tra từng trang storefront
Then: header dùng logo màu từ sobie-metadata/logo.png, favicon từ sobie-metadata/favicon.svg trên R2, footer navy có logo trắng và toàn trang dùng bộ màu mới

### AC-72: Giữ nhận diện portal
Given: có giao diện portal trước cập nhật để đối chiếu
When: mở đăng nhập và trang quản trị sau cập nhật
Then: header và bộ màu portal giữ nguyên

### AC-73: Điểm trung bình
Given: A có hai đánh giá hiện 4 và 5 sao, một đánh giá 1 sao bị ẩn, điểm lưu 4,5
When: A xuất hiện ở Bán chạy và trong bộ Hè
Then: cả hai thẻ hiện 4,5 sao

### AC-74: Điểm trống
Given: A chưa có đánh giá, B chỉ có đánh giá ẩn, cả hai có điểm lưu 0
When: khách xem hai thẻ
Then: cả hai để trống điểm sao, không hiện 0

### AC-75: Nút trên thẻ
Given: A còn hàng ở Bán chạy, B hết hàng trong bộ Hè
When: khách xem từng thẻ
Then: cả hai có nút yêu thích, A có nút thêm nhanh, B không có khung thêm nhanh theo UC-18 AC-20

### AC-76: Lỗi thanh
Given: thẻ HE có dữ liệu nhưng Redis thiếu key thanh ưu đãi và DB lỗi khi đọc ORDER
When: khách tải trang chủ
Then: ẩn thanh, thẻ HE và nội dung trang vẫn hiện

### AC-77: Lỗi voucher
Given: cả key thẻ voucher và key thanh đều thiếu, DB lỗi khi đọc voucher HE
When: khách tải trang chủ
Then: ẩn thẻ và thanh thiếu dữ liệu, các khối 3–10 có dữ liệu vẫn hiện

### AC-78: Lỗi đánh giá
Given: Redis thiếu key Đánh giá, facade review lỗi khi đọc DB, các khối khác có dữ liệu
When: khách tải trang chủ
Then: chỉ ẩn khối Đánh giá

### AC-79: Làm mới thanh và đánh giá
Given: Redis có dữ liệu thanh với ORDER A còn 1 lượt và khối Đánh giá có B đang hiện
When: sau lần tải đầu, A hết lượt và B bị ẩn, khách tải lại
Then: lần đầu dùng Redis, sau từng commit xóa key tương ứng, lần sau đọc lại DB và nạp lại cache, không còn A và B

### AC-80: Nạp lại cache
Given: Redis thiếu catalog:products, catalog:taxa và catalog:home_vouchers, DB có 4 mã hợp lệ và 1 bộ Hè có 2 sản phẩm
When: khách mở trang chủ
Then: thử ghi lại cả ba key theo TTL, home_vouchers chứa đủ 4 mã, trang hiện 3 mã và bộ Hè với 2 thẻ

### AC-81: Hoàn ngân sách
Given: mã HE còn lượt, chiến dịch chỉ còn 10.000đ
When: đặt đơn dùng hết ngân sách rồi hủy hoàn đủ ngân sách
Then: sau mỗi commit xóa catalog:home_vouchers, key trang ưu đãi và key thanh ưu đãi, tải lại sau đặt không có HE, sau hủy HE hiện lại trên thanh và thẻ

### AC-82: Cache công khai
Given: khách yêu cầu trang chủ đầy đủ hoặc mảnh HTMX
When: máy chủ trả HTTP 200
Then: có Cache-Control: private, no-cache và Vary: HX-Request, không có ETag

### AC-83: Bài viết đổi thứ tự
Given: cache công khai có bốn bài A, B, C, D theo thứ tự
When: Nhân viên đưa D lên đầu và lưu thành công
Then: content xóa cache sau commit, lần tải trang chủ kế tiếp hiện D, A, B

### AC-84: Làm mới điểm sao
Given: thẻ A trong bộ Hè có điểm 4,5 từ hai đánh giá 4 và 5 sao
When: Nhân viên ẩn đánh giá 4 sao
Then: điểm lưu đổi thành 5,0 trong cùng transaction, sau commit xóa catalog:products, key trang ưu đãi có A và key khối Đánh giá, tải lại thẻ hiện 5,0 sao

### AC-85: Hết lượt voucher
Given: mã HE còn một lượt và chiến dịch đủ ngân sách
When: khách dùng lượt cuối rồi hủy đơn được hoàn lượt
Then: sau mỗi commit xóa catalog:home_vouchers, key trang ưu đãi và key thanh ưu đãi, tải lại sau đặt không có HE, sau hủy có lại HE

### AC-86: Dự phòng khi hạng bị hỏng
Given: Redis có dữ liệu xếp hạng không đọc được, DB có hai sản phẩm hợp lệ bán 5 và 3 chiếc trong 168 giờ từ các đơn giao thành công
When: khách tải trang chủ
Then: reporting tính lại từ DB, sản phẩm bán 5 chiếc đứng trước, request không ghi key xếp hạng

### AC-87: Chỉ có ưu đãi hóa đơn
Given: không có mã được chọn, có một ORDER hợp lệ giảm 5% từ 100.000đ
When: khách tải trang chủ
Then: thanh hiện 5% từ 100.000đ kèm "tự động áp dụng", khối thẻ bị ẩn

### AC-88: Gợi ý trên header
Given: “áo bơi” khớp danh mục “Áo bơi nữ”, bộ sưu tập “Áo bơi hè” và 9 sản phẩm theo UC-11
When: khách gõ “áo bơi” rồi ngừng 1 giây
Then: phía trên hiện 2 tên khớp, mỗi dòng có biểu tượng tìm kiếm. Phía dưới, “Sản phẩm gợi ý” có 8 sản phẩm trên một hàng ngang, mỗi sản phẩm có ảnh, tên và giá
And: kéo chuột hoặc lướt ngón tay chỉ cuộn ngang, bấm sản phẩm đầu mở chi tiết, bấm “Áo bơi hè” mở kết quả cho “Áo bơi hè”

### AC-89: Đổi từ khóa
Given: gợi ý cho "áo" chưa về, "áoxyz" không khớp sản phẩm nào
When: khách gõ tiếp thành "áoxyz" không có kết quả và ngừng 1 giây
Then: hiện "Không tìm thấy sản phẩm phù hợp", bỏ kết quả trả muộn của "áo"

### AC-90: Lỗi tải gợi ý
Given: khách đã mở ô tìm
When: tải gợi ý cho “bơi” bị lỗi
Then: ẩn phần gợi ý, nhấn Enter vẫn mở kết quả cho “bơi”

### AC-91: Nạp lại đánh giá
Given: Redis có khối Đánh giá với một nhận xét A 4 sao
When: khách gửi B 5 sao, Nhân viên ẩn rồi hiện lại B, trang chủ được tải lại sau từng lần
Then: mỗi lần commit đều xóa key khối Đánh giá, thứ tự lần lượt là B và A, chỉ A, rồi B và A

### AC-92: Banner không có mô tả
Given: bộ Hè có ảnh và không có mô tả
When: Nhân viên đổi tên thành Hè 2027 mà không chọn ảnh mới
Then: lưu thành công, không nhắc đổi ảnh, trang chủ giữ ảnh cũ và để trống phần mô tả

### AC-93: Mở khung khi ô trống
Given: có 10 sản phẩm bán chạy tuần và 3 sản phẩm khớp “bikini”
When: khách mở khung lần đầu rồi tìm “bikini” và mở lại khung với ô trống
Then: lần đầu không có từ khóa và hiện 8 sản phẩm bán chạy, lần sau hiện “bikini” và 3 sản phẩm khớp

### AC-94: Lịch sử tìm kiếm
Given: khách lần lượt gửi “áo”, “quần”, “mũ”, “kính”, “váy”, “bikini”, “mũ”, rồi gửi ô trống. “mũ” không khớp sản phẩm nào
When: khách mở lại khung với ô trống
Then: chỉ lưu và hiện “mũ”, “bikini”, “váy” theo thứ tự này, không có phần “Sản phẩm gợi ý”
And: nếu không dùng được `localStorage`, không hiện từ khóa và vẫn hiện sản phẩm bán chạy trong tuần

## Dependencies
- **Upstream Services & UC:**
  - Module `catalog` (UC-14, UC-15, UC-16, UC-17): Cung cấp thông tin sản phẩm (Đang bán/Ngừng bán), danh sách biến thể, giá bán theo size (`variant_sell_price > 0`), tồn kho biến thể (`variant_quantity`, xác định nhãn "Hết hàng"; cập nhật qua facade catalog bởi UC-19, UC-22, UC-34, UC-35 và UC-20, UC-24 ở giai đoạn 2), danh mục, bộ sưu tập và bộ ảnh gallery.
  - Module `reporting` (Service tổng hợp bán chạy): Cung cấp tác vụ định kỳ 10 phút tính top 15 sản phẩm bán chạy trong 168 giờ gần nhất và ghi vào Redis (phân biệt với UC-37 Xem dashboard vốn tính theo kỳ báo cáo và chỉ tính đơn giao thành công).
  - Module `promotion` (UC-28, UC-29, UC-30, UC-31): khuyến mãi sản phẩm, hóa đơn, voucher và ngân sách.
  - Module `review` ([UC-46](../review/UC-46-review-product.md), [UC-47](../review/UC-47-moderate-reviews.md)): đánh giá công khai và cập nhật điểm.
  - Module `content` ([UC-44](../content/UC-44-view-articles.md), [UC-45](../content/UC-45-manage-articles.md)): danh sách bài công khai.
  - QR: [UC-20](../ordering/UC-20-place-order-qr.md), [UC-24](../ordering/UC-24-auto-cancel-overdue-qr-order.md), [UC-25](../payment/UC-25-confirm-bank-transfer.md).
  - Module `ordering` (UC-19, UC-22 và UC-20 ở giai đoạn 2): Nguồn dữ liệu đơn hàng và trạng thái đơn phục vụ tác vụ tính bán chạy của module `reporting`.
  - Module `shipping` (UC-36): Cung cấp trạng thái giao hàng phục vụ loại trừ đơn giao không thành công cho tác vụ của module `reporting`.
- **Downstream UC:**
  - [UC-02](../identity/UC-02-login.md) và [UC-21](../ordering/UC-21-track-order.md) khi tra cứu đơn hàng.
  - [UC-43](../promotion/UC-43-view-offers-page.md) và [UC-44](../content/UC-44-view-articles.md).
  - UC-10 Xem sản phẩm theo danh mục
  - UC-11 Tìm kiếm sản phẩm
  - UC-12 Xem chi tiết sản phẩm
  - UC-13 Xem trang giới thiệu, chính sách, FAQ
  - UC-18 Quản lý giỏ hàng
  - UC-38 Quản lý danh sách yêu thích
- **External Systems:**
  - Redis: dữ liệu công khai và top 15 bán chạy (TTL 30 phút cho bảng xếp hạng).
  - R2: logo, favicon và ảnh.

## Notes
- Mọi lời gọi liên module qua `facade`. Chỉ cache dữ liệu công khai. HTML storefront công khai render mỗi request, trả `Cache-Control: private, no-cache`, `Vary: HX-Request`, không có `ETag`.
- Sản phẩm dưới banner lấy từ `catalog:products`, banner và thứ tự bộ từ `catalog:taxa`. Khi thiếu hoặc hỏng key catalog, đọc PostgreSQL, thử ghi lại với TTL tương ứng và dùng dữ liệu vừa đọc.
- `catalog:home_vouchers` lưu mọi mã đủ điều kiện theo thứ tự trang chủ rồi `promotion_id`, chỉ giới hạn 3 khi hiển thị. TTL tới mốc bắt đầu/kết thúc gần nhất, tối thiểu 1 giây, tối đa 1 giờ. Giữ quy tắc DEL sau commit của UC-30. Đặt hoặc hủy đơn làm đổi lượt voucher hoặc ngân sách thì xóa key sau commit. Đổi ngân sách thì xóa thêm `catalog:products`.
- Thanh ưu đãi lấy cả voucher và ORDER qua Redis theo cơ chế cache-aside của UC-43. Sau commit, xóa key thanh khi tạo hoặc ngừng chiến dịch, voucher hoặc ORDER, đổi thứ tự voucher trang chủ, đặt hoặc hủy đơn làm đổi lượt hoặc ngân sách. Thay đổi sản phẩm liên quan thì xóa key trang ưu đãi sau commit.
- Khối Đánh giá đọc qua Redis theo cùng cơ chế, lấy dữ liệu qua `facade` của `review`. Xóa key khối sau commit khi có đánh giá mới hoặc Nhân viên ẩn hay hiện lại đánh giá. UC-46 và UC-47 cập nhật điểm qua `facade` của `catalog` cùng transaction với thay đổi đánh giá và làm mới `catalog:products` sau commit.
- Key thanh và khối Đánh giá có TTL 5 phút, rút ngắn theo mốc chiến dịch như UC-43. Mọi key catalog hiện có đều thử lại tối đa 3 lần nếu xóa lỗi.
- Developer sẽ xem vị trí mô tả banner trên giao diện thực tế rồi điều chỉnh sau.
- `content` cache danh sách bài công khai và xóa cache sau khi commit thay đổi nội dung, trạng thái hoặc thứ tự.
- Khối bán chạy theo BR-002 Constraints (cập nhật 29/11/2026):
  - Tác vụ nền chạy mỗi 10 phút thuộc module `reporting` tính top 15 sản phẩm theo tổng số lượng bán (cộng dồn mọi biến thể). Chỉ tính đơn chuyển sang "Giao thành công" trong 168 giờ tính lùi từ thời điểm tác vụ tính (UTC). Ghi vào Redis (TTL 30 phút, chỉ lưu `product_id` và số lượng bán).
  - Khi bằng số lượng bán, ưu tiên sản phẩm có đơn giao thành công gần nhất. Nếu vẫn bằng nhau, sắp theo `product_id` tăng dần.
  - Khi render trang chủ, module `catalog` đọc top 15 từ Redis. Module `catalog` kiểm tra trạng thái sản phẩm cha (`product_status = ACTIVE`) và tập biến thể hợp lệ (`variant_sell_price > 0`) hiện hành trực tiếp từ cơ sở dữ liệu. Nhờ đó, việc loại bỏ sản phẩm không hợp lệ diễn ra ngay lập tức tại thời điểm render mà không phụ thuộc vào việc xóa key `catalog:products` ở Redis có thành công hay không (đã chốt 23/11/2026).
  - `catalog` gọi `facade` của module `promotion` để lấy giá khuyến mãi theo sản phẩm, và kết hợp thông tin sản phẩm trong module `catalog` (tên, ảnh, giá theo size, tồn kho biến thể `variant_quantity`). Hệ thống lọc bỏ các sản phẩm Ngừng bán (INACTIVE) hoặc không còn biến thể có giá > 0 rồi ưu tiên còn hàng và lấy tối đa 10 sản phẩm hợp lệ trong top 15. Nếu còn 1–9 sản phẩm thì hiển thị số còn lại. Nếu còn 0 sản phẩm thì ẩn khối.
  - Xử lý fallback: Nếu Redis trống, dữ liệu cache không hợp lệ hoặc gặp sự cố kết nối, `catalog` gọi `facade` của module `reporting` để tính toán danh sách bán chạy trực tiếp từ Database, gọi `facade` của `promotion` tương ứng; tồn kho đọc từ `catalog.variant` trong module catalog. Tuyệt đối không đọc trực tiếp bảng cơ sở dữ liệu của module khác.
  - Nhánh dự phòng của khối Bán chạy chỉ đọc DB. Tác vụ định kỳ ghi key xếp hạng.
- Trang chủ lấy tối đa 10 sản phẩm từ top 15 của 168 giờ gần nhất. Dashboard (UC-37) lấy top 10 theo kỳ báo cáo (tháng hoặc khoảng ngày chọn). Cả hai dùng thời điểm đơn chuyển sang "Giao thành công".
- Tập biến thể và hiển thị thẻ sản phẩm (đã chốt 23/11/2026):
  - Sản phẩm cha ở trạng thái `ACTIVE` nhưng không còn biến thể nào có giá > 0 sẽ bị tạm ẩn khỏi các khối danh sách trên trang chủ; trạng thái sản phẩm trong DB không đổi; lọc trước khi giới hạn số lượng (4 cho mỗi bộ sưu tập, 10 cho Bán chạy) để bù suất bằng sản phẩm hợp lệ tiếp theo.
  - Sản phẩm không tự ẩn chỉ vì mọi biến thể hết tồn kho (vẫn hiển thị bình thường kèm nhãn "Hết hàng").
  - Giá bán trên thẻ là mức giá dương thấp nhất trong các size, bất kể tồn kho.
  - Khi đủ ngân sách theo AC-BUDGET, khuyến mãi theo sản phẩm tính trên giá thấp nhất này: `min_price * (100 - promotion_discount_percent) / 100`, làm tròn theo `ROUND_HALF_UP` thành số nguyên VND.
  - Ảnh đại diện lấy ảnh có `gallery_order_no = 1` trong `catalog.gallery`; nếu sản phẩm chưa có ảnh thì hiển thị ảnh mặc định (placeholder).
  - Nhãn "Hết hàng" hiển thị khi mọi size có giá hợp lệ đều hết tồn.
- Out of Scope (BR-GIAIDOAN1): Mega menu.

### Quyết định đã chốt
- Khối Bán chạy tính theo tổng số lượng bán của mỗi sản phẩm. Chỉ tính đơn chuyển sang "Giao thành công" trong 168 giờ gần nhất (UTC) theo thời điểm chuyển trạng thái. Khi bằng số lượng, ưu tiên sản phẩm có đơn giao thành công gần nhất, rồi `product_id` tăng dần (đã chốt 29/11/2026).
- Bán chạy lấy tối đa 10 trong top 15, ưu tiên còn hàng, máy tính hiện 5 cùng lúc. Trang tuần tối đa 15. Mọi bộ đã chọn xếp dọc, mỗi bộ tối đa 4 sản phẩm (đã chốt 25/12/2026).
- Trang chủ gồm 10 khối theo BR-008, mở cùng hoặc sau QR. Thanh ưu đãi và thẻ dùng chung tối đa 3 mã, "Lưu mã" chỉ sao chép. Header, footer và nhận diện dùng chung storefront, đăng nhập portal dùng footer mới (đã chốt 25/12/2026).
- Thẻ có điểm trung bình, yêu thích và thêm nhanh. Khối Đánh giá lấy tối đa 6 đánh giá từ 4 sao, Góc SOBIE lấy 3 bài đầu và FAQ dùng chung nội dung với UC-13 (đã chốt 25/12/2026).
- Tập biến thể tính giá thẻ và tồn kho chỉ gồm size có giá bán dương.
- Tạm ẩn sản phẩm cha: Sản phẩm cha `ACTIVE` không còn biến thể có giá > 0 thì tạm ẩn khỏi các khối trang chủ, không đổi trạng thái DB; lọc trước khi áp giới hạn số lượng để bù suất bằng sản phẩm hợp lệ tiếp theo; không tự ẩn khi hết tồn kho (đã chốt 23/11/2026 theo UC-10-Q11 & UC-14-Q10).
- Quy chuẩn thẻ sản phẩm: Giá sau khuyến mãi làm tròn VND nguyên (`ROUND_HALF_UP`); ảnh đại diện lấy `gallery_order_no = 1` hoặc placeholder (đã chốt 22/11/2026).
- Trang ưu đãi thuộc module `promotion` (GD-80, đã chốt 26/12/2026).
- Điểm trung bình lưu và hiện một chữ số thập phân, làm tròn `ROUND_HALF_UP` (GD-101, đã chốt 26/12/2026).
- GD-105 đã được thay bởi GD-148.
- Với mọi khách, UC-09 và UC-12 chỉ hiện 8 ký tự đầu của `account_key` người đánh giá, ví dụ “3f9a1c7e”. HTML công khai không chứa họ tên hay `account_key` đầy đủ của người đánh giá. Portal UC-47 vẫn hiện họ tên đầy đủ. Thay GD-105 và GD-67. (GD-148, đã chốt 26/12/2026)
- Sau 1 giây ngừng gõ, hiện danh mục, bộ sưu tập và sản phẩm khớp trong khung tìm kiếm. (GD-109, đã chốt 26/12/2026)
- Khung tìm kiếm có từ khóa chọn nhanh và tối đa 8 sản phẩm cuộn ngang. Ô trống dùng lịch sử tìm kiếm hoặc sản phẩm bán chạy trong tuần. (GD-144, đã chốt 26/12/2026)
- Trang tuần hiện tối đa 15 sản phẩm, không phân trang (GD-110, đã chốt 26/12/2026).
- Thẻ và thanh chỉ hiện voucher dùng được, tự ẩn khi hết lượt, hết hạn, ngừng hoặc hết ngân sách (GD-121, đã chốt 26/12/2026).
- Thanh lấy voucher và ORDER qua Redis, cả Redis và DB lỗi thì ẩn thanh (GD-122, đã chốt 26/12/2026).
- Khối Đánh giá dùng Redis, xóa key khi tạo, ẩn hoặc hiện lại đánh giá, lỗi chỉ ẩn khối (GD-123, đã chốt 26/12/2026).
- Sao chép lỗi giữ mã, không thông báo (GD-124, đã chốt 26/12/2026).
- Mô tả hiện đè trên ảnh banner, tên bộ nằm trong ảnh (GD-125, đã chốt 26/12/2026).
- Ghi cả "cho đơn từ 0đ" (GD-126, đã chốt 26/12/2026).
- Giữ liên kết Giới thiệu, FAQ và Chính sách ở footer (GD-127, đã chốt 26/12/2026).
- Đổi tên bộ không cần thay ảnh (GD-128, đã chốt 26/12/2026).

- Key thanh ưu đãi và khối Đánh giá có TTL 5 phút hoặc ngắn hơn theo mốc chiến dịch. Thử lại xóa tối đa 3 lần cho mọi key catalog hiện có. (GD-145, đã chốt 26/12/2026)
- Hiện tối đa 3 từ khóa chọn nhanh. Khi khách gửi tìm kiếm có nội dung, `localStorage` giữ 3 từ khóa gần nhất, đưa từ trùng lên đầu. Nếu không dùng được `localStorage`, coi như khách mới. Khi ô trống mà từ khóa gần nhất không khớp sản phẩm nào, ẩn phần “Sản phẩm gợi ý”, chỉ hiện từ khóa. (GD-152, đã chốt 26/12/2026)

Không còn giả định chờ duyệt.

## History
- v1 (2026-11-15): initial
- v2 (2026-11-21): theo BR-GIAIDOAN1 v20 — thêm khối bán chạy (bước 2, AC-7 → AC-11); ghi chiến lược cache
- v3 (2026-11-21): theo BR-GIAIDOAN1 v22 — HTML trang chủ không còn `public, max-age=60`; trả `private, no-cache` + `ETag`, chỉ cache dữ liệu ở Redis (Notes)
- v4 (2026-11-21): theo BR-GIAIDOAN1 v23 — bỏ `ETag` (Notes)
- v5 (2026-11-22): chốt toàn bộ giả định UC-09-Q1 → UC-09-Q4: quy cách khối Hàng mới (8 SP), khối Bộ sưu tập (4 SP/BST), tie-breaker và trạng thái đơn tính bán chạy (loại hủy và giao không thành công), ranh giới reporting/catalog, fallback Redis, quy cách thẻ giá min và ảnh đại diện, bổ sung AC-12 → AC-18.
- v6 (2026-11-22): rà soát theo chỉ đạo coordinator: tinh chỉnh Dependencies tách khỏi UC-37, làm rõ ranh giới gọi service công khai (reporting/promotion/inventory) trong Notes fallback, bổ sung kịch bản tie-breaker theo product_id (AC-13), chuẩn hóa điều kiện 168 giờ UTC & đọc sau khi cache ở các AC bán chạy, bổ sung AC-18 (ảnh placeholder), AC-20 → AC-22 (điều hướng).
- v7 (2026-11-23): đồng bộ theo quyết định developer duyệt tại Codex (UC-10-Q9/Q10/Q11 & UC-14-Q10): chuẩn hóa tập biến thể tính giá thẻ (ACTIVE, giá > 0), điều kiện nhãn Hết hàng (ACTIVE có giá > 0 và tồn kho > 0), quy tắc tạm ẩn sản phẩm cha không còn biến thể hợp lệ và bù suất trước khi giới hạn, kiểm tra trạng thái hiện hành từ DB cho top 15 bán chạy không phụ thuộc version cache, bổ sung AC-23 → AC-25 (tổng cộng 25 AC).
- v8 (2026-11-29): khối Bán chạy lấy tối đa 4 sản phẩm hợp lệ trong top 15 và chỉ tính đơn chuyển sang "Giao thành công" trong 168 giờ gần nhất. Cập nhật tiêu chí phụ và AC tương ứng.
- v9 (2026-11-30): cập nhật điều hướng các ô Đồ bơi theo giới tính và loại Phụ kiện. Hai liên kết "Xem tất cả sản phẩm" mở trang tìm kiếm với sắp xếp mặc định Mới nhất (dev chốt).
- v10 (2026-12-03): cập nhật liên kết danh mục, bộ sưu tập, giới tính và phụ kiện sang trang tìm kiếm với tên đã mã hóa.
- v11 (2026-12-03): lấy dữ liệu sản phẩm, banner và voucher thực theo Lượt C. Cập nhật AC-6, AC-16, AC-24 và thêm AC-26–28.
- v12 (2026-12-06): ưu tiên còn hàng trong Hàng mới và Bán chạy, lấy tối đa 5 banner theo vị trí Nhân viên chọn. Cập nhật AC-10, AC-15, AC-16, AC-24–26 và thêm AC-29.
- v12 (2026-12-03): đồng bộ cache Khám phá thêm, banner và voucher trang chủ với Lượt D. Cập nhật AC-19.
- v13 (2026-12-03): đưa thêm nhanh từ thẻ trang chủ vào phạm vi theo UC-18 1a (Lượt E).
- v14 (2026-12-04): khung trượt bộ sưu tập tự chuyển sau 5 giây (Lượt I).
- v15 (2026-12-06): tồn kho đọc từ `catalog.variant.variant_quantity` ngay trong module catalog, bỏ `inventory.stock` và lời gọi service inventory (Main Flow nhãn Hết hàng, AC liên quan, Dependencies, Notes).
- v16 (2026-12-10): Ba ô Đồ bơi lọc theo giới tính. Ô Danh mục mở trang tìm kiếm không lọc. Quyết định này thay thế quy tắc 06/12/2026 về sản phẩm thuộc 0..N danh mục.
- v17 (2026-12-25): Cập nhật bố cục, nhận diện, điều hướng, ưu đãi, sản phẩm, đánh giá, bài viết và FAQ theo BR-GIAIDOAN2. Bỏ AC-15, AC-20 và thêm AC-30–87.
- v18 (2026-12-25): Bộ màu theo bảng màu đã chốt ở BR-008, thay cho TT-05. Không đổi luồng.
- v19 (2026-12-26): cập nhật header, ưu đãi, banner, trang tuần, đánh giá và cache.
- v20 (2026-12-26): Cập nhật khung tìm kiếm và lịch sử từ khóa. Cập nhật cách hiện người đánh giá công khai.
- v21 (2026-12-26): Chốt 3 từ khóa, ẩn phần gợi ý khi từ khóa gần nhất không khớp.
- v22 (2026-12-26): xóa thêm `catalog:products` khi đơn làm đổi ngân sách chiến dịch, khớp UC-19 đến UC-24.
- v23 (2026-12-27): khối Góc SOBIE dùng ảnh mặc định riêng của bài viết (GD-166).

### AC-BUDGET — Tag khuyến mãi theo size và ngân sách

Thẻ sản phẩm chỉ bật tag khi có ít nhất một size có giá dương và đủ ngân sách giảm một đơn vị theo khuyến mãi đang có hiệu lực. So sánh số dư với chênh lệch giữa giá gốc và giá sau giảm đã làm tròn. Giá cơ sở vẫn là giá thấp nhất trong các size có giá dương. Nếu không có size đủ điều kiện ở giá này nhưng size khác đủ, hiện “Giảm theo size” cùng giá gốc, không gạch giá. Tồn kho không ảnh hưởng đến giá giảm trên thẻ. Sản phẩm hết hàng vẫn hiện nhãn “Hết hàng” và không cho thêm nhanh. Không đổi quy tắc sắp xếp, lọc size hoặc nhãn hết hàng.

Với S giá 20.000 ₫ và L giá 40.000 ₫, giảm 50%, kiểm tra các trường hợp sau.

| Tồn S / L | Số dư | Kết quả trên thẻ |
|---|---:|---|
| 1 / 1 | 10.000 ₫ | Giá 10.000 ₫ và tag -50% |
| 1 / 1 | 9.999 ₫ | Giá gốc, không tag |
| 0 / 1 | 10.000 ₫ | Giá 10.000 ₫ và tag -50% |
| 0 / 1 | 20.000 ₫ | Giá 10.000 ₫ và tag -50% |
| 0 / 0 | 20.000 ₫ | Giá 10.000 ₫, tag -50% và nhãn hết hàng |
| 0 / 0 | 9.999 ₫ | Giá gốc, chỉ nhãn hết hàng |

Sau khi đặt hoặc hủy đơn làm thay đổi ngân sách, lần tải kế tiếp phải phản ánh số dư mới kể cả khi số dư vẫn dương và đơn dùng ưu đãi khác cùng chiến dịch.

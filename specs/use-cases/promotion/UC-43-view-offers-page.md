# UC-43: Xem trang ưu đãi

## Metadata
- **ID:** UC-43
- **Module:** promotion
- **Liên quan tới BR:** BR-012 (BR-GIAIDOAN2)
- **Phạm vi:** Giai đoạn 2
- **Status:** draft

## Actor
Khách vãng lai, Khách hàng

## Trigger
Khách bấm "Xem chi tiết" trên thanh ưu đãi, bấm "Khám phá ngay" trên banner đầu trang chủ (UC-09) hoặc mở trực tiếp trang ưu đãi.

## Preconditions
- Website đang hoạt động. Khách không cần đăng nhập.

## Main Flow
1. Hệ thống hiển thị header, thanh ưu đãi và footer chung theo UC-09. HTML trả `Cache-Control: private, no-cache`, không có `ETag`.
2. Module `promotion` đọc key trang ưu đãi qua Redis theo cơ chế cache-aside ở Notes. Khi lấy dữ liệu từ PostgreSQL, lấy thông tin sản phẩm qua `facade` của `catalog`.
3. Ẩn chiến dịch và ưu đãi đã ngừng. Voucher và khuyến mãi theo hóa đơn hết lượt, hết hạn hoặc thuộc chiến dịch hết ngân sách vẫn hiện mờ với nhãn "Đã hết". Thẻ sản phẩm áp dụng 6b.
4. Xếp chiến dịch theo thứ tự Nhân viên đặt ở portal (UC-28). Chiến dịch bắt đầu, kết thúc hay hết ngân sách vẫn giữ nguyên vị trí. Mỗi chiến dịch hiện tên, mô tả nếu có và khoảng ngày áp dụng. Chiến dịch sắp diễn ra ghi rõ ngày bắt đầu.
5. Hiện hết, không phân trang. Mục "Đã hết" giữ nguyên vị trí. Thứ tự từng loại như sau. Voucher và khuyến mãi theo hóa đơn ghi phần trăm giảm và "cho đơn từ …", kể cả "cho đơn từ 0đ".
   - **Voucher:** Chỉ đưa vào trang các mã có thứ tự trang chủ (UC-30), kể cả mã sắp diễn ra. Không giới hạn 3 mã. Xếp theo thứ tự trang chủ rồi `promotion_id` tăng dần. Thẻ hiện mã và nút "Lưu mã". Mục "Đã hết" không có nút này. Mã không có thứ tự không được xuất hiện ở bất cứ đâu trong HTML, kể cả dữ liệu nhúng.
   - **Khuyến mãi theo hóa đơn:** Ghi "Tự động áp dụng", không có nút "Lưu mã". Xếp theo đơn tối thiểu rồi `promotion_id` tăng dần.
   - **Sản phẩm:** Chỉ lấy sản phẩm Đang bán có biến thể giá > 0. Xếp còn hàng trước, sau đó theo `product_created_at DESC, product_id ASC`. Thẻ theo UC-09 có tên, ảnh đại diện hoặc ảnh mặc định, yêu thích, thêm nhanh và điểm trung bình của các đánh giá đang hiển thị. Hiện điểm đã lưu với một chữ số thập phân, để trống nếu bằng 0. Nếu mọi size có giá dương đều hết hàng, hiện "Hết hàng" và không có khung thêm nhanh (UC-18 AC-20).
6. Với chiến dịch đang diễn ra, lấy giá gốc thấp nhất trong các size có giá dương, kể cả size hết hàng. Theo AC-BUDGET của UC-09, xét từng size bằng cách so số dư với giá gốc trừ giá sau giảm một đơn vị đã làm tròn `ROUND_HALF_UP` về VND nguyên. Nếu đủ ở giá thấp nhất, hiện giá gốc, giá sau giảm và nhãn giảm. Nếu chỉ đủ ở size khác, giữ giá gốc không gạch và ghi "Giảm theo size". Nếu không đủ ở bất kỳ size nào, chỉ hiện giá gốc, không gắn nhãn giảm.
7. Khách bấm "Lưu mã". Trình duyệt sao chép nguyên mã vào bộ nhớ tạm và báo đã sao chép, không chuyển trang, không yêu cầu đăng nhập và không gửi mã lên máy chủ.

## Alternative Flows
- **4a. Mốc hiệu lực:** Lưu UTC, hiển thị theo `Asia/Ho_Chi_Minh`. Chiến dịch đang diễn ra khi `start <= now < end`. Mốc bắt đầu là 00:00 ngày đầu. Ngày kết thúc hiển thị là ngày cuối còn hiệu lực, mốc hết hiệu lực là 00:00 ngày kế tiếp.
- **5a. Không có nội dung:** Ẩn từng phần trống. Ẩn chiến dịch không còn phần nào. Nếu không còn chiến dịch để hiện, báo "Hiện chưa có ưu đãi".
- **6a. Chiến dịch sắp diễn ra:** Thẻ hiện giá gốc kèm phần trăm giảm và ngày bắt đầu, ví dụ "Giảm 10% từ 01/01". Chưa hiện giá sau giảm.
- **6b. Sản phẩm hết khuyến mãi:** Chỉ hiện giá gốc. Thẻ không làm mờ và không có nhãn "Đã hết".
- **7a. Chọn sản phẩm:** Bấm thẻ mở UC-12. Yêu thích theo UC-38, thêm nhanh theo UC-18. Khách vãng lai bấm tim thì sau đăng nhập quay lại trang ưu đãi.
- **7b. Nhập mã sớm:** Khách nhập mã trước ngày bắt đầu thì UC-31 E2 báo "Mã chưa có hiệu lực".

## Exceptions
- **E1. Không tải được ưu đãi:** Redis không có dữ liệu hoặc bị lỗi và PostgreSQL cũng lỗi thì hiện trang lỗi chung của hệ thống.
- **E2. Sao chép thất bại:** Không báo gì, kể cả thông báo đã sao chép. Mã vẫn hiện trên thẻ.

## Postconditions
- Xem trang và sao chép mã không thay đổi dữ liệu nghiệp vụ. Hệ thống không lưu mã vào tài khoản, không tạo chiến dịch mặc định.

## Acceptance Criteria

### AC-1: Truy cập công khai
Given: Khách vãng lai thấy thanh ưu đãi và banner trang chủ
When: khách lần lượt bấm "Xem chi tiết", "Khám phá ngay" và mở trực tiếp
Then: cả ba cách đều mở cùng trang ưu đãi có header, thanh ưu đãi và footer theo UC-09, không qua đăng nhập

### AC-2: Thứ tự chiến dịch
Given: Nhân viên xếp CD-0003, CD-0001, CD-0002. Ngày 25/12, CD-0003 chưa bắt đầu, CD-0001 đang diễn ra, CD-0002 kết thúc hết ngày 25/12, mỗi chiến dịch có một mã công khai
When: khách mở trang ngày 25/12 và ngày 26/12
Then: cả hai lần đều hiện CD-0003, CD-0001, CD-0002, mỗi mã nằm đúng chiến dịch
And: ngày 26/12 CD-0002 hiện mờ với nhãn "Đã hết"

### AC-3: Thông tin chiến dịch
Given: chiến dịch "Đầu năm" có mô tả "Tuần đầu tháng", hiệu lực 01–07/01/2027 và chỉ có mã TET10 công khai
When: khách mở trang ngày 31/12/2026
Then: hiện tên, mô tả, ngày bắt đầu 01/01/2027, ngày cuối 07/01/2027 và mã TET10, ẩn phần hóa đơn và sản phẩm

### AC-4: Mốc bắt đầu
Given: CD-0001 có mã TET10 công khai và bắt đầu 01/01/2027
When: khách tải lại lúc 00:00 ngày 01/01/2027 theo `Asia/Ho_Chi_Minh`
Then: CD-0001 chuyển từ sắp diễn ra sang đang diễn ra

### AC-5: Ngày cuối còn hiệu lực
Given: CD-0001 chạy từ 01 đến hết 07/01/2027 và còn mã công khai
When: khách mở trang lúc 00:00 và 23:59:59 ngày 07/01 theo giờ Việt Nam
Then: cả hai lần CD-0001 vẫn đang diễn ra

### AC-6: Mốc hết hiệu lực
Given: CD-0001 có mã TET10 công khai, chưa ngừng, kết thúc hết ngày 07/01/2027
When: khách tải lại đúng 00:00 ngày 08/01 theo giờ Việt Nam
Then: CD-0001 vẫn hiện, TET10 mờ với nhãn "Đã hết"

### AC-7: Ngừng chiến dịch
Given: CD-0002 vừa bị ngừng khi còn 2 ngày hiệu lực và 1 voucher công khai
When: khách mở trang ưu đãi
Then: không hiện CD-0002 hoặc voucher của chiến dịch

### AC-8: Hết ngân sách
Given: CD-0003 đã dùng đủ 500.000đ trên hạn mức 500.000đ, mã HE10 còn 1 lượt và có thứ tự 1
When: khách mở trang ưu đãi
Then: CD-0003 vẫn hiện, HE10 mờ với nhãn "Đã hết" và không có trên thanh

### AC-9: Bảo mật mã không có thứ tự
Given: RIENG10 không có thứ tự, CHUNG10 có thứ tự 1, cả hai cùng chiến dịch đang hiệu lực, còn lượt và ngân sách
When: khách xem trang và kiểm tra toàn bộ HTML
Then: chỉ hiện CHUNG10, chuỗi RIENG10 không có trong HTML kể cả thanh ưu đãi và dữ liệu nhúng

### AC-10: Hơn 3 voucher
Given: cùng chiến dịch có 4 voucher đủ điều kiện KM-0001 đến KM-0004 với thứ tự lần lượt 3, 2, 2, 1
When: khách mở trang ưu đãi
Then: hiện cả 4 thẻ không phân trang theo thứ tự KM-0004, KM-0002, KM-0003, KM-0001

### AC-11: Hết lượt hoặc đã ngừng
Given: CD-0004 chỉ có mã A10 có thứ tự 1, đã dùng 5/5 lượt, ORDER đã dùng 1/1 lượt và mã B10 đã ngừng
When: khách mở trang ưu đãi
Then: CD-0004 vẫn hiện, A10 và ORDER mờ với nhãn "Đã hết", không hiện B10

### AC-12: Thứ tự ưu đãi hóa đơn
Given: KM-0001, KM-0002, KM-0003 cùng chiến dịch giảm 10% cho đơn từ 500.000đ, 300.000đ, 300.000đ
When: khách mở trang ưu đãi
Then: hiện KM-0002, KM-0003 rồi KM-0001, mỗi mục ghi đúng ngưỡng, 10% và "Tự động áp dụng", không có "Lưu mã"

### AC-13: Đơn tối thiểu 0đ
Given: voucher A10 và ORDER đều giảm 10% từ 0đ
When: khách mở trang ưu đãi
Then: cả hai mục hiện 10% và "cho đơn từ 0đ"

### AC-14: Giá đang giảm
Given: A Đang bán, giá 300.000đ, tồn 1, điểm 4,5, giảm 10%, ngân sách còn 30.000đ
When: khách mở trang ưu đãi
Then: thẻ A hiện giá gốc 300.000đ, giá sau giảm 270.000đ, nhãn -10%, 4,5 sao, yêu thích và thêm nhanh

### AC-15: Ngân sách thay đổi
Given: S giá 20.000đ hết hàng, L giá 40.000đ còn 1, giảm 50%, số dư 10.000đ nên thẻ hiện 10.000đ
When: đơn khác cùng chiến dịch dùng 1đ và khách tải lại
Then: với số dư 9.999đ thẻ chỉ hiện giá gốc 20.000đ, không có nhãn giảm

### AC-16: Hết hàng
Given: A có size S giá 20.000đ tồn 0, L chưa có giá tồn 2, giảm 50%, còn 10.000đ ngân sách, điểm 0
When: khách mở trang ưu đãi
Then: thẻ A hiện giá sau giảm 10.000đ, nhãn "Hết hàng", không có khung thêm nhanh và để trống điểm sao

### AC-17: Sắp giảm
Given: A giá 300.000đ sẽ giảm 10% từ 01/01/2027
When: khách mở trang ngày 31/12/2026
Then: thẻ hiện 300.000đ và "Giảm 10% từ 01/01", chưa hiện 270.000đ

### AC-18: Lọc sản phẩm
Given: A ngừng bán, B đang bán nhưng mọi size chưa có giá, C đang bán có size giá 200.000đ, cả ba cùng chiến dịch
When: khách mở trang ưu đãi
Then: chỉ hiện thẻ C

### AC-19: Thứ tự sản phẩm
Given: SP-0001 hết hàng tạo 25/12, SP-0002 và SP-0003 còn hàng tạo cùng lúc 24/12, SP-0004 còn hàng tạo 23/12, cùng chiến dịch
When: khách mở trang ưu đãi
Then: thứ tự là SP-0002, SP-0003, SP-0004, SP-0001

### AC-20: Khách vãng lai lưu mã
Given: trình duyệt cho phép sao chép
When: Khách vãng lai bấm "Lưu mã" trên thẻ He10
Then: bộ nhớ tạm chứa đúng He10, trang báo đã sao chép và giữ nguyên địa chỉ

### AC-21: Lỗi sao chép
Given: trình duyệt chặn ghi bộ nhớ tạm
When: khách bấm "Lưu mã" cho He10
Then: không có thông báo nào, He10 vẫn hiện trên thẻ

### AC-22: Nhập sớm
Given: Khách hàng đã sao chép TET10 bắt đầu 01/01/2027
When: khách nhập mã ở checkout ngày 31/12/2026
Then: UC-31 E2 báo "Mã chưa có hiệu lực" và không áp TET10

### AC-23: Trang trống
Given: DB có 0 chiến dịch
When: khách mở trang ưu đãi
Then: trang báo "Hiện chưa có ưu đãi" và DB vẫn có 0 chiến dịch

### AC-24: Lỗi tải
Given: Redis không có key trang ưu đãi và truy vấn chiến dịch trong PostgreSQL bị lỗi
When: khách mở trang ưu đãi
Then: hiện trang lỗi chung của hệ thống

### AC-25: Header HTTP
Given: có một chiến dịch công khai
When: Khách vãng lai yêu cầu HTML trang ưu đãi
Then: phản hồi có `Cache-Control: private, no-cache` và không có `ETag`

### AC-26: Không ghi dữ liệu
Given: HE10 đã dùng 2/5 lượt, chiến dịch còn 100.000đ
When: Khách hàng xem trang và bấm "Lưu mã" cho HE10
Then: không gửi yêu cầu ghi lên máy chủ, tài khoản và giỏ không đổi, vẫn dùng 2/5 lượt và còn 100.000đ

### AC-27: Mở chi tiết
Given: SP-0001 đang bán nhưng hết hàng
When: khách bấm thẻ SP-0001
Then: mở chi tiết SP-0001 theo UC-12

### AC-28: Vị trí mục đã hết
Given: Nhân viên xếp CD-0002, CD-0001, CD-0003, CD-0004. CD-0002 đã hết hạn ngày 20/12 và có sản phẩm giá 300.000đ, CD-0001 và CD-0003 đang chạy, CD-0001 có A10 hết lượt thứ tự 1 và B10 còn 2 lượt thứ tự 2, CD-0003 có một mã công khai, CD-0004 trống
When: khách mở trang ngày 26/12
Then: hiện CD-0002, CD-0001, CD-0003, A10 vẫn đứng trước B10 và không có "Lưu mã", sản phẩm của CD-0002 hiện giá gốc 300.000đ, không hiện CD-0004

### AC-29: Đọc cache
Given: Redis thiếu key trang ưu đãi, CD-0001 bắt đầu sau 2 phút và là mốc gần nhất
When: khách mở trang hai lần cách nhau 10 giây
Then: lần đầu ghi MISS, đọc PostgreSQL và SET với TTL 2 phút, lần sau ghi HIT và dùng dữ liệu Redis, cả hai log đều có tên key

### AC-30: Xóa key thất bại
Given: đơn dùng 1 lượt HE10, Redis liên tục từ chối xóa key trang ưu đãi
When: PostgreSQL commit thành công
Then: sau lần xóa lỗi, thử lại 3 lần, ghi log cảnh báo, giữ đơn và chờ key hết TTL

### AC-31: Quay lại sau đăng nhập
Given: Khách vãng lai đang xem SP-0001 trên trang ưu đãi
When: khách bấm tim rồi đăng nhập thành công
Then: khách trở lại trang ưu đãi

### AC-32: Sản phẩm hết khuyến mãi
Given: CD-0001 đã qua ngày kết thúc nhưng chưa bị ngừng, có mã TET10 công khai và SP-0001 giá 300.000đ giảm 10%
When: khách mở trang ưu đãi
Then: TET10 mờ với nhãn "Đã hết"
And: thẻ SP-0001 hiện giá 300.000đ, không mờ, không có nhãn giảm hay nhãn "Đã hết"

## Dependencies
- **Upstream UC:** [UC-09](../catalog/UC-09-view-home-page.md), [UC-28](UC-28-manage-product-promotion.md), [UC-29](UC-29-manage-order-promotion.md), [UC-30](UC-30-manage-vouchers.md)
- **Downstream UC:** [UC-12](../catalog/UC-12-view-product-detail.md), [UC-18](../shopping/UC-18-manage-cart.md), [UC-31](UC-31-calculate-order-discount.md), [UC-38](../shopping/UC-38-manage-wishlist.md)
- **External Systems:** Redis, bộ nhớ tạm của trình duyệt.

## Notes
- Chốt địa chỉ trang khi lập kế hoạch theo quy tắc route của AGENTS.md.
- Nhân viên duy trì ít nhất một chiến dịch đang chạy theo quy trình vận hành.
- Đọc cache-aside: GET key Redis. Có dữ liệu thì dùng ngay. Nếu thiếu hoặc Redis lỗi, SELECT PostgreSQL, thử SET kèm TTL rồi trả dữ liệu vừa đọc. Ghi log HIT hoặc MISS kèm tên key.
- TTL 5 phút, rút ngắn tới mốc bắt đầu hoặc kết thúc chiến dịch gần nhất nếu còn dưới 5 phút.
- Sau khi PostgreSQL commit mới xóa key trang ưu đãi khi tạo hoặc ngừng chiến dịch hay ưu đãi, đổi thứ tự chiến dịch, đổi thứ tự voucher trang chủ, đặt hoặc hủy đơn làm đổi lượt hoặc ngân sách, hoặc thay đổi sản phẩm liên quan. Xóa lỗi thì thử lại tối đa 3 lần. Vẫn lỗi thì ghi log cảnh báo, không rollback, chờ TTL. Áp dụng quy tắc thử lại cho mọi key catalog hiện có.
- Lúc đặt hàng vẫn kiểm tra giá, lượt và ngân sách trong DB. Bảng outbox và worker chạy nền để giai đoạn 3.

**Quyết định đã chốt**
- Trang công khai nhóm theo chiến dịch. Chỉ công khai voucher có thứ tự trang chủ, không giới hạn 3 mã. "Lưu mã" chỉ sao chép. Sản phẩm sắp giảm hiện giá gốc và ngày bắt đầu giảm. Hệ thống không tạo chiến dịch mặc định (đã chốt 25/12/2026).
- Trang ưu đãi thuộc module `promotion` (GD-80, đã chốt 26/12/2026).
- Bấm tim rồi đăng nhập thì trở lại trang ưu đãi (GD-92, đã chốt 26/12/2026).
- Thanh chỉ hiện voucher dùng được (GD-121, đã chốt 26/12/2026).
- Sao chép lỗi giữ mã, không thông báo (GD-124, đã chốt 26/12/2026).
- Ghi cả "cho đơn từ 0đ" (GD-126, đã chốt 26/12/2026).
- Thứ tự chiến dịch trên trang ưu đãi do Nhân viên kéo thả ở portal. Chiến dịch mới nằm cuối. Chiến dịch bắt đầu, kết thúc hay hết ngân sách không làm đổi vị trí. (GD-131, đã chốt 26/12/2026, thay cách xếp theo ngày)
- Giữ mục hết lượt, hết ngân sách hoặc hết hạn với nhãn "Đã hết", ẩn khi ngừng (GD-132, đã chốt 26/12/2026).
- Hiện hết, giữ thứ tự từng loại ở bước 5 (GD-133, đã chốt 26/12/2026).
- Dùng Redis cache-aside và xóa key sau commit theo Notes (GD-134, đã chốt 26/12/2026).
- Không tải được ưu đãi thì hiện trang lỗi chung (GD-135, đã chốt 26/12/2026).
- Key trang ưu đãi, thanh ưu đãi và khối Đánh giá có TTL 5 phút, rút ngắn nếu sắp đến mốc bắt đầu hoặc kết thúc chiến dịch. Các key catalog cũ giữ TTL tối đa 1 giờ. Thử lại tối đa 3 lần khi xóa lỗi áp dụng cho mọi key catalog hiện có. (GD-145, đã chốt 26/12/2026)
- Mục "Đã hết" và chiến dịch hết hạn giữ nguyên vị trí, chỉ hiện mờ. Mục "Đã hết" không có nút "Lưu mã". Sản phẩm hết khuyến mãi hiện giá gốc. Không hiện chiến dịch không có ưu đãi. (GD-146, đã chốt 26/12/2026)
- Thẻ sản phẩm hết khuyến mãi chỉ hiện giá gốc, không làm mờ, không có nhãn "Đã hết". (GD-161, đã chốt 27/12/2026, làm rõ GD-132 và GD-146)

Không còn giả định chờ duyệt.

## History
- v1 (2026-12-25): đặc tả trang ưu đãi theo chiến dịch (BR-012).
- v2 (2026-12-26): cập nhật mục đã hết, thứ tự, sao chép, đăng nhập và cache Redis.
- v3 (2026-12-26): thứ tự chiến dịch do Nhân viên đặt, mục đã hết giữ nguyên vị trí, chốt TTL 5 phút.
- v4 (2026-12-27): làm rõ thẻ sản phẩm hết khuyến mãi chỉ hiện giá gốc (GD-161, AC-32).

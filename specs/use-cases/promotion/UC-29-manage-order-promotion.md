# UC-29: Quản lý khuyến mãi theo giá trị hóa đơn

## Metadata
- **ID:** UC-29
- **Module:** promotion
- **Liên quan tới BR:** BR-004 (BR-GIAIDOAN1), BR-004, BR-008, BR-012 (BR-GIAIDOAN2)
- **Status:** draft

## Actor
Nhân viên

## Trigger
Nhân viên mở màn hình quản lý khuyến mãi theo giá trị hóa đơn để tạo hoặc ngừng một khuyến mãi.

## Preconditions
- Nhân viên đã đăng nhập (UC-02).
- Đã có ít nhất một Chiến dịch khuyến mãi (`CD-<4 số>`) chưa kết thúc.

## Main Flow
1. Nhân viên chọn Chiến dịch khuyến mãi chưa kết thúc và chọn "Tạo khuyến mãi theo hóa đơn".
2. Nhân viên nhập giá trị đơn tối thiểu, phần trăm giảm và số lượng được áp dụng (không nhập ngày riêng vì kế thừa 100% thời gian của chiến dịch).
3. Hệ thống kiểm tra chiến dịch đang mở và dữ liệu hợp lệ.
4. Hệ thống hiển thị popup xác nhận tóm tắt khuyến mãi: chiến dịch, thời gian chiến dịch, giá trị đơn tối thiểu, phần trăm giảm, số lượng được áp dụng, kèm lưu ý "Khuyến mãi đã tạo không thể sửa, chỉ có thể ngừng". Popup ghi số tiền giảm bằng giá trị đơn tối thiểu nhân với phần trăm giảm, làm tròn `ROUND_HALF_UP` về số nguyên VND như UC-31. Nếu đơn tối thiểu là 0đ, lấy ví dụ đơn 500.000đ.
5. Nhân viên bấm "Xác nhận".
6. Hệ thống lưu khuyến mãi với loại ORDER gắn vào chiến dịch đã chọn, số lượng đã dùng = 0, rồi commit.
   - Khi khuyến mãi và chiến dịch đang bật, đang hiệu lực, còn lượt và còn ngân sách, thanh ưu đãi (UC-09) và trang ưu đãi (UC-43) đều hiện khuyến mãi với nhãn "Tự động áp dụng". UC-43 còn hiện cả ưu đãi sắp diễn ra, xếp theo thứ tự chiến dịch Nhân viên đặt. Hết lượt, hết hạn hoặc hết ngân sách thì ẩn trên thanh, UC-43 vẫn hiện mờ với nhãn "Đã hết". Ngừng ưu đãi hoặc chiến dịch thì ẩn ở cả hai nơi.
   - Đọc thanh và trang ưu đãi qua Redis theo UC-43. Sau commit tạo hoặc ngừng ORDER hay thay đổi lượt hoặc ngân sách, xóa key trang ưu đãi và key thanh ưu đãi. Khi đổi ngân sách, xóa thêm `catalog:products` và `catalog:home_vouchers`.
7. Trong thời gian hiệu lực của chiến dịch, khi chiến dịch còn đủ hạn mức ngân sách VND và số lượng đã dùng còn nhỏ hơn số lượng được áp dụng, khuyến mãi được xét khi tính mức giảm cho đơn (UC-31). Mỗi đơn được tạo với khuyến mãi này làm số lượng đã dùng tăng 1 và trừ tiền giảm vào hạn mức chiến dịch.

## Alternative Flows
- **5a. Hủy tại popup xác nhận:** Nhân viên bấm "Hủy" → hệ thống không lưu, quay lại màn hình nhập với dữ liệu đã nhập.
- **1a. Ngừng khuyến mãi (kết thúc trước hạn):** Nhân viên chọn một khuyến mãi chưa kết thúc và bấm "Ngừng" → khuyến mãi chuyển trạng thái tắt, hết hiệu lực ngay, không còn được xét trong UC-31 cho các đơn sau; ngày kết thúc của chiến dịch giữ nguyên; khuyến mãi không bật lại được; đơn đã tạo không thay đổi.
- **1b. Xem danh sách khuyến mãi:** Nhân viên xem danh sách khuyến mãi theo hóa đơn kèm số lượng được áp dụng, số lượng đã dùng và trạng thái: "Sắp diễn ra" (chưa tới ngày bắt đầu), "Đang hiệu lực", "Đã kết thúc" (đã tới ngày kết thúc hoặc đã bị ngừng). Danh sách không có thao tác sửa.
- **1c. Lọc theo khoảng thời gian:** Nhân viên chọn "từ ngày" và "đến ngày" → hệ thống chỉ hiển thị các khuyến mãi có thời gian hiệu lực giao với khoảng đã chọn (kể cả giao một phần).
- **7a. Hết lượt:** số lượng đã dùng bằng số lượng được áp dụng → khuyến mãi không còn được xét trong UC-31 dù còn trong thời gian hiệu lực.
- **7b. Hết hạn:** hết ngày kết thúc của chiến dịch (múi giờ `Asia/Ho_Chi_Minh`) → khuyến mãi tự hết hiệu lực tại mốc 00:00:00 của ngày kế tiếp, chuyển "Đã kết thúc", không cần Nhân viên thao tác.

## Exceptions
- **E1. Thiếu hoặc sai dữ liệu:** thiếu trường bắt buộc, giá trị đơn tối thiểu âm, phần trăm giảm không nằm trong khoảng lớn hơn 0 và nhỏ hơn 100, hoặc số lượng được áp dụng nhỏ hơn 1 → hệ thống báo lỗi theo từng trường, không hiển thị popup xác nhận, không lưu.

## Postconditions
- Khuyến mãi được lưu sau khi Nhân viên xác nhận và được xét cho các đơn tạo trong thời gian hiệu lực, khi còn lượt và đủ ngân sách.
- Khuyến mãi đã tạo không thể sửa; chỉ có thể ngừng. Khuyến mãi đã ngừng không bật lại được.

## Acceptance Criteria

### AC-1: Tạo khuyến mãi hợp lệ
Given: Nhân viên đã đăng nhập
When: Nhân viên tạo khuyến mãi giảm 10% với giá trị đơn tối thiểu 500.000đ, số lượng được áp dụng 100, thời gian hiệu lực bao gồm hiện tại, rồi bấm "Xác nhận" ở popup
Then: khuyến mãi được lưu với trạng thái đang hiệu lực, số lượng đã dùng = 0
And: đơn có tạm tính từ 500.000đ trở lên được xét khuyến mãi này trong UC-31

### AC-2: Popup xác nhận trước khi lưu
Given: Nhân viên nhập khuyến mãi theo hóa đơn cho CD-0001 từ 01/01 đến hết 10/01/2027, giảm 10% cho đơn từ 500.000đ, 100 lượt
When: Nhân viên bấm "Lưu"
Then: popup ghi CD-0001, thời gian 01/01–10/01/2027, đơn tối thiểu 500.000đ, giảm 10%, 100 lượt và "Đơn 500.000đ được giảm 50.000đ"
And: popup lưu ý "Khuyến mãi đã tạo không thể sửa, chỉ có thể ngừng"
And: khuyến mãi chưa được lưu cho tới khi Nhân viên bấm "Xác nhận"

### AC-3: Hủy tại popup xác nhận
Given: popup xác nhận đang hiển thị
When: Nhân viên bấm "Hủy"
Then: không có khuyến mãi nào được tạo

### AC-4: Dữ liệu không hợp lệ
Given: Nhân viên ở màn hình tạo khuyến mãi
When: Nhân viên lưu với giá trị đơn tối thiểu âm, phần trăm giảm 0% hoặc số lượng được áp dụng 0
Then: hệ thống báo lỗi tại trường tương ứng
And: không hiển thị popup xác nhận và không có khuyến mãi nào được tạo

### AC-5: Không có thao tác sửa
Given: khuyến mãi X đã được tạo
When: Nhân viên mở danh sách hoặc chi tiết khuyến mãi X
Then: không có thao tác sửa bất kỳ thông tin nào của X
And: chỉ có thao tác "Ngừng" nếu X chưa kết thúc

### AC-6: Ngừng khuyến mãi
Given: khuyến mãi X đang hiệu lực, đơn D đã được tạo với khuyến mãi X
When: Nhân viên ngừng khuyến mãi X
Then: đơn tạo sau đó không được xét khuyến mãi X
And: số tiền giảm của đơn D giữ nguyên
And: khuyến mãi X hiển thị "Đã kết thúc", ngày kết thúc vẫn là ngày của chiến dịch
And: khuyến mãi X không có thao tác bật lại

### AC-7: Hết lượt áp dụng
Given: khuyến mãi X có số lượng được áp dụng 2 và đã dùng 2, vẫn trong thời gian hiệu lực
When: khách đặt đơn có tạm tính đạt giá trị đơn tối thiểu của X
Then: khuyến mãi X không được xét cho đơn này

### AC-8: Tăng số lượng đã dùng
Given: khuyến mãi X có số lượng đã dùng 5
When: một đơn được tạo với khuyến mãi X là mức giảm được chọn
Then: số lượng đã dùng của X = 6

### AC-9: Lọc theo khoảng thời gian
Given: khuyến mãi X hiệu lực 01/11 → 10/11, khuyến mãi Y hiệu lực 20/11 → 30/11, khuyến mãi Z hiệu lực 05/12 → 31/12
When: Nhân viên lọc danh sách từ 05/11 đến 25/11
Then: danh sách hiển thị X và Y
And: không hiển thị Z

### AC-10: Trạng thái hiển thị
Given: hôm nay 20/11; khuyến mãi P hiệu lực 25/11 → 30/11, Q hiệu lực 15/11 → 25/11, R hiệu lực 01/11 → 10/11, S hiệu lực 15/11 → 30/11 nhưng đã bị ngừng
When: Nhân viên mở danh sách khuyến mãi theo hóa đơn
Then: P hiển thị "Sắp diễn ra", Q hiển thị "Đang hiệu lực", R và S hiển thị "Đã kết thúc"
And: đơn đặt hôm nay không được xét P, R, S

### AC-11: Hết hiệu lực đúng mốc hết ngày kết thúc
Given: khuyến mãi X thuộc chiến dịch có ngày kết thúc 20/11/2026 theo lịch `Asia/Ho_Chi_Minh` (mốc hết hiệu lực = 00:00:00 ngày 21/11/2026 `Asia/Ho_Chi_Minh`, lưu UTC)
When: tại thời điểm ngay trước mốc (23:59:59 ngày 20/11/2026 `Asia/Ho_Chi_Minh`), hệ thống tính mức giảm cho đơn đủ điều kiện của X
Then: X vẫn "Đang hiệu lực" và được xét trong UC-31
When: tại đúng mốc 00:00:00 ngày 21/11/2026 `Asia/Ho_Chi_Minh`
Then: X hiển thị "Đã kết thúc" và không còn được xét trong UC-31

### AC-12: Tính tiền giảm theo đơn tối thiểu
Given: Nhân viên nhập khuyến mãi theo hóa đơn giảm 15%, đơn tối thiểu 400.000đ, các trường khác hợp lệ
When: Nhân viên bấm "Lưu"
Then: popup ghi "Đơn 400.000đ được giảm 60.000đ"

### AC-13: Đơn tối thiểu bằng 0đ
Given: Nhân viên nhập khuyến mãi theo hóa đơn giảm 10%, đơn tối thiểu 0đ, các trường khác hợp lệ
When: Nhân viên bấm "Lưu"
Then: popup giữ đơn tối thiểu 0đ và ghi ví dụ "Đơn 500.000đ được giảm 50.000đ"

### AC-14: Làm tròn nửa đồng
Given: Nhân viên nhập khuyến mãi theo hóa đơn giảm 12,5%, đơn tối thiểu 300.004đ, các trường khác hợp lệ
When: Nhân viên bấm "Lưu"
Then: popup ghi "Đơn 300.004đ được giảm 37.501đ" vì 37.500,5đ được làm tròn lên

### AC-15: Ngừng khuyến mãi trên storefront
Given: KM-0001 đang hiện trên thanh và trang ưu đãi, còn 2 lượt và chiến dịch còn 100.000đ
When: Nhân viên ngừng KM-0001 và giao dịch commit
Then: sau commit hệ thống xóa key trang ưu đãi và key thanh ưu đãi, lần tải kế tiếp cả hai nơi đều không hiện KM-0001

### AC-16: Hết lượt
Given: KM-0001 còn 1 lượt trong chiến dịch đang chạy
When: đơn dùng lượt cuối được commit và khách tải lại
Then: thanh ẩn KM-0001, trang ưu đãi vẫn hiện mờ KM-0001 với nhãn "Đã hết"

## Dependencies
- **Upstream UC:** UC-02
- **Downstream UC:** [UC-09](../catalog/UC-09-view-home-page.md), UC-31, UC-37, [UC-43](UC-43-view-offers-page.md)
- **External Systems:** Redis

## Notes
- Theo BR: hệ thống tự chọn mức giảm có lợi hơn cho khách giữa khuyến mãi theo hóa đơn và voucher (UC-31).
- Danh sách quản trị và điều kiện đặt hàng đọc DB. Cache storefront theo UC-43.

**Quyết định đã chốt**
- Chiến dịch hết hạn hoặc bị ngừng thì mọi khuyến mãi con cũng kết thúc. Khuyến mãi đã kết thúc không ngừng riêng được. Muốn gỡ khỏi trang ưu đãi thì ngừng cả chiến dịch (GD-147). (GD-162, đã chốt 27/12/2026)
- Thanh lấy cả ORDER và voucher qua Redis (GD-122, đã chốt 26/12/2026).
- Trang ưu đãi dùng Redis cache-aside, xóa key sau commit (GD-134, đã chốt 26/12/2026).
- Popup ghi số tiền giảm bằng giá trị đơn tối thiểu nhân với phần trăm giảm, làm tròn `ROUND_HALF_UP` về số nguyên VND như UC-31. Nếu đơn tối thiểu là 0đ, lấy ví dụ đơn 500.000đ. Không làm công cụ tính thử riêng cho Nhân viên (đã chốt 25/12/2026).
- Giảm theo phần trăm; không có mức giảm tối đa; tiền làm tròn `ROUND_HALF_UP` về số nguyên VND (đã chốt 15/11/2026, theo ERD).
- Khuyến mãi theo hóa đơn có: loại (ORDER), phần trăm giảm, giá trị đơn tối thiểu, số lượng được áp dụng, số lượng đã dùng, trạng thái, thời gian kế thừa từ chiến dịch (theo ERD).
- Số lượng được áp dụng là số lượt tối đa; mỗi đơn được áp tính 1 lượt; hết lượt thì không còn được xét (đã chốt 15/11/2026).
- Khuyến mãi đã tạo thì không được sửa; chỉ có thể ngừng để các đơn sau không được áp nữa; đơn đã tạo không đổi (đã chốt 15/11/2026).
- Hết hiệu lực theo 2 cách: hết ngày kết thúc của chiến dịch, hoặc Nhân viên ngừng trước hạn; ngừng trước hạn chỉ đổi trạng thái sang tắt, ngày kết thúc giữ nguyên (đã chốt 20/11/2026, data model v2, Q25, Q28).
- Khuyến mãi không có ngày riêng, kế thừa thời gian của chiến dịch (19/12/2026). Ngày bắt đầu / ngày kết thúc của chiến dịch chọn theo lịch `Asia/Ho_Chi_Minh`. Ngày bắt đầu có hiệu lực từ 00:00:00 ngày đó; ngày kết thúc áp dụng đến hết ngày đã chọn — hết hiệu lực tại 00:00:00 của ngày kế tiếp (`Asia/Ho_Chi_Minh`). Hệ thống lưu các mốc dạng `timestamptz` UTC; điều kiện hiệu lực: `start <= now < end` (đã chốt 24/11/2026).
- Khuyến mãi đã ngừng không bật lại được; muốn áp lại thì tạo khuyến mãi mới (đã chốt 20/11/2026, data model v2, Q22).
- Trạng thái hiển thị: Sắp diễn ra, Đang hiệu lực, Đã kết thúc — tính từ trạng thái bật / tắt và ngày bắt đầu / kết thúc, không lưu riêng (đã chốt 20/11/2026, data model v2, Q23c, Q27).
- Khi tạo khuyến mãi, hệ thống hiển thị popup xác nhận; chỉ lưu khi Nhân viên bấm xác nhận (đã chốt 15/11/2026).
- Khuyến mãi không có tên, nhận diện bằng mã khuyến mãi (theo ERD, đã chốt 15/11/2026).
- Danh sách khuyến mãi lọc được theo khoảng thời gian để Nhân viên tra cứu (đã chốt 15/11/2026).
- Lọc theo khoảng thời gian: hiển thị khuyến mãi có thời gian hiệu lực giao với khoảng đã chọn, kể cả giao một phần (đã chốt 15/11/2026).

**Giả định [GD]**
- Được phép có nhiều khuyến mãi theo hóa đơn cùng hiệu lực; UC-31 chọn cái giảm nhiều nhất trong số đủ điều kiện.

## History
- v1 (2026-11-15): initial
- v2 (2026-11-15): giảm theo phần trăm, thêm số lượng được áp dụng / đã dùng và AC hết lượt (theo ERD)
- v3 (2026-11-15): bỏ thao tác sửa khuyến mãi (chỉ ngừng); thêm popup xác nhận khi tạo
- v4 (2026-11-15): bỏ tên khuyến mãi; thêm lọc danh sách theo khoảng thời gian (1c, AC-9)
- v5 (2026-11-15): chốt quy tắc lọc theo thời gian (giao khoảng)
- v6 (2026-11-20): đồng bộ BR-GIAIDOAN1 — bỏ "Bị từ chối" (Nhân viên chỉ còn "Hủy đơn")
- v7 (2026-11-20): theo data model v2 — ngừng trước hạn giữ ngày kết thúc, không bật lại (1a, AC-6); thêm 7b hết hạn; chốt trạng thái Sắp diễn ra / Đang hiệu lực / Đã kết thúc (1b, AC-10)
- v8 (2026-11-23): đồng bộ ràng buộc dữ liệu và quy tắc hoàn lượt khuyến mãi theo hóa đơn khi hủy đơn với data model v2; loại các quy tắc đã chốt khỏi mục giả định
- v9 (2026-11-24): chốt mốc hết hiệu lực = hết ngày kết thúc theo `Asia/Ho_Chi_Minh` (7b, Quyết định đã chốt); thêm AC-11 nghiệm thu ngay trước và đúng tại mốc
- v10 (2026-12-03): phân định thao tác ORDER đọc DB với bước DEL sau commit của PRODUCT và CODE.
- v11 (2026-12-19): gắn khuyến mãi ORDER vào Chiến dịch (`CD-<4 số>`), kế thừa 100% thời gian và kiểm soát thêm hạn mức ngân sách VND của chiến dịch.
- v12 (2026-12-25): thêm tiền giảm trên popup và quy tắc hiển thị ORDER trên thanh và trang ưu đãi.
- v13 (2026-12-26): đồng bộ hiển thị ưu đãi và xóa cache sau commit.
- v14 (2026-12-26): bỏ lỗi nhập ngày ở luồng lỗi và AC, ghi rõ thời gian lấy từ chiến dịch theo bước 2.
- v15 (2026-12-27): ghi khuyến mãi kết thúc theo chiến dịch (GD-162).

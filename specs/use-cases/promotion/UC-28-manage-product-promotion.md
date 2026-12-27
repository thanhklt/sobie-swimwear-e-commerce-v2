# UC-28: Quản lý khuyến mãi theo sản phẩm

## Metadata
- **ID:** UC-28
- **Module:** promotion
- **Liên quan tới BR:** BR-004
- **Status:** draft

## Actor
Nhân viên

## Trigger
Nhân viên mở màn hình quản lý khuyến mãi theo sản phẩm để tạo hoặc kết thúc (ngừng) một chương trình khuyến mãi, hoặc mở danh sách chiến dịch để sắp thứ tự.

## Preconditions
- Nhân viên đã đăng nhập (UC-02).
- Khi tạo khuyến mãi, sản phẩm cần áp đã tồn tại (UC-14).
- Khi tạo khuyến mãi, cần có ít nhất một Chiến dịch khuyến mãi (`CD-<4 số>`) chưa kết thúc (Nhân viên có thể tạo Chiến dịch mới kèm tên, khoảng ngày hiệu lực và hạn mức ngân sách VND trước khi thêm khuyến mãi vào chiến dịch).

## Main Flow
1. Nhân viên chọn một Chiến dịch khuyến mãi chưa kết thúc (hoặc tạo Chiến dịch mới trước) rồi chọn "Tạo khuyến mãi theo sản phẩm".
2. Nhân viên nhập mức giảm chung và chọn một hoặc nhiều sản phẩm. Có thể tìm theo mã hoặc tên, lọc theo danh mục và bộ sưu tập, chọn tất cả sản phẩm hợp lệ đang lọc. Khuyến mãi kế thừa 100% khoảng ngày bắt đầu – kết thúc và hạn mức ngân sách VND của chiến dịch (không nhập ngày riêng).
3. Hệ thống kiểm tra chiến dịch đang mở, tất cả sản phẩm đang bán, không trùng và chưa có khuyến mãi PRODUCT khác giao khoảng thời gian với chiến dịch được chọn. Nhân viên xem giá sau giảm theo size rồi bấm “Tiếp tục”.
4. Hệ thống hiển thị popup xác nhận tóm tắt khuyến mãi: chiến dịch, thời gian chiến dịch, phần trăm giảm, sản phẩm, kèm lưu ý "Khuyến mãi tuân theo mốc thời gian và hạn mức của chiến dịch; đã tạo thì không thể sửa, chỉ có thể kết thúc".
5. Nhân viên bấm "Xác nhận".
6. Hệ thống kiểm tra lại toàn bộ lựa chọn và tạo một chương trình PRODUCT đang bật gắn với chiến dịch cho từng sản phẩm trong cùng giao dịch. Nếu có lỗi, không lưu chương trình nào. Sau commit, xóa `catalog:products` và key trang ưu đãi.
7. Trong khoảng thời gian hiệu lực của chiến dịch và khi chiến dịch còn đủ hạn mức ngân sách VND (và chưa bị ngừng), giá sau giảm = giá bán theo size × (100% − phần trăm giảm), làm tròn `ROUND_HALF_UP` về số nguyên VND; giá này được hiển thị trên trang chi tiết sản phẩm (UC-12) và dùng khi tính tiền đơn (UC-31).

## Alternative Flows
- **0a. Tạo Chiến dịch khuyến mãi mới:** Nhân viên bấm "+ Tạo chiến dịch", nhập tên chiến dịch, mô tả (tùy chọn), ngày bắt đầu, ngày kết thúc và hạn mức ngân sách (VND > 0) → xác nhận tại popup → hệ thống cấp mã `CD-<4 số>` và lưu chiến dịch ở cuối thứ tự hiển thị. Sau commit, xóa key trang ưu đãi và key thanh ưu đãi.
- **0b. Ngừng chiến dịch:** Nhân viên bấm "Ngừng chiến dịch". Hệ thống khóa chiến dịch trước, rồi khóa khuyến mãi con (GD-160). Chiến dịch và mọi ưu đãi con chuyển sang tắt, không bật lại được. Có thể ngừng cả chiến dịch đã qua ngày kết thúc để gỡ khỏi UC-43. Sau commit, xóa `catalog:products`, `catalog:home_vouchers`, key trang ưu đãi và key thanh ưu đãi.
- **0c. Sắp thứ tự chiến dịch:** Nhân viên kéo thả chiến dịch để đặt thứ tự trên trang ưu đãi (UC-43). Thứ tự chỉ đổi khi Nhân viên sửa. Sau commit, xóa key trang ưu đãi.
  - Danh sách sắp xếp gồm mọi chiến dịch chưa ngừng, có thêm nút Lên/Xuống cho bàn phím và cảm ứng, bấm Lưu mới áp dụng. Khi lưu, hệ thống khóa các chiến dịch trong danh sách theo `campaign_key` tăng dần bằng `SELECT ... FOR UPDATE`, so với thứ tự lúc Nhân viên mở trang rồi mới ghi, tất cả trong một transaction. Nếu thứ tự đã đổi thì không ghi, báo Nhân viên tải lại.
- **5a. Hủy tại popup xác nhận:** Nhân viên bấm "Hủy" → hệ thống không lưu, quay lại màn hình nhập với dữ liệu đã nhập.
- **1a. Kết thúc chương trình lẻ (ngừng khuyến mãi):** Nhân viên chọn một khuyến mãi chưa kết thúc và bấm "Kết thúc chương trình" → chỉ khuyến mãi đó chuyển trạng thái tắt và hết hiệu lực ngay; các khuyến mãi khác trong chiến dịch giữ nguyên. Đơn đã tạo không thay đổi. Sau khi commit, xóa `catalog:products` và key trang ưu đãi.
- **1b. Xem và lọc danh sách khuyến mãi:** Nhân viên xem danh sách khuyến mãi theo sản phẩm kèm chiến dịch, thời gian chiến dịch và trạng thái: "Sắp diễn ra", "Đang hiệu lực", hoặc "Đã kết thúc"; lọc được theo chiến dịch và khoảng thời gian.

## Exceptions
- **E1. Thiếu hoặc sai dữ liệu:** chưa chọn chiến dịch hợp lệ chưa kết thúc, không chọn sản phẩm nào, hoặc phần trăm giảm không nằm trong khoảng lớn hơn 0 và nhỏ hơn 100 → hệ thống báo lỗi theo từng trường, không hiển thị popup xác nhận, không lưu.
- **E2. Sản phẩm bị giao thời gian với khuyến mãi khác:** sản phẩm được chọn đang thuộc một khuyến mãi theo sản phẩm khác chưa kết thúc mà khoảng thời gian chiến dịch giao với chiến dịch đang chọn → hệ thống báo lỗi, không lưu (cho phép cùng sản phẩm nằm ở 2 chiến dịch không giao thời gian).

## Postconditions
- Khuyến mãi đã lưu có trạng thái "Sắp diễn ra" trước ngày bắt đầu. Chỉ áp giá giảm trong thời gian chiến dịch khi cả hai đang bật và đủ ngân sách. Hết hạn thì giữ mục "Đã hết" ở UC-43, ngừng thì ẩn.
- Khuyến mãi đã tạo không thể sửa; chỉ có thể kết thúc. Khuyến mãi đã kết thúc không bật lại được.

## Acceptance Criteria

### AC-1: Tạo khuyến mãi hợp lệ
Given: Nhân viên đã đăng nhập, sản phẩm A đang bán, size M giá 300.000đ, chưa thuộc khuyến mãi theo sản phẩm nào, chiến dịch CD-0001 đang chạy còn 100.000đ
When: Nhân viên tạo khuyến mãi giảm 10% cho sản phẩm A và bấm "Xác nhận" ở popup
Then: khuyến mãi được lưu với trạng thái đang hiệu lực
And: trang chi tiết sản phẩm A hiển thị giá gốc 300.000đ và giá sau giảm 270.000đ cho size M

### AC-2: Popup xác nhận trước khi lưu
Given: Nhân viên đã nhập đủ dữ liệu hợp lệ cho khuyến mãi giảm 10% cho sản phẩm A
When: Nhân viên bấm "Tiếp tục"
Then: popup ghi chiến dịch, thời gian, sản phẩm A, mức giảm 10% và lưu ý áp dụng theo thời gian, ngân sách chiến dịch, không thể sửa
And: khuyến mãi chưa được lưu cho tới khi Nhân viên bấm "Xác nhận"

### AC-3: Hủy tại popup xác nhận
Given: popup xác nhận đang hiển thị
When: Nhân viên bấm "Hủy"
Then: không có khuyến mãi nào được tạo
And: sản phẩm A vẫn không thuộc khuyến mãi nào

### AC-4: Hiệu lực theo chiến dịch
Given: A size M giá 300.000đ, CD-0001 chạy từ 01 đến hết 07/01/2027, còn 100.000đ
When: ngày 26/12/2026 Nhân viên tạo khuyến mãi giảm 10% cho A trong CD-0001
Then: trạng thái là "Sắp diễn ra", giá M vẫn là 300.000đ
And: ngày 01/01 giá là 270.000đ, từ 08/01 trở lại 300.000đ nếu không có khuyến mãi khác

### AC-5: Thiếu hoặc sai dữ liệu
Given: Nhân viên ở màn hình tạo khuyến mãi
When: Nhân viên lưu khi chưa chọn sản phẩm, hoặc nhập phần trăm giảm 0% hoặc 120%
Then: hệ thống báo lỗi tại trường tương ứng
And: không hiển thị popup xác nhận và không có khuyến mãi nào được tạo

### AC-6: Sản phẩm đã thuộc khuyến mãi khác
Given: sản phẩm A đang thuộc khuyến mãi X chưa kết thúc
When: Nhân viên tạo khuyến mãi Y có chọn sản phẩm A trong chiến dịch giao thời gian với X
Then: hệ thống báo lỗi sản phẩm A đã thuộc khuyến mãi khác
And: khuyến mãi Y không được lưu

### AC-7: Không có thao tác sửa
Given: khuyến mãi X đã được tạo
When: Nhân viên mở danh sách hoặc chi tiết khuyến mãi X
Then: không có thao tác sửa phần trăm giảm hay sản phẩm
And: chỉ có thao tác "Kết thúc chương trình" nếu X chưa kết thúc

### AC-8: Kết thúc chương trình
Given: khuyến mãi X đang hiệu lực cho sản phẩm A
When: Nhân viên bấm "Kết thúc chương trình" cho khuyến mãi X
Then: trang chi tiết sản phẩm A không còn hiển thị giá sau giảm
And: khuyến mãi X hiển thị trạng thái "Đã kết thúc"
And: đơn đã tạo trước đó giữ nguyên số tiền
And: sản phẩm A có thể được gắn vào khuyến mãi khác
And: khuyến mãi X không có thao tác bật lại

### AC-9: Không giới hạn số lượng áp dụng
Given: khuyến mãi X giảm 10% đang hiệu lực cho sản phẩm A
When: khách đặt nhiều đơn liên tiếp có sản phẩm A
Then: X không giới hạn lượt, chỉ áp dụng cho đơn trong thời gian hiệu lực khi chưa ngừng và còn đủ ngân sách

### AC-10: Làm tròn giá sau giảm
Given: sản phẩm A size S giá 199.999đ, khuyến mãi giảm 15%
When: hệ thống tính giá sau giảm
Then: giá sau giảm = 169.999đ (169.999,15 làm tròn `ROUND_HALF_UP`)

### AC-11: Tạo nhiều chương trình với cùng mức giảm
Given: A và B đang bán, chưa có khuyến mãi, size M của A giá 199.999đ
When: Nhân viên chọn A và B, nhập 15%, xem trước và xác nhận một lần
Then: Giá xem trước của A là 169.999đ, hệ thống chỉ tạo sau xác nhận và cấp hai mã riêng
And: Kết thúc chương trình của A không làm ngừng chương trình của B

And: Danh sách có ảnh đại diện hoặc ảnh thay thế. Bước xem giá hiển thị số tiền tiết kiệm bằng giá gốc trừ giá sau giảm đã làm tròn theo từng size. Thanh thao tác giữ số sản phẩm đã chọn và mức giảm khi cuộn.
And: Khi đóng popup đã chọn sản phẩm, hệ thống hỏi lại. Tiếp tục chỉnh sửa giữ nguyên dữ liệu, còn xác nhận hủy xóa lựa chọn và không tạo chương trình.

### AC-12: Lựa chọn và xung đột
Given: Nhân viên chọn sản phẩm qua nhiều bộ lọc
When: Đổi bộ lọc hoặc quay lại từ bước xem giá
Then: Giữ các lựa chọn, không cho chọn sản phẩm có khuyến mãi giao thời gian
And: “Chỉ hiện đã chọn” cho phép kiểm tra toàn bộ lựa chọn, tắt để trở lại bộ lọc trước đó.
And: Khi có xung đột, giữ popup và mức giảm, đánh dấu và bỏ chọn các sản phẩm xung đột, giữ các sản phẩm hợp lệ để xác nhận lại.
And: Nếu danh sách trống, trùng mã, sản phẩm không còn bán hoặc vừa có khuyến mãi giao thời gian, báo lỗi và không lưu bất kỳ chương trình nào

### AC-13: Ngừng chiến dịch hết hạn
Given: CD-0001 kết thúc ngày 25/12, còn hiện trên UC-43
When: ngày 26/12 Nhân viên bấm "Ngừng chiến dịch" cho CD-0001
Then: sau commit hệ thống xóa cache theo 0b, UC-43 không còn CD-0001 và các ưu đãi con

### AC-14: Sắp thứ tự chiến dịch
Given: thứ tự hiện tại là CD-0001, CD-0002, CD-0003, mỗi chiến dịch có ưu đãi công khai
When: Nhân viên kéo CD-0003 lên đầu và lưu
Then: sau commit hệ thống xóa key trang ưu đãi, UC-43 hiện CD-0003, CD-0001, CD-0002

### AC-15: Chiến dịch mới nằm cuối
Given: thứ tự hiện tại là CD-0003, CD-0001, CD-0002
When: Nhân viên tạo CD-0004 bắt đầu sớm hơn cả ba chiến dịch
Then: thứ tự là CD-0003, CD-0001, CD-0002, CD-0004

### AC-16: Hai Nhân viên cùng sắp thứ tự
Given: A và B cùng mở danh sách có thứ tự CD-0001, CD-0002
When: A đổi thành CD-0002, CD-0001 và lưu, sau đó B lưu thứ tự đang mở
Then: hệ thống báo B thứ tự đã thay đổi và cần tải lại, giữ CD-0002, CD-0001

## Dependencies
- **Upstream UC:** UC-02, UC-14, UC-16
- **Downstream UC:** UC-12, UC-31, UC-37, UC-43
- **External Systems:** Redis

## Notes
- Theo BR: khuyến mãi theo sản phẩm giảm trực tiếp trên giá sản phẩm và hiển thị trên trang chi tiết sản phẩm; được tính cùng với mức giảm được chọn giữa khuyến mãi hóa đơn và voucher (UC-31).
- Danh sách quản trị đọc DB. Xóa cache theo UC-43. Áp dụng quy tắc thử lại cho cả các key catalog.

**Quyết định đã chốt**
- Giảm theo phần trăm; không có mức giảm tối đa; tiền làm tròn `ROUND_HALF_UP` về số nguyên VND (đã chốt 15/11/2026, theo ERD).
- Khuyến mãi theo sản phẩm kế thừa thời gian và ngân sách chiến dịch (đã chốt 26/12/2026).
- Khuyến mãi có loại (PRODUCT), trạng thái bật / tắt; kết thúc chương trình chuyển trạng thái sang tắt (đã chốt 20/11/2026, data model v2, Q7).
- Trạng thái gồm "Sắp diễn ra", "Đang hiệu lực", "Đã kết thúc" (đã chốt 26/12/2026).
- PRODUCT không giới hạn số lượt áp dụng.
- Mỗi khuyến mãi theo sản phẩm gắn đúng một sản phẩm; muốn giảm cho nhiều sản phẩm thì tạo nhiều khuyến mãi (đã chốt 20/11/2026, theo ERD: `product_promotion` có khóa ngoại tới `product`; data model v2, Q2).
- Một sản phẩm có thể thuộc nhiều khuyến mãi không giao thời gian. Khuyến mãi áp cho mọi biến thể.
- Khuyến mãi đã tạo thì không được sửa; chỉ có thể ngừng (kết thúc chương trình) để các đơn sau không được áp nữa; đơn đã tạo không đổi (đã chốt 15/11/2026).
- Khuyến mãi đã kết thúc không bật lại được; muốn áp lại thì tạo khuyến mãi mới (đã chốt 20/11/2026, data model v2, Q22).
- Khi tạo khuyến mãi, hệ thống hiển thị popup xác nhận; chỉ lưu khi Nhân viên bấm xác nhận (đã chốt 15/11/2026).
- Khuyến mãi không có tên, nhận diện bằng mã khuyến mãi `KM-<4 số>` (đã chốt 20/11/2026, data model v2, Q21).
- Lọc được theo chiến dịch và khoảng thời gian (đã chốt 26/12/2026).
- Khi xóa key catalog lỗi, thử lại tối đa 3 lần như UC-43. (GD-145, đã chốt 26/12/2026)
- Nhân viên ngừng được cả chiến dịch đã qua ngày kết thúc để gỡ khỏi trang ưu đãi. (GD-147, đã chốt 26/12/2026)
- Chiến dịch hết hạn hoặc bị ngừng thì mọi khuyến mãi con cũng kết thúc. Khuyến mãi đã kết thúc không ngừng riêng được. Muốn gỡ khỏi trang ưu đãi thì ngừng cả chiến dịch (GD-147). (GD-162, đã chốt 27/12/2026)
- Thứ tự chiến dịch trên trang ưu đãi do Nhân viên kéo thả ở portal. Chiến dịch mới nằm cuối. Chiến dịch bắt đầu, kết thúc hay hết ngân sách không làm đổi vị trí. (GD-131, đã chốt 26/12/2026)
- Danh sách sắp xếp gồm mọi chiến dịch chưa ngừng, có thêm nút Lên/Xuống cho bàn phím và cảm ứng, bấm Lưu mới áp dụng. Khi lưu, hệ thống khóa các chiến dịch trong danh sách bằng `SELECT ... FOR UPDATE`, so với thứ tự lúc Nhân viên mở trang rồi mới ghi, tất cả trong một transaction. Nếu thứ tự đã đổi thì không ghi, báo Nhân viên tải lại. (GD-153, đã chốt 26/12/2026)
- Tên cột mới là `campaign_display_order_no` trong `promotion.campaign`. Dữ liệu mẫu đánh thứ tự theo mã chiến dịch tăng dần. (GD-153, đã chốt 26/12/2026)

**Quy tắc đã chốt theo data model v2**
- Phần trăm giảm hợp lệ: lớn hơn 0 và nhỏ hơn 100; database có CHECK constraint tương ứng.

Không còn giả định chờ duyệt.

## History
- v1 (2026-11-15): initial
- v2 (2026-11-15): giảm theo phần trăm, không giới hạn số lượng, hiệu lực đến khi Nhân viên kết thúc chương trình, mỗi sản phẩm tối đa 1 khuyến mãi (theo ERD)
- v3 (2026-11-15): bỏ thao tác sửa khuyến mãi (chỉ kết thúc); thêm popup xác nhận khi tạo
- v4 (2026-11-15): bỏ tên khuyến mãi; thêm lọc danh sách theo khoảng thời gian (1c, AC-11)
- v5 (2026-11-15): chốt quy tắc lọc theo thời gian (giao khoảng; chưa kết thúc tính đến hiện tại)
- v6 (2026-11-20): theo data model v2 — mỗi khuyến mãi gắn đúng 1 sản phẩm (bỏ giả định nhiều sản phẩm); khuyến mãi đã kết thúc không bật lại được (thêm vào 1a, Postconditions, AC-8)
- v7 (2026-11-20): theo data model v2 — bỏ ngày bắt đầu / ngày kết thúc, khuyến mãi có hiệu lực ngay khi tạo (bước 2, 4, 6, 7; E1; AC-1, AC-2, AC-5, AC-7); thay AC-4 bằng "Có hiệu lực ngay khi tạo"; trạng thái chỉ còn Đang hiệu lực / Đã kết thúc (1b); lọc theo thời điểm tạo → kết thúc (1c, AC-11)
- v8 (2026-11-20): theo data model v2, Q30 — bỏ lọc theo khoảng thời gian (xóa 1c, AC-11); không ghi thời điểm kết thúc (1a)
- v9 (2026-11-23): bỏ nhãn giả định ở E1 vì ngưỡng phần trăm đã được chốt bằng CHECK constraint trong database
- v10 (2026-11-24): bỏ yêu cầu ghi thời điểm tạo ở bước 6 — đồng bộ data model v2 (Q30): hệ thống không lưu thời điểm tạo / kết thúc khuyến mãi sản phẩm
- v11 (2026-12-03): xóa cache danh sách sản phẩm sau khi commit tạo hoặc kết thúc khuyến mãi PRODUCT.
- v12 (2026-12-12): Tạo theo nhóm với một mức giảm chung, mỗi mã vẫn gắn một sản phẩm.
- v13 (2026-12-19): Tổ chức theo Chiến dịch khuyến mãi (`CD-<4 số>`): bắt buộc chọn chiến dịch chưa kết thúc khi tạo, kế thừa 100% thời gian & hạn mức ngân sách VND của chiến dịch, cho phép cùng sản phẩm thuộc 2 chiến dịch không giao thời gian.
- v14 (2026-12-26): chốt hiệu lực theo chiến dịch, cập nhật cache và thêm AC-13.
- v15 (2026-12-26): thêm sắp thứ tự chiến dịch (0c, AC-14 đến AC-16), chốt ngừng chiến dịch đã hết hạn.
- v16 (2026-12-26): chốt cách lưu thứ tự và khóa bằng `SELECT ... FOR UPDATE`.
- v17 (2026-12-27): ghi thứ tự khóa (GD-160) và cách khuyến mãi con kết thúc theo chiến dịch (GD-162).

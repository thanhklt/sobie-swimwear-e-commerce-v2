# UC-38: Quản lý danh sách yêu thích

## Metadata
- **ID:** UC-38
- **Module:** shopping
- **Liên quan tới BR:** BR-002, BR-008, BR-011 (BR-GIAIDOAN2)
- **Status:** draft

## Actor
Khách hàng

## Trigger
Khách hàng bấm nút thả tim trên thẻ sản phẩm hoặc trang chi tiết sản phẩm, hoặc mở trang "Danh sách yêu thích".

## Preconditions
- Khách hàng đang đăng nhập (UC-02).

## Main Flow
1. Khách hàng bấm nút thả tim trên một sản phẩm chưa có trong danh sách yêu thích (trên thẻ sản phẩm hoặc trang chi tiết UC-12).
2. Hệ thống lưu sản phẩm với thời điểm thêm `wishlist_item_added_at` do DB cấp và hiển thị nút tim ở trạng thái đã chọn.
3. Khách hàng mở trang "Danh sách yêu thích".
4. Hệ thống hiển thị các sản phẩm trong danh sách, mới thêm nhất trước, 12 sản phẩm mỗi trang: ảnh, tên, giá bán thấp nhất theo size, giá sau khuyến mãi theo sản phẩm (nếu có). Thẻ hiện điểm sao trung bình theo quy tắc bên dưới, không kèm số lượt, để trống nếu chưa có đánh giá hiển thị. Quy tắc này áp dụng cả cho thẻ màu xám ở 4b và 4c. Mọi thẻ có nút yêu thích. Thẻ còn hàng và đang bán có khung thêm nhanh theo UC-18 1a, thẻ màu xám thì không. Trang không cache, đọc điểm từ DB qua `facade` của `catalog`.
5. Khách hàng bấm một sản phẩm để xem chi tiết (UC-12).

### Điểm đánh giá dùng chung
- Điểm trung bình là trung bình số sao của các đánh giá đang hiển thị của sản phẩm. Số lượt là số đánh giá đang hiển thị. Đánh giá ẩn không góp vào hai số này.
- Module `review` tính lại và lưu điểm vào `product_total_score_review` khi đánh giá được thêm, ẩn hoặc hiện lại, theo [UC-46](../review/UC-46-review-product.md) và [UC-47](../review/UC-47-moderate-reviews.md). Không còn lượt nào thì điểm lưu là 0.
- Làm tròn điểm trung bình bằng `ROUND_HALF_UP` khi lưu. Lưu và hiện 1 chữ số thập phân. Với 5, 4, 4 sao, lưu và hiện 4,3.
- Trang yêu thích đọc điểm trực tiếp từ DB.
- Thẻ chỉ hiện điểm trung bình, không hiện số lượt. Không có đánh giá đang hiển thị thì để trống chỗ điểm sao, không hiện 0.

## Alternative Flows
- **1a. Bỏ tim:** Khách hàng bấm nút tim của sản phẩm đã có trong danh sách (trên thẻ, trang chi tiết hoặc trang danh sách yêu thích); hệ thống xóa sản phẩm khỏi danh sách và đưa nút tim về trạng thái chưa chọn.
- **1b. Khách vãng lai bấm tim trên thẻ hoặc trang chi tiết:** hệ thống chuyển sang đăng nhập storefront kèm `return_url` nội bộ an toàn của trang đang xem. UC-02 1f kiểm tra đích. Trang chủ, trang sản phẩm (giữ query), trang ưu đãi và trang chi tiết đều hợp lệ. Ngoài danh sách hợp lệ của UC-02, dùng đích mặc định sau đăng nhập. Với đích hợp lệ, khách quay lại trang đó; hệ thống không tự thêm hoặc xóa wishlist_item. Nếu tài khoản chưa lưu sản phẩm thì tim chưa chọn và khách có thể bấm lại để thích; nếu đã lưu từ trước thì tim đã chọn, bảo toàn wishlist cũ. Thao tác bấm tim sau khi quay lại mới áp dụng Main Flow hoặc 1a.
- **4a. Danh sách rỗng:** hệ thống hiển thị "Bạn chưa có sản phẩm yêu thích".
- **4b. Sản phẩm đã ngừng bán:** sản phẩm (`product_status = INACTIVE`, hoặc sản phẩm đang bán chưa có biến thể có giá hợp lệ) vẫn nằm trong danh sách nhưng hiển thị màu xám kèm nhãn "Ngừng bán" và không mở được trang chi tiết; khách vẫn bỏ tim được.
- **4c. Sản phẩm hết hàng:** sản phẩm đang bán nhưng mọi biến thể có giá hợp lệ đều hết tồn vẫn nằm trong danh sách, hiển thị màu xám kèm nhãn "Hết hàng"; khách vẫn mở được trang chi tiết và bỏ tim được.

## Exceptions
- **E1. Sản phẩm đã có trong danh sách:** yêu cầu thêm trùng (ví dụ bấm tim hai lần liên tiếp từ hai thẻ) — hệ thống giữ một bản ghi duy nhất cùng thời điểm thêm ban đầu.
- **E2. Sản phẩm không tồn tại:** hệ thống báo "Không tìm thấy sản phẩm", không lưu.

## Postconditions
- Danh sách yêu thích của tài khoản có hoặc không có sản phẩm đúng theo thao tác; mỗi sản phẩm xuất hiện tối đa một lần.

## Acceptance Criteria

### AC-1: Thả tim sản phẩm
Given: Khách hàng đang đăng nhập, sản phẩm A chưa có trong danh sách yêu thích
When: Khách hàng bấm nút tim của sản phẩm A
Then: sản phẩm A được thêm vào danh sách yêu thích
And: nút tim của sản phẩm A hiển thị trạng thái đã chọn

### AC-2: Bỏ tim sản phẩm
Given: sản phẩm A đang có trong danh sách yêu thích của Khách hàng
When: Khách hàng bấm lại nút tim của sản phẩm A
Then: sản phẩm A bị xóa khỏi danh sách yêu thích
And: nút tim trở về trạng thái chưa chọn. Nếu thả tim lại, A có thời điểm `wishlist_item_added_at` mới.

### AC-3: Xem danh sách yêu thích
Given: Khách hàng đã thả tim sản phẩm A rồi sản phẩm B
When: Khách hàng mở trang "Danh sách yêu thích"
Then: hệ thống hiển thị sản phẩm B rồi đến sản phẩm A, kèm ảnh, tên và giá
And: các mục trùng thời điểm thêm được xếp theo `wishlist_item_product_key` tăng dần để vị trí giữa các trang ổn định

### AC-4: Không trùng sản phẩm
Given: sản phẩm A đã có trong danh sách yêu thích
When: hệ thống nhận thêm một yêu cầu thêm sản phẩm A cho cùng tài khoản
Then: danh sách vẫn chỉ có sản phẩm A một lần và giữ nguyên thời điểm thêm ban đầu

### AC-5: Khách vãng lai bấm tim
Given: người dùng chưa đăng nhập đang xem chi tiết sản phẩm A tại UC-12; tài khoản Khách hàng sẽ đăng nhập chưa lưu A vào wishlist
When: người dùng bấm nút tim của sản phẩm A
Then: hệ thống chuyển tới đăng nhập storefront kèm return_url nội bộ an toàn của trang chi tiết A và không lưu A chỉ vì lần bấm khi chưa đăng nhập
When: người dùng đăng nhập thành công
Then: hệ thống quay lại trang chi tiết A, nút tim chưa chọn, wishlist vẫn chưa có A; đăng nhập không tự thực hiện thích/bỏ thích
When: Khách hàng chủ động bấm tim tại trang chi tiết sau khi quay lại
Then: hệ thống thêm A theo Main Flow và hiển thị tim đã chọn

### AC-6: Danh sách rỗng
Given: Khách hàng chưa thả tim sản phẩm nào
When: Khách hàng mở trang "Danh sách yêu thích"
Then: hệ thống hiển thị "Bạn chưa có sản phẩm yêu thích"

### AC-7: Sản phẩm ngừng bán trong danh sách
Given: sản phẩm A trong danh sách yêu thích chuyển sang Ngừng bán
When: Khách hàng mở trang "Danh sách yêu thích"
Then: sản phẩm A vẫn hiển thị màu xám kèm nhãn "Ngừng bán"
And: sản phẩm A không mở được trang chi tiết
And: Khách hàng bỏ tim được sản phẩm A

### AC-8: Danh sách riêng theo tài khoản
Given: Khách hàng X đã thả tim sản phẩm A, Khách hàng Y chưa thả tim sản phẩm nào
When: Khách hàng Y mở trang "Danh sách yêu thích"
Then: sản phẩm A không xuất hiện trong danh sách của Y

### AC-9: Bảo toàn sản phẩm đã thích trước khi đăng nhập trở lại
Given: tài khoản Khách hàng X đã có sản phẩm A trong wishlist; X hiện chưa đăng nhập, mở trang chi tiết A và bấm tim để tới đăng nhập
When: X đăng nhập thành công qua UC-02 và quay lại trang chi tiết A theo return_url hợp lệ
Then: wishlist_item của A vẫn giữ nguyên, không bị tạo trùng hoặc xóa bởi việc đăng nhập
And: nút tim hiển thị đã chọn theo dữ liệu hiện có; chỉ thay đổi khi X chủ động thao tác tiếp

### AC-10: Số trên biểu tượng yêu thích đúng ở mọi trang
Given: danh sách yêu thích của Khách hàng có 3 sản phẩm, trong đó 1 sản phẩm hết hàng và 1 sản phẩm ngừng bán
When: Khách hàng mở bất kỳ trang storefront nào (kể cả trang 404)
Then: biểu tượng yêu thích ở thanh điều hướng hiển thị 3 ngay khi trang tải xong, không cần mở danh sách

### AC-11: Sản phẩm hết hàng trong danh sách
Given: sản phẩm B đang bán nhưng mọi biến thể có giá hợp lệ đều có tồn kho bằng 0; B có trong danh sách yêu thích của Khách hàng
When: Khách hàng mở danh sách yêu thích
Then: sản phẩm B hiển thị màu xám kèm nhãn "Hết hàng"
And: Khách hàng vẫn mở được trang chi tiết B và bỏ tim được B

### AC-12: Quay lại sau khi bấm tim trên thẻ
Given: khách vãng lai bấm tim A trên trang chủ, trang sản phẩm có bộ lọc, trang ưu đãi hoặc thẻ đề xuất trên chi tiết B
When: khách đăng nhập thành công từ từng trang với tài khoản đã lưu A hoặc chưa lưu A
Then: cả 4 trường hợp trở về đúng trang nguồn, giữ query của trang sản phẩm, tim phản ánh trạng thái đã lưu và có 0 thao tác thêm hoặc xóa tự động

### AC-13: Đích ngoài danh sách UC-02 1f
Given: khách bấm tim A rồi gửi 1 đích ngoài danh sách hợp lệ
When: đăng nhập thành công
Then: dùng đích mặc định UC-02 bước 7, không đổi danh sách yêu thích

### AC-14: Thẻ có điểm
Given: A có 5, 4, 4 sao hiển thị và 1 lượt 1 sao bị ẩn
When: khách xem danh sách yêu thích, thử cả thẻ thường và thẻ màu xám ở 4b, 4c
Then: thẻ A hiện 4,3 sao từ điểm 4,3, không có số lượt và có nút yêu thích. Khung thêm nhanh chỉ có trên thẻ thường

### AC-15: Thẻ chưa có điểm
Given: A chưa có đánh giá, B có đúng 1 lượt đã ẩn
When: khách xem danh sách yêu thích, thử cả thẻ thường và thẻ màu xám ở 4b, 4c
Then: cả 2 thẻ để trống điểm sao, không hiện 0 hay số lượt và đều có nút yêu thích

### AC-16: Cập nhật điểm trên thẻ
Given: A có 1 lượt 5 sao và điểm trong cache là 5,0
When: khách gửi thêm 3 sao, DB commit và Redis vẫn giữ điểm cũ
Then: tải lại danh sách yêu thích, thử cả thẻ thường và thẻ màu xám ở 4b, 4c thấy thẻ A hiện 4,0 sao

## Dependencies
- **Upstream UC:** UC-01 Đăng ký tài khoản, UC-02 Đăng nhập, UC-06 Tạo tài khoản, UC-10 Xem sản phẩm theo danh mục, UC-12 Xem chi tiết sản phẩm, UC-14 Quản lý sản phẩm, [UC-46](../review/UC-46-review-product.md), [UC-47](../review/UC-47-moderate-reviews.md)
- **Downstream UC:** UC-12 Xem chi tiết sản phẩm
- **External Systems:** không có

## Notes
- Thẻ sản phẩm còn hàng và đang bán trên trang yêu thích có khung thêm nhanh theo UC-18 1a.
- Áp dụng constraint cache danh sách (BR-GIAIDOAN1, Constraints chung).
- UC-02 kiểm tra đích return_url ở server; UC-38 không dùng đích quay lại để tự thực hiện hành động thích/bỏ thích.

### Quyết định đã chốt
- Nút tim có trên cả thẻ sản phẩm và trang chi tiết. Mọi thẻ hiện điểm sao khi có đánh giá hiển thị và có nút thêm nhanh, trừ thẻ màu xám theo UC-18 AC-20 (đã chốt 25/12/2026).
- UC thuộc module shopping (cùng giỏ hàng), đã chốt 20/11/2026.
- Khách vãng lai bấm tim trên trang chi tiết UC-12 đăng nhập xong quay lại bằng return_url nội bộ an toàn; không tự thêm/xóa wishlist_item, tim phản ánh dữ liệu đã lưu của tài khoản. Khách chủ động bấm tim sau khi quay lại để thay đổi (UC-12-Q8, developer yêu cầu đồng bộ tại Codex 23/11/2026).
- Wishlist là chức năng trong phạm vi MVP: khách thả tim để lưu sản phẩm vào một danh sách (đã chốt 15/11/2026).
- Mỗi sản phẩm chỉ xuất hiện 1 lần trong danh sách của một tài khoản (theo ERD: unique account + product).
- Sản phẩm ngừng bán hoặc hết hàng vẫn ở danh sách, hiển thị màu xám kèm nhãn "Ngừng bán" / "Hết hàng"; sản phẩm ngừng bán không mở được trang chi tiết. Số trên biểu tượng yêu thích đếm mọi sản phẩm trong danh sách và đúng trên mọi trang storefront (developer chốt 03/12/2026).
- Mỗi Khách hàng có đúng 1 danh sách yêu thích trong DB, tạo cùng lúc tạo tài khoản Khách hàng (UC-01, UC-06). Trang danh sách yêu thích luôn có danh sách để đọc / ghi, không tạo danh sách khi thả tim lần đầu (đã chốt 21/11/2026, Q39).
- Trang danh sách yêu thích sắp theo `wishlist_item_added_at` giảm dần, rồi `wishlist_item_product_key` tăng dần khi trùng thời điểm. Mỗi trang hiển thị 12 sản phẩm.
- Khách vãng lai bấm tim ở trang ưu đãi thì đăng nhập xong quay lại trang ưu đãi. (GD-92, đã chốt 26/12/2026)
- Làm tròn điểm trung bình bằng `ROUND_HALF_UP` khi lưu. Lưu và hiện 1 chữ số thập phân. (GD-101, đã chốt 26/12/2026)

### Giả định [GD]
Không còn giả định chờ duyệt.

## History
- v1 (2026-11-15): initial
- v2 (2026-11-15): theo data model v1 — sắp xếp theo thứ tự thêm, không dùng cột thời gian
- v3 (2026-11-21): bổ sung giả định tạo danh sách yêu thích cùng lúc tạo tài khoản Khách hàng
- v4 (2026-11-21): chốt tạo danh sách yêu thích cùng lúc tạo tài khoản Khách hàng (Q39)
- v5 (2026-11-22): chuyển quyết định module shopping ra khỏi phần giả định.
- v6 (2026-11-23): theo yêu cầu đồng bộ tại Codex, chốt Flow 1b từ trang chi tiết bằng return_url an toàn, không auto-like/unlike, bảo toàn dữ liệu wishlist; mở rộng AC-5 và thêm AC-9 cho sản phẩm đã thích từ trước. Giữ draft và các giả định khác.

- v7 (2026-11-23): merge main, giữ quyết định module shopping và contract quay lại từ UC-12, bảo toàn wishlist sau đăng nhập.
- v8 (2026-12-03): developer chốt hiển thị màu xám cho sản phẩm ngừng bán / hết hàng (4b, thêm 4c), số trên biểu tượng yêu thích đúng ở mọi trang; sửa AC-7, thêm AC-10, AC-11; chuyển giả định "Sản phẩm ngừng bán…" thành quyết định đã chốt.
- v9 (2026-12-03): thêm khung thêm nhanh vào thẻ trên trang yêu thích theo UC-18 1a (Lượt E).
- v10 (2026-12-09): lưu thời điểm thêm wishlist bằng timestamptz. Thêm tiêu chí sắp xếp ổn định và bảo toàn thời điểm khi gửi yêu cầu thêm trùng.
- v11 (2026-12-25): Mở rộng luồng đăng nhập từ thẻ, bổ sung điểm sao và hai nút trên mọi thẻ.
- v12 (2026-12-26): Cập nhật điểm sao và đích quay lại từ trang ưu đãi.

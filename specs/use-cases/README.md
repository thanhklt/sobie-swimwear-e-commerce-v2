# Use case theo module

**Nguồn:** [BR-GIAIDOAN1.md](../business-requirements/BR-GIAIDOAN1.md), [BR-GIAIDOAN2.md](../business-requirements/BR-GIAIDOAN2.md) (khi hai file khác nhau thì theo BR-GIAIDOAN2) và ERD `sobin_erd_english_formatted.drawio` (source_of_true). Không dựa vào bộ UC cũ (đã loại bỏ).

**Format:** *Template UC-XXX-Name.md* (Phụ lục A, SDD Ebook), bỏ Owner và Last updated. Mỗi UC ghi rõ BR liên quan, tác nhân (Actor) và Acceptance Criteria (Given/When/Then).

**Quy ước**
- Mã `UC-XX`, đánh số liên tục cho toàn dự án. Tên file: `UC-XX-<slug>.md`.
- Mỗi UC có trong *Notes*: "Quyết định đã chốt" (kèm "đã chốt 15/11/2026" hoặc "theo ERD") và "Giả định [GD]" (chờ developer quyết định). Bảng tổng hợp ở cuối file này.
- Test map theo AC: `test_ucXX_acN_<slug>` (pytest).

## Phạm vi thanh toán theo giai đoạn

- **Giai đoạn 1:** [UC-19](ordering/UC-19-place-order-cod.md) chỉ cho đặt đơn COD.
- **Giai đoạn 2:** khách chọn COD hoặc QR ở checkout. [UC-20](ordering/UC-20-place-order-qr.md) đặt đơn QR và hiển thị VietQR, [UC-24](ordering/UC-24-auto-cancel-overdue-qr-order.md) tự hủy đơn QR quá hạn, [UC-25](payment/UC-25-confirm-bank-transfer.md) đối soát qua SePay, [UC-48](payment/UC-48-search-bank-transactions.md) tra cứu giao dịch. Lựa chọn QR chỉ mở khi đặt đơn, đối soát và tự hủy đều đã hoàn thành. Các nhánh và tiêu chí riêng về QR trong use case liên quan cũng thuộc giai đoạn 2.

## Tác nhân

| Tác nhân | Mô tả |
|---|---|
| Khách vãng lai | Người dùng chưa đăng nhập |
| Khách hàng | Người tự đăng ký trên website, hoặc được Admin tạo tài khoản, để mua hàng |
| Nhân viên | Tài khoản nội bộ, thực hiện mọi thao tác vận hành cửa hàng |
| Admin | Tài khoản nội bộ, chỉ quản lý tài khoản: tạo tài khoản mọi vai trò và đổi vai trò qua lại giữa Nhân viên và Admin |
| Hệ thống | Tác vụ tự động (tự xuất hóa đơn, tính mức giảm, tự cộng lại tồn kho và tự hủy đơn QR ở giai đoạn 2) |
| Trang giả lập vận chuyển | 1 trang, không cần đăng nhập; đơn "Chờ lấy hàng" có nút "Đã nhận hàng", đơn "Đang giao" có nút "Đã giao" / "Giao không thành công" |
| SePay (giai đoạn 2) | Dịch vụ bên thứ 3 theo dõi biến động số dư tài khoản cửa hàng, gửi webhook về website khi nhận tiền (thay trang giả lập chuyển khoản, chốt 20/11/2026) |

## Module (đã chốt 20/11/2026)

Dự án là modular monolith gồm 13 module (thêm `content` và `review` ở giai đoạn 2, chốt 25/12/2026). Một module dùng chung một tên cho: thư mục UC ở đây, schema PostgreSQL, `TableGroup` trong [data_model_v2.dbml](../entity-model/data_model_v2.dbml) và package code `app/modules/<module>/`. `shipping`, `reporting`, `notification` và `search` không có bảng riêng.

| Module | BR | Phạm vi | Bảng (schema cùng tên) |
|---|---|---|---|
| [identity](identity/) | BR-001 | Vai trò, tài khoản (gồm thông tin cá nhân), đăng nhập, phiên đăng nhập, quản lý tài khoản | role, account, session |
| [catalog](catalog/) | BR-002 | Trang bán hàng, sản phẩm, biến thể, giá bán theo size, phân loại, ảnh | category, collection, gender, size, product, product_collection, variant, gallery |
| [shopping](shopping/) | BR-002, BR-003 | Giỏ hàng, danh sách yêu thích | cart, cart_item, wishlist, wishlist_item |
| [ordering](ordering/) | BR-003 | Đặt hàng COD, vòng đời đơn, hủy đơn, hóa đơn. Giai đoạn 2 bổ sung đặt hàng QR và tự hủy đơn QR quá hạn | payment (phương thức), order, order_detail, order_status_history, invoice |
| [payment](payment/) | BR-006 | Giai đoạn 2: webhook SePay, tự đối soát chuyển khoản | bank_transaction (giai đoạn 2) |
| [promotion](promotion/) | BR-004 | Chiến dịch, 3 loại khuyến mãi, tính mức giảm | campaign, promotion, product_promotion, order_promotion, code_promotion |
| [inventory](inventory/) | BR-005 | Nhà cung cấp, phiếu nhập, tồn kho, giá vốn | supplier, goods_receipt, goods_receipt_detail (tồn kho, giá vốn lưu ở `catalog.variant`, đọc/ghi qua facade catalog — 06/12/2026) |
| [shipping](shipping/) | BR-006 | Bàn giao vận chuyển, trang giả lập vận chuyển | (không có — đổi trạng thái đơn qua service của ordering) |
| [reporting](reporting/) | BR-007, BR-002 | Dashboard; tác vụ tổng hợp bán chạy cho trang chủ (đã chốt 22/11/2026, UC-09; catalog phụ trách hiển thị) | (không có — đọc qua service của module khác) |
| notification | BR-001 | Gửi email OTP cho UC-01 và UC-42, không có thư mục UC | (không có) |
| [search](search/) | BR-001, BR-002, BR-003 | Tìm kiếm toàn cục theo vai trò qua facade, không có bảng riêng |
| [content](content/) | BR-009 | Giai đoạn 2: bài viết Góc SOBIE | article |
| [review](review/) | BR-011 | Giai đoạn 2: đánh giá sản phẩm | review |

Module giao tiếp qua service công khai; không đọc / ghi bảng hoặc gọi repository của module khác (AGENTS.md).

## Danh mục use case

| ID | Tên | Module | BR | Tác nhân |
|---|---|---|---|---|
| [UC-01](identity/UC-01-register-account.md) | Đăng ký tài khoản | identity | BR-001 | Khách vãng lai |
| [UC-02](identity/UC-02-login.md) | Đăng nhập | identity | BR-001 | Khách hàng, Nhân viên, Admin |
| [UC-03](identity/UC-03-logout.md) | Đăng xuất `[GD]` | identity | BR-001 | Khách hàng, Nhân viên, Admin |
| [UC-04](identity/UC-04-update-customer-profile.md) | Cập nhật hồ sơ khách hàng | identity | BR-001 | Khách hàng |
| [UC-05](identity/UC-05-change-password.md) | Đổi mật khẩu | identity | BR-001 | Khách hàng; Nhân viên, Admin `[GD]` |
| [UC-06](identity/UC-06-create-account.md) | Admin tạo tài khoản (mọi vai trò) | identity | BR-001 | Admin |
| [UC-07](identity/UC-07-edit-account.md) | Sửa tài khoản | identity | BR-001 | Admin |
| [UC-08](identity/UC-08-lock-unlock-account.md) | Khóa và mở khóa tài khoản | identity | BR-001 | Admin, Nhân viên (chỉ Khách hàng) |
| [UC-09](catalog/UC-09-view-home-page.md) | Xem trang chủ | catalog | BR-002 | Khách vãng lai, Khách hàng |
| [UC-10](catalog/UC-10-browse-category.md) | Xem sản phẩm theo danh mục | catalog | BR-002 | Khách vãng lai, Khách hàng |
| [UC-11](catalog/UC-11-search-products.md) | Tìm kiếm sản phẩm | catalog | BR-002 | Khách vãng lai, Khách hàng |
| [UC-12](catalog/UC-12-view-product-detail.md) | Xem chi tiết sản phẩm | catalog | BR-002 | Khách vãng lai, Khách hàng |
| [UC-13](catalog/UC-13-view-info-pages.md) | Xem trang giới thiệu, chính sách, FAQ | catalog | BR-002 | Khách vãng lai, Khách hàng |
| [UC-14](catalog/UC-14-manage-products.md) | Quản lý sản phẩm | catalog | BR-002 | Nhân viên |
| [UC-15](catalog/UC-15-manage-variants.md) | Quản lý biến thể theo size | catalog | BR-002 | Nhân viên |
| [UC-16](catalog/UC-16-manage-size-prices.md) | Quản lý giá bán theo size | catalog | BR-002 | Nhân viên |
| [UC-17](catalog/UC-17-manage-taxonomy.md) | Quản lý danh mục và bộ sưu tập (giới tính, size cố định theo seed, 06/12/2026) | catalog | BR-002 | Nhân viên |
| [UC-18](shopping/UC-18-manage-cart.md) | Quản lý giỏ hàng | shopping | BR-003 | Khách vãng lai, Khách hàng |
| [UC-19](ordering/UC-19-place-order-cod.md) | Đặt hàng thanh toán COD | ordering | BR-003 | Khách hàng |
| [UC-20](ordering/UC-20-place-order-qr.md) | Đặt hàng thanh toán chuyển khoản QR **(giai đoạn 2)** | ordering | BR-003 | Khách hàng |
| [UC-21](ordering/UC-21-track-order.md) | Theo dõi đơn hàng | ordering | BR-003 | Khách hàng |
| [UC-22](ordering/UC-22-cancel-order.md) | Hủy đơn hàng | ordering | BR-003 | Khách hàng, Nhân viên |
| [UC-23](ordering/UC-23-confirm-order.md) | Xác nhận đơn hàng | ordering | BR-003 | Nhân viên |
| [UC-24](ordering/UC-24-auto-cancel-overdue-qr-order.md) | Tự hủy đơn chuyển khoản quá hạn **(giai đoạn 2)** | ordering | BR-003 | Hệ thống |
| [UC-25](payment/UC-25-confirm-bank-transfer.md) | Tự đối soát chuyển khoản qua webhook SePay **(giai đoạn 2)** | payment | BR-006 | SePay |
| [UC-26](ordering/UC-26-issue-invoice.md) | Tự xuất hóa đơn | ordering | BR-003 | Hệ thống |
| [UC-27](ordering/UC-27-view-invoice.md) | Xem hóa đơn | ordering | BR-003 | Khách hàng, Nhân viên |
| [UC-28](promotion/UC-28-manage-product-promotion.md) | Quản lý khuyến mãi theo sản phẩm | promotion | BR-004 | Nhân viên |
| [UC-29](promotion/UC-29-manage-order-promotion.md) | Quản lý khuyến mãi theo giá trị hóa đơn | promotion | BR-004 | Nhân viên |
| [UC-30](promotion/UC-30-manage-vouchers.md) | Quản lý voucher | promotion | BR-004 | Nhân viên |
| [UC-31](promotion/UC-31-calculate-order-discount.md) | Tính mức giảm cho đơn hàng | promotion | BR-004 | Hệ thống, Khách hàng (nhập voucher) |
| [UC-32](inventory/UC-32-manage-suppliers.md) | Quản lý nhà cung cấp | inventory | BR-005 | Nhân viên |
| [UC-33](inventory/UC-33-create-goods-receipt.md) | Lập phiếu nhập | inventory | BR-005 | Nhân viên |
| [UC-34](inventory/UC-34-confirm-goods-receipt.md) | Xác nhận phiếu nhập | inventory | BR-005 | Nhân viên |
| [UC-35](inventory/UC-35-restock-failed-delivery.md) | Tự cộng lại tồn kho khi giao không thành công | inventory | BR-005 | Hệ thống |
| [UC-36](shipping/UC-36-update-shipment-status.md) | Cập nhật trạng thái giao hàng (trang giả lập) | shipping | BR-006 | Trang giả lập vận chuyển |
| [UC-37](reporting/UC-37-view-dashboard.md) | Xem dashboard | reporting | BR-007 | Nhân viên |
| [UC-38](shopping/UC-38-manage-wishlist.md) | Quản lý danh sách yêu thích | shopping | BR-002 | Khách hàng |
| [UC-39](inventory/UC-39-view-stock.md) | Xem tồn kho | inventory | BR-005 | Nhân viên |
| [UC-40](shipping/UC-40-hand-over-to-shipping.md) | Bàn giao đơn cho vận chuyển | shipping | BR-006 | Nhân viên |
| [UC-41](search/UC-41-portal-global-search.md) | Tìm kiếm toàn cục trên portal | search | BR-001, BR-002, BR-003 | Nhân viên, Admin |
| [UC-42](identity/UC-42-reset-forgotten-password.md) | Quên mật khẩu **(giai đoạn 2)** | identity | BR-010 | Khách hàng |
| [UC-43](promotion/UC-43-view-offers-page.md) | Xem trang ưu đãi **(giai đoạn 2)** | promotion | BR-012 | Khách vãng lai, Khách hàng |
| [UC-44](content/UC-44-view-articles.md) | Xem bài viết Góc SOBIE **(giai đoạn 2)** | content | BR-009 | Khách vãng lai, Khách hàng |
| [UC-45](content/UC-45-manage-articles.md) | Quản lý bài viết Góc SOBIE **(giai đoạn 2)** | content | BR-009 | Nhân viên |
| [UC-46](review/UC-46-review-product.md) | Đánh giá sản phẩm **(giai đoạn 2)** | review | BR-011 | Khách hàng |
| [UC-47](review/UC-47-moderate-reviews.md) | Quản lý đánh giá **(giai đoạn 2)** | review | BR-011 | Nhân viên |
| [UC-48](payment/UC-48-search-bank-transactions.md) | Tra cứu giao dịch chuyển khoản **(giai đoạn 2)** | payment | BR-006 | Nhân viên |

## Trạng thái đơn dùng chung (đã chốt 15/11/2026, cập nhật 20/11/2026)

```
Chưa xử lý ──(UC-23 xác nhận)──► Đã xác nhận ──(UC-40 bàn giao)──► Chờ lấy hàng ──(UC-36 "Đã nhận hàng")──► Đang giao ──(UC-36 "Đã giao")──► Giao thành công      (UC-26 tự xuất hóa đơn)
    │                                │                                  │                                          └──(UC-36)──────────────► Giao không thành công (UC-35 tự cộng lại tồn kho)
    └────────────────────────────────┴──────────────────────────────────┴──► Đã hủy
        UC-22: khách hủy khi "Chưa xử lý"; Nhân viên hủy (nhập lý do) khi "Chưa xử lý" / "Đã xác nhận" / "Chờ lấy hàng"
```
- Không còn thao tác "Từ chối" và trạng thái "Bị từ chối" (đã chốt 20/11/2026).
- Đơn COD chuyển sang "Đã thanh toán" khi giao thành công (UC-26).
- Giai đoạn 2: đơn QR chuyển sang "Đã thanh toán" khi đối soát thành công (UC-25). Đơn QR chưa thanh toán quá 24 giờ tự chuyển sang "Đã hủy" (UC-24).
- Mỗi lần đơn đổi trạng thái, hệ thống lưu lịch sử thay đổi (theo ERD).

## Quyết định đã chốt (15/11/2026)

| Chủ đề | Quyết định | UC |
|---|---|---|
| Trạng thái đơn | Bộ trạng thái như sơ đồ trên; Nhân viên bàn giao vận chuyển thì đơn sang "Chờ lấy hàng", đơn vị vận chuyển bấm "Đã nhận hàng" thì sang "Đang giao" (cập nhật 20/11/2026) | UC-19, UC-21–UC-23, UC-36, UC-40; UC-24 (giai đoạn 2) |
| Hủy đơn | Cộng lại tồn kho và hoàn lượt voucher. Khách hủy khi "Chưa xử lý"; Nhân viên hủy đến trước khi vận chuyển nhận hàng, bắt buộc nhập lý do, khách không thấy lý do; không còn "Từ chối" (cập nhật 20/11/2026) | UC-22, UC-23, UC-31; UC-24 (giai đoạn 2) |
| Phân quyền | Admin chỉ quản lý tài khoản (tạo được tài khoản mọi vai trò, dùng ngay không bắt buộc đổi mật khẩu — 20/11/2026) và đổi vai trò giữa Nhân viên và Admin; Nhân viên vận hành cửa hàng; Admin không xem hóa đơn, dashboard | UC-02, UC-06, UC-07, UC-14, UC-23, UC-27, UC-37 |
| Đổi vai trò | Chỉ đổi qua lại giữa Nhân viên và Admin; không đổi Khách hàng ↔ Nhân viên/Admin (chốt lại 20/11/2026); có hiệu lực ngay; tài khoản đang đăng nhập bị đăng xuất; tài khoản được cấp mã mới (`NV-` ↔ `AD-`) | UC-07 |
| Tài khoản | Account gồm email, SĐT (unique), mật khẩu, vai trò, trạng thái và họ tên, ngày sinh, địa chỉ; không có username; không còn hồ sơ riêng theo vai trò (21/11/2026). Mã `KH-` / `NV-` / `AD-` do hệ thống cấp, bộ đếm riêng từng loại; ngày sinh bắt buộc với Nhân viên, Admin | UC-01, UC-02, UC-04, UC-06, UC-07 |
| Mật khẩu | Băm bằng bcrypt (21/11/2026) | UC-01, UC-05, UC-06 |
| Mã khách hàng | Ngày đăng ký trong mã `KH-` lấy theo giờ `Asia/Ho_Chi_Minh` (21/11/2026) | UC-01, UC-06 |
| Giỏ hàng, danh sách yêu thích | Mỗi Khách hàng có 1 giỏ và 1 danh sách yêu thích, tạo cùng transaction tạo tài khoản Khách hàng; identity gọi service công khai của shopping (21/11/2026, Q39) | UC-01, UC-06, UC-18, UC-38 |
| Đăng ký / đăng nhập | Đăng ký nhập đủ email và SĐT; đăng nhập bằng một trong hai | UC-01, UC-02 |
| Cổng đăng nhập | Storefront chỉ cho Khách hàng; Nhân viên / Admin đăng nhập ở storefront bị báo "Thông tin đăng nhập không đúng"; Nhân viên và Admin dùng portal quản trị riêng (21/11/2026) | UC-02 |
| Quay lại sau đăng nhập | Khách hàng đăng nhập storefront từ checkout hoặc tim trên chi tiết được quay lại theo return_url nội bộ hợp lệ của hai luồng này. Danh sách đích được phép xem UC-02 1f, giai đoạn 2 thêm trang đơn hàng của khách (25/12/2026). Server kiểm tra đích sau chuẩn hóa, chặn URL ngoài/dạng //, gạch chéo ngược/ký tự điều khiển/biến thể mã hóa tới đích bị cấm; đích không hợp lệ dùng nhánh mặc định. Giữ kiểm tra vai trò/cổng, không dùng đích storefront ở portal quản trị và không tự thay đổi wishlist (UC-12-Q8; yêu cầu đồng bộ tại Codex 23/11/2026) | UC-02, UC-12, UC-19, UC-38; UC-20 (giai đoạn 2) |
| Quên mật khẩu | Khách hàng tự đặt lại ở storefront bằng OTP email, xong thì mọi phiên kết thúc và khách đăng nhập lại. Portal không có nút này (25/12/2026, thay quyết định 21/11/2026) | UC-02, UC-42 |
| Tính thử ưu đãi | Không làm công cụ riêng. Popup tạo voucher và khuyến mãi theo hóa đơn ghi số tiền giảm theo đơn tối thiểu; đơn tối thiểu 0đ thì lấy ví dụ đơn 500.000đ (25/12/2026, thay quyết định 05/12/2026) | UC-29, UC-30, UC-31 |
| Xác thực | Website SSR nên dùng phiên phía server lưu ở `identity.session`, không dùng JWT; cookie `HttpOnly`, `Secure`, `SameSite=Lax`, kiểm tra header `Origin` ở mọi request ghi; hạn phiên Khách hàng 30 phút, Nhân viên / Admin 1 giờ, tính từ lần thao tác cuối; rate limit theo IP: đăng nhập 5 lần/phút (21/11/2026) | UC-02, UC-03 |
| Kết thúc phiên | Đổi vai trò, khóa, đổi mật khẩu xóa mọi `identity.session` của tài khoản → mọi phiên kết thúc ngay (đổi mật khẩu kết thúc cả phiên hiện tại); đăng xuất xóa phiên hiện tại, có hiệu lực ngay (21/11/2026) | UC-03, UC-05, UC-07, UC-08 |
| Cache | Không phải danh sách nào cũng cache. Chỉ dữ liệu công khai cache ở Redis (cache dữ liệu, không cache HTML): danh mục, thuộc tính, danh sách sản phẩm theo danh mục, trang chủ (TTL tối đa 1 giờ, xóa key sau khi commit theo BR-GIAIDOAN1), khuyến mãi, trang ưu đãi, thanh ưu đãi, khối Đánh giá, danh sách bài Góc SOBIE và khối bán chạy. Theo GD-134, GET key, có thì dùng, thiếu hoặc Redis lỗi thì SELECT PostgreSQL, SET kèm TTL rồi trả dữ liệu. Ghi log HIT hoặc MISS kèm tên key. Không cache: kết quả tìm kiếm, mọi trang / danh sách cần đăng nhập (kể cả portal quản trị), dashboard. Header: không trang HTML nào `public`; trang công khai `private, no-cache`, không dùng `ETag`; trang cần đăng nhập `no-store`; `Vary: HX-Request`; CSS/JS nội bộ nạp qua `static_url()` với `?v=<8 ký tự đầu SHA-256>` và `Cache-Control: public, max-age=31536000, immutable`; ảnh tĩnh không đánh phiên bản, chỉ dùng `ETag`/`Last-Modified` mặc định (21/11/2026, cập nhật cho SSR; file tĩnh cập nhật 26/12/2026 theo BR-GIAIDOAN1) | Mọi UC có danh sách |
| Lỗi Redis sau khi DB commit | Chỉ xóa key sau khi PostgreSQL commit. Xóa lỗi thì thử lại tối đa 3 lần, vẫn lỗi thì ghi log cảnh báo, giữ kết quả đã commit và chờ TTL (GD-134). Key trang ưu đãi, thanh ưu đãi và khối Đánh giá có TTL 5 phút, rút ngắn nếu sắp đến mốc bắt đầu hoặc kết thúc chiến dịch. Các key catalog cũ giữ TTL tối đa 1 giờ. Thử lại tối đa 3 lần khi xóa lỗi áp dụng cho mọi key catalog hiện có. (GD-145) | UC dùng cache |
| Chặn mua từ dữ liệu storefront cũ | UC-18 kiểm tra trạng thái sản phẩm cha, giá và tồn kho size trực tiếp từ DB. UC-19 và UC-20 (giai đoạn 2) kiểm tra lại dưới khóa sản phẩm cha. Nếu sản phẩm đã Ngừng bán, hệ thống từ chối toàn bộ yêu cầu đặt đơn và giữ nguyên giỏ, tồn kho và lượt ưu đãi. | UC-18, UC-19; UC-20 (giai đoạn 2) |
| Các khối trang chủ | 10 khối theo BR-008. Bỏ khối Hàng mới. Bộ sưu tập Nhân viên chọn, không giới hạn số bộ, mỗi bộ tối đa 4 sản phẩm hợp lệ: còn hàng trước, sau đó mới nhất. Khối động không có dữ liệu thì ẩn (25/12/2026, thay quyết định 22/11/2026) | UC-09, UC-17 |
| Khối bán chạy trang chủ | Tối đa 10 sản phẩm hợp lệ trong top 15 theo tổng số lượng bán, tính đơn chuyển sang "Giao thành công" trong 168 giờ UTC, còn hàng trước. Trang bán chạy trong tuần hiện tối đa 15. Không lấy ngoài top 15. Lọc hiển thị không đổi thống kê reporting (25/12/2026, thay quyết định 22/11/2026) | UC-09, UC-11 |
| Ranh giới khối bán chạy trang chủ | reporting tổng hợp qua service ordering và ghi Redis; catalog đọc top 15, lọc dữ liệu sản phẩm/biến thể hiện hành trong module catalog trước giới hạn 10, độc lập việc xóa key `catalog:products` thành công hay lỗi; lấy khuyến mãi qua service promotion; tồn kho đọc ngay trong module catalog (`catalog.variant`, 06/12/2026). Redis trống/lỗi thì gọi service reporting tính lại qua service ordering (22/11/2026, UC-09-Q2; cập nhật 23/11/2026) | UC-09 |
| Trang danh mục | Lọc theo giới tính, size, danh mục, bộ sưu tập; sắp xếp mặc định mới nhất | UC-10 |
| Sản phẩm (ERD) | 1 giới tính, đúng 1 danh mục (`catalog.product.product_category_key`, bắt buộc, quyết định loại size), 0..N bộ sưu tập. Danh mục gán khi tạo sản phẩm (UC-14); tại UC-17 chỉ chuyển sản phẩm sang danh mục cùng loại size, tạo danh mục không chọn sản phẩm; gắn/gỡ bộ sưu tập tại UC-17; không phụ thuộc phiếu nhập; ảnh (gallery) theo sản phẩm, có thứ tự; review để giai đoạn 2 (cập nhật 11/12/2026, Issue #72) | UC-10, UC-11, UC-12, UC-14, UC-17 |
| Giá bán | Theo từng size, có thể đặt hoặc đổi giá kể cả sau xác nhận nhập kho. Giá bán độc lập với giá nhập và giá vốn. | UC-12, UC-16 |
| Tập biến thể tính giá và nhãn tồn kho | Chỉ biến thể có variant_sell_price > 0 tham gia min giá thẻ và min-max chi tiết khi có tập hợp lệ; không xét tồn khi tính giá. Nhãn Hết hàng trên thẻ khi không có biến thể trong tập này còn tồn khả dụng > 0 (23/11/2026, UC-10-Q9; duyệt đồng bộ tại Codex) | UC-09, UC-10, UC-11, UC-12 |
| Sản phẩm đủ điều kiện xuất hiện trong danh sách | Sản phẩm cha ACTIVE có ít nhất một biến thể giá > 0; loại từng sản phẩm không đủ điều kiện trước tổng số/tổng trang/giới hạn hiển thị. Không đổi trạng thái DB, không ẩn vì hết tồn. Danh sách rỗng không sinh trang 0 (23/11/2026, UC-10-Q10; duyệt tại Codex) | UC-09, UC-10, UC-11 |
| URL chi tiết không còn biến thể hợp lệ | Sản phẩm cha ACTIVE nhưng không còn biến thể có giá hợp lệ vẫn trả HTTP 200, hiện tên/mô tả/ảnh và "Sản phẩm tạm ngừng kinh doanh", không hiện khoảng giá, vô hiệu hóa size/số lượng/thêm giỏ. Cha INACTIVE hoặc không tồn tại vẫn 404 (UC-12-Q9b, chốt và đồng bộ tại Codex 23/11/2026) | UC-12 |
| Trang thông tin | Giới thiệu, chính sách, FAQ có nội dung cố định; đổi trả cố định 7 ngày, khớp giữa trang chủ, Chính sách và FAQ (25/12/2026) | UC-13 |
| Lỗi 404 HTMX trang thông tin | Giữ HTTP 404, dùng htmx:beforeSwap cho riêng response 404 với target #main-content để hiện lỗi trong DOM; không bật swap mọi 4xx/5xx, không thay lỗi session 401/403 (UC-13-Q5, chốt 23/11/2026; đồng bộ tại Codex) | UC-13 |
| Lịch sử HTMX và phiên | `no-store` chỉ kiểm soát HTTP cache. Layout có nội dung gắn với phiên phải có `hx-history="false"` trước khi rời trang; `historyRestoreAsHxRequest = false` để Back/Forward yêu cầu trang đầy đủ và server kiểm tra lại phiên, không khôi phục DOM riêng của phiên đã đăng xuất (review PR #7, 23/11/2026; UC-13 AC-9) | UC-13, layout chung |
| Wishlist | Khách hàng thả tim lưu sản phẩm; mỗi sản phẩm 1 lần trong danh sách | UC-38 |
| Tim sau đăng nhập từ trang chi tiết | Chỉ quay lại trang, không tự thích/bỏ thích. Tim phản ánh wishlist đã lưu: chưa có thì chưa chọn, đã có thì đã chọn; khách chủ động thao tác tiếp để thay đổi (UC-12-Q4/Q8, đồng bộ UC-38 tại Codex 23/11/2026) | UC-12, UC-38 |
| Khuyến mãi | Giảm theo %, không có mức tối đa; mỗi đơn tối đa 1 khuyến mãi theo hóa đơn hoặc voucher; bằng nhau ưu tiên voucher | UC-28 → UC-31 |
| Số lượng khuyến mãi | Có số lượng được áp dụng và số đã dùng; khuyến mãi theo sản phẩm không giới hạn, hiệu lực theo thời gian chiến dịch | UC-28, UC-29, UC-30 |
| Thời gian khuyến mãi | Khuyến mãi theo sản phẩm gắn đúng 1 sản phẩm. Cả ba loại không có ngày riêng, có hiệu lực theo thời gian chiến dịch; hết hiệu lực khi chiến dịch tới ngày kết thúc hoặc Nhân viên ngừng trước hạn (giữ nguyên ngày kết thúc) (26/12/2026) | UC-28, UC-29, UC-30 |
| Admin | Admin được tự đổi vai trò và tự khóa chính mình; hệ thống luôn có ít nhất 1 Admin đang hoạt động — chặn đổi vai trò và chặn khóa Admin đang hoạt động cuối cùng (20/11/2026) | UC-07, UC-08 |
| Quyền Nhân viên | Nhân viên được khóa và mở khóa tài khoản Khách hàng; không được khóa hoặc mở khóa tài khoản nội bộ (dev đổi 11/12/2026) | UC-07, UC-08 |
| Giỏ khách vãng lai | Lưu ở `localStorage`; giỏ không lưu giá, luôn hiển thị giá hiện tại (20/11/2026) | UC-18 |
| Lý do hủy | Lưu ở `order_status_history_note` (20/11/2026) | UC-22 |
| Trạng thái khuyến mãi | Lưu cờ bật / tắt; trạng thái hiển thị Sắp diễn ra / Đang hiệu lực / Đã kết thúc được tính ra; đã kết thúc thì không bật lại (26/12/2026) | UC-28, UC-29, UC-30 |
| Voucher (ERD) | Có giá trị đơn tối thiểu; chỉ giới hạn tổng lượt dùng; mã lưu đúng như Nhân viên nhập, kiểm tra trùng không phân biệt hoa thường (05/12/2026) | UC-30, UC-31 |
| Nhà cung cấp | Gồm tên, SĐT, email, địa chỉ | UC-32 |
| Tồn kho | Chỉ Nhân viên xem; mỗi dòng gồm tên sản phẩm, size, số lượng tồn, không thêm cột Danh mục (06/12/2026); 20 biến thể/trang, sắp theo tên sản phẩm tăng dần, trùng tên thì theo SKU tăng dần. Tìm tên chứa từ khóa, không phân biệt hoa/thường, có phân biệt dấu; kết hợp được với lọc danh mục, giữ điều kiện khi chuyển trang. Đánh dấu tồn ≤ 5, gồm cả tồn 0; không hiển thị giá vốn; vẫn hiển thị biến thể thuộc sản phẩm ngừng bán. Không sửa tay tồn kho, không cache, đọc DB mỗi request; tồn mới hiển thị ở lần yêu cầu xem tiếp theo (22/11/2026) | UC-39 |
| Trang giả lập | Chỉ còn trang giả lập vận chuyển, không cần đăng nhập, 1 trang (cập nhật 20/11/2026) | UC-36 |
| Thanh toán chuyển khoản (giai đoạn 2) | Dùng chung 1 tài khoản; SePay gửi webhook, hệ thống tự đối soát; nội dung `SOBIE` + mã đơn; thừa tiền vẫn khớp, thiếu là không khớp, không cộng dồn; không khớp thì khách liên hệ cửa hàng (20/11/2026) | UC-20, UC-25 |
| Mã đơn hàng | 8 ký tự ngẫu nhiên Crockford Base32, UNIQUE, trùng thì sinh lại (20/11/2026) | UC-19, UC-20 (giai đoạn 2) |
| Phí vận chuyển | 1 biến môi trường cho mọi đơn, mặc định 12.000đ. Demo QR giai đoạn 2 dùng sản phẩm `SP-0199` giá 2.000đ (20/11/2026, 27/12/2026) | UC-19, UC-31; UC-20 (giai đoạn 2) |
| Hóa đơn | Tự xuất khi giao thành công; khách và Nhân viên chỉ xem (20/11/2026) | UC-26, UC-27 |
| Hóa đơn (ERD) | Lưu snapshot thông tin đơn lúc xuất | UC-26 |
| Dashboard | Bỏ chỉ số hiệu quả khuyến mãi | UC-37 |
| Kỳ ghi nhận trên dashboard | Doanh thu, lợi nhuận gộp và sản phẩm bán chạy tính theo ngày đơn chuyển sang "Giao thành công" (22/11/2026). Doanh thu là tiền hàng sau giảm, không gồm phí vận chuyển. Tổng quan lấy Top 3, tab Sản phẩm bán chạy lấy Top 10 theo số lượng bán. Thống kê xếp Top 10 theo doanh thu sau giảm. | UC-37 |
| Kỳ ghi nhận tiền nhập hàng | Cộng tiền các phiếu nhập đã xác nhận theo ngày lập phiếu và nhóm theo nhà cung cấp (22/11/2026) | UC-37 |
| Bảng size | Bộ bảng size tham khảo hard-code dùng chung cả cửa hàng, gồm ba bảng Nữ, Nam, Trẻ em và hai bảng chân vịt, giày đi biển; liên kết nằm ở footer (25/12/2026, làm rõ 27/12/2026) | UC-12, UC-13, UC-14 |
| Giá theo size | Giữ `variant_sell_price`; mỗi size có một biến thể và một giá bán | UC-16 |
| Từ chối đơn | Bỏ hẳn thao tác từ chối; Nhân viên dùng "Hủy đơn" có lý do (cập nhật 20/11/2026) | UC-22, UC-23 |
| Lịch sử thanh toán | Đổi trạng thái thanh toán không ghi vào lịch sử trạng thái đơn | UC-26; UC-25 (giai đoạn 2) |
| Sửa khuyến mãi | Khuyến mãi đã tạo không được sửa, chỉ ngừng; tạo có popup xác nhận | UC-28 → UC-31 |
| Tra cứu khuyến mãi | Không có tên, nhận diện bằng mã `KM-<4 số>`; danh sách khuyến mãi theo sản phẩm, hóa đơn và voucher lọc theo khoảng thời gian — hiện khuyến mãi có thời gian hiệu lực giao với khoảng chọn (kể cả một phần) (26/12/2026) | UC-28, UC-29, UC-30 |
| Nhà cung cấp | Có trạng thái Đang hợp tác / Ngừng hợp tác; chỉ chọn nhà cung cấp Đang hợp tác khi lập phiếu | UC-32, UC-33 |
| Xóa nhà cung cấp | Cho phép xóa hẳn khi chưa có phiếu nhập; nếu có phiếu tham chiếu ở bất kỳ trạng thái nào thì từ chối xóa và gợi ý ngừng hợp tác (22/11/2026) | UC-32 |
| Tên nhà cung cấp | Bắt buộc, không trùng với NCC khác kể cả NCC ngừng hợp tác; so sánh bỏ khoảng trắng đầu/cuối, không phân biệt hoa/thường nhưng phân biệt dấu tiếng Việt; khi sửa loại trừ chính NCC đang sửa (22/11/2026) | UC-32 |
| Danh sách nhà cung cấp | Có phân trang, tìm theo tên chứa từ khóa; tìm kiếm bỏ khoảng trắng đầu/cuối của tên và từ khóa, không phân biệt hoa/thường nhưng phân biệt dấu tiếng Việt (22/11/2026) | UC-32 |
| Giá nhập | Số nguyên VND ≥ 0 (21/11/2026) | UC-33 |
| Phiếu nhập | Không lưu người / thời điểm xác nhận | UC-34 |
| Phiếu nhập — xử lý đồng thời | Sửa/hủy/xác nhận cùng khóa dòng phiếu rồi kiểm tra lại DRAFT trong transaction; xác nhận khóa sản phẩm rồi biến thể qua Service Catalog (khóa dòng biến thể bao gồm tồn kho/giá vốn trên `catalog.variant`, bỏ `inventory.stock` 06/12/2026) và xóa key `catalog:products` sau commit thành công (22/11/2026, đổi sang xóa key 03/12/2026) | UC-33, UC-34 |
| Phiếu nhập — lỗi cache sau commit | Vẫn báo xác nhận thành công, giữ dữ liệu đã commit, ghi log lỗi cache kèm mã phiếu; thử lại khi xóa key catalog theo GD-134 và GD-145 | UC-34 |
| Phiếu nhập — NCC ngừng hợp tác | Chặn chọn/lưu với NCC ngừng hợp tác; vẫn cho xác nhận phiếu nháp đã lưu trước khi NCC ngừng hợp tác (22/11/2026) | UC-33, UC-34 |
| Tiền nhập hàng theo NCC | Theo ngày tạo phiếu, chỉ tính phiếu đã xác nhận tại thời điểm xem; xác nhận muộn có thể làm tăng số liệu kỳ cũ (22/11/2026) | UC-34, UC-37 |
| Hàng hoàn | Khóa và kiểm tra trạng thái đơn để chống cộng tồn hai lần; cộng tồn, đổi trạng thái và ghi lịch sử cùng transaction. Hàng ngừng bán vẫn được cộng tồn; lỗi đã xác định không commit thì rollback và cho gửi lại. Kết quả commit chưa xác định phải kiểm tra lại Database; lỗi cache sau commit chỉ thử lại cache, giữ kết quả nghiệp vụ thành công (22/11/2026) | UC-35 |
| Sắp xếp trang danh mục và tìm kiếm | Sản phẩm còn hàng đứng trước sản phẩm hết hàng, trong mỗi nhóm xếp theo tiêu chí đã chọn. Mới nhất: product_created_at DESC, product_id ASC; Giá tăng/giảm: effective_min_price ASC/DESC sau khuyến mãi, luôn product_id ASC làm khóa phụ cuối. Dữ liệu cố định thì phân trang/reload nhất quán (UC-10-Q2/Q11, UC-11-Q10; duyệt đồng bộ tại Codex 23/11/2026) | UC-10, UC-11 |
| Bộ lọc trang danh mục | Các tiêu chí kết hợp theo VÀ (AND); danh mục và bộ sưu tập chọn được nhiều giá trị, kết hợp theo HOẶC (OR) trong cùng tiêu chí; giới tính và size chọn tối đa một giá trị (22/11/2026, Q4, cập nhật theo UC-10) | UC-10 |
| Lọc size trên trang danh mục | Hiển thị sản phẩm có ít nhất một biến thể thuộc size đã chọn, không xét còn hàng hay hết hàng (22/11/2026, Q3) | UC-10 |
| Giá trị lọc không tồn tại | Bỏ qua tiêu chí lọc không hợp lệ, tiếp tục áp dụng các tiêu chí hợp lệ còn lại (22/11/2026, Q8) | UC-10 |
| Phân trang danh mục | Cố định 12 sản phẩm/trang (22/11/2026, Q7) | UC-10 |
| Giá trên thẻ sản phẩm danh mục | Giá thấp nhất từ biến thể có giá > 0; nhiều mức giá dùng `Từ <giá thấp nhất>đ`, cùng giá hiển thị một mức giá; có khuyến mãi hiển thị giá gốc/giá sau giảm, làm tròn VND nguyên ROUND_HALF_UP (22/11/2026, Q1; cập nhật 23/11/2026 theo Q9) | UC-10 |
| Tham số trang danh mục | Khi có kết quả, trang vượt giới hạn trả trang cuối; trang nhỏ hơn 1 hoặc không hợp lệ trả trang 1. Kết quả rỗng thì hiển thị thông báo rỗng, không sinh trang 0 (22/11/2026, Q5) | UC-10 |
| Chuẩn hóa tìm kiếm | Tìm kiếm không phân biệt hoa/thường và dấu tiếng Việt (22/11/2026, Q1) | UC-11 |
| Phạm vi từ khóa tìm kiếm | Khớp chuỗi con trên tên và mô tả của sản phẩm Đang bán (22/11/2026, Q1) | UC-11 |
| Trang chính sách | Một trang chính sách chung duy nhất (22/11/2026, Q1) | UC-13 |
| Trạng thái sản phẩm | Đang bán (`ACTIVE`) hoặc Ngừng bán (`INACTIVE`); sản phẩm mới tạo ở trạng thái Ngừng bán (22/11/2026, Q1) | UC-14 |
| Trường bắt buộc của sản phẩm | Tên sản phẩm, một giới tính, một danh mục và ít nhất một size thuộc loại size của danh mục (sinh biến thể cùng transaction; FREE tự chọn Free size) là bắt buộc khi tạo. Giới tính, size lấy từ danh sách cố định theo seed (22/11/2026, cập nhật 10/12/2026) | UC-14, UC-15 |
| Khóa chỉnh sửa sau nhập kho | Phiếu CONFIRMED khóa tên, giới tính, gallery và thêm biến thể. Nhân viên vẫn sửa được Mô tả, trạng thái bán, giá bán và liên kết danh mục, bộ sưu tập. | UC-14, UC-15, UC-16, UC-17 |
| Thứ tự khóa chống tương tranh | UC-14/15 không khóa Giới tính/Size vì hai danh sách cố định (06/12/2026); UC-17 sửa/xóa mục chỉ khóa dòng taxonomy `FOR UPDATE`, thêm sản phẩm vào mục khóa mục `FOR KEY SHARE`, không khóa sản phẩm và không gọi inventory (06/12/2026). Sản phẩm product_key ASC trước biến thể variant_key ASC, rồi chiến dịch campaign_key ASC, rồi khuyến mãi; hủy đơn thì khóa dòng đơn trước (GD-160, 27/12/2026). UC-34 khóa dòng phiếu rồi gọi Service Catalog cùng session khóa sản phẩm rồi biến thể (khóa biến thể bao gồm tồn kho/giá vốn trên `catalog.variant`, 06/12/2026) trước xác nhận; Catalog chỉ đọc CONFIRMED qua Service inventory, không khóa phiếu sau sản phẩm. Đọc lại dữ liệu sau chờ, giữ khóa tới commit/rollback (yêu cầu xử lý rà soát tại Codex 23/11/2026) | UC-14, UC-15, UC-17, UC-34, UC-19, UC-20, UC-22, UC-24, UC-28, UC-31 |
| Trạng thái bán sản phẩm | Chỉ sản phẩm có trạng thái `ACTIVE` hoặc `INACTIVE`. Nhân viên đổi được cả hai chiều bất cứ lúc nào. | UC-14 |
| Bảo toàn sản phẩm | Nhân viên không xóa sản phẩm đã tạo. Chuyển sản phẩm sang Ngừng bán để chặn mua mọi size và giữ nguyên dữ liệu. | UC-14 |
| Tồn kho biến thể mới | Tồn kho và giá vốn ban đầu bằng 0 theo DEFAULT cột `variant_quantity`, `variant_cost_price` của `catalog.variant`, không tạo dòng tồn kho riêng (06/12/2026); không sửa tồn kho trực tiếp trên màn hình biến thể (22/11/2026, Q1) | UC-14, UC-15 |
| Bảo toàn biến thể | Nhân viên không xóa hoặc đổi trạng thái riêng của biến thể đã tạo. Mọi size dùng chung trạng thái bán của sản phẩm cha. | UC-15 |
| Tồn kho và giá vốn | Bỏ bảng `inventory.stock`; tồn kho `variant_quantity` (CHECK >= 0) và giá vốn `variant_cost_price` nằm trên `catalog.variant`, chỉ module catalog đọc/ghi. inventory (UC-34, UC-35, UC-39) và ordering (trừ tồn, chụp giá vốn, cộng lại khi hủy và khi tự hủy đơn QR quá hạn ở giai đoạn 2) gọi facade catalog trong cùng transaction; khóa `FOR UPDATE` dòng biến thể thay cho khóa dòng stock (developer chốt 06/12/2026, thay quyết định 20/11/2026) | UC-14, UC-15, UC-19, UC-22, UC-34, UC-35, UC-39; UC-20, UC-24 (giai đoạn 2) |
| Giá đơn hàng đã tạo | Giữ đơn giá tại thời điểm đặt; các lần đổi giá bán tiếp theo áp dụng cho giỏ hàng và báo giá hiện hành. | UC-16 |
| Lịch sử giá | Không lưu lịch sử giá; chỉ lưu giá hiện hành tại `catalog.variant.variant_sell_price` (22/11/2026, Q1) | UC-16 |
| Cấp danh mục | Chỉ có danh mục một cấp, không có danh mục con (22/11/2026, Quyết định đã chốt) | UC-17 |
| Xóa danh mục và bộ sưu tập | Chặn xóa danh mục khi còn sản phẩm, kiểm tra tại thời điểm xóa và báo số lượng đang dùng (22/11/2026, Q1). Xóa được bộ sưu tập còn sản phẩm, hệ thống chỉ gỡ liên kết và giữ nguyên sản phẩm (developer xác nhận 26/12/2026). Giới tính, size là danh sách cố định theo seed, không có thao tác xóa (06/12/2026) | UC-17 |

## Quyết định giai đoạn 2 (26/12/2026)

Nguồn: [BR-GIAIDOAN2.md](../business-requirements/BR-GIAIDOAN2.md). Bảng này chỉ tóm tắt, chi tiết xem UC.

| Chủ đề | Quyết định | UC |
|---|---|---|
| Mở thanh toán QR | Chỉ mở khi đặt đơn, đối soát và tự hủy đều đã xong; khách vẫn chọn được COD | UC-19, UC-20 |
| Trang đơn QR | Hỏi mỗi 5 giây, không gia hạn phiên. Tự chuyển sang "Đã thanh toán" khi tiền về; ngừng tự cập nhật khi đơn đã thanh toán, đã hủy hoặc quá hạn | UC-20, UC-21, UC-25 |
| Tự hủy đơn QR | Chạy mỗi 1 phút; hoàn tồn kho, lượt khuyến mãi và ngân sách chiến dịch trong cùng transaction | UC-24 |
| Hủy đơn | Hoàn cả ngân sách chiến dịch, theo BR-004 (chốt 19/12/2026) | UC-22, UC-24, UC-31 |
| Tra cứu giao dịch | Nhân viên xem cả `raw_payload`, lọc và tìm, không sửa; hoàn tiền làm ngoài hệ thống | UC-48 |
| Webhook mẫu | Chỉ bật ở môi trường dev | UC-25 |
| Lưu mã | Chỉ sao chép mã vào bộ nhớ tạm, không cần đăng nhập, hệ thống không lưu mã vào tài khoản | UC-09, UC-43 |
| Trang ưu đãi | Nhóm theo chiến dịch. Trang ưu đãi vẫn hiện mờ ưu đãi hết lượt, hết hạn hoặc thuộc chiến dịch hết ngân sách với nhãn "Đã hết". Chỉ ẩn khi Nhân viên ngừng ưu đãi hoặc chiến dịch. Chỉ công khai voucher có thứ tự trang chủ. | UC-43 |
| Đánh giá | Mỗi khách một đánh giá cho mỗi sản phẩm, mua lại không được đánh giá thêm, hiện ngay, khách không sửa hay xóa; Nhân viên ẩn và hiện lại; điểm trung bình chỉ tính đánh giá đang hiển thị, lưu và hiện 1 chữ số thập phân | UC-46, UC-47, UC-10, UC-11, UC-12, UC-38 |
| Góc SOBIE | Bài mới ở trạng thái Ẩn và đứng cuối, chuyển sang Hiển thị cũng xuống cuối; địa chỉ đổi theo tiêu đề, địa chỉ cũ trả 404 | UC-44, UC-45 |

## Data model

Bản hiện hành: [data_model_v2.dbml](../entity-model/data_model_v2.dbml) — review ERD vẽ tay theo BR, changelog và câu hỏi mở ở cuối file.
## Tổng hợp giả định `[GD]`

Mỗi dòng là một giả định đang có trong mục *Notes* của UC, chờ developer xác nhận hoặc sửa. Chín module ban đầu được chốt ngày 20/11/2026. Module search được bổ sung ngày 12/12/2026.

| UC | Giả định |
|---|---|
| UC-01 | Ngày sinh và địa chỉ nhận hàng không bắt buộc khi đăng ký; khách bổ sung ở UC-04. |
| UC-01 | Cấp mã và tạo account trong cùng một transaction. |
| UC-01 | Mật khẩu tối thiểu 6 ký tự. |
| UC-01 | Đăng ký xong chuyển tới trang đăng nhập, không tự đăng nhập. |
| UC-01 | Người đã đăng nhập mở trang đăng ký thì bị chuyển về trang chủ. |
| UC-02 | Sau đăng nhập: Khách hàng về trang bán hàng; Nhân viên và Admin về trang đầu của portal quản trị. |
| UC-02 | Sai thông tin đăng nhập báo chung, không chỉ rõ sai tài khoản hay mật khẩu. |
| UC-02 | Portal quản trị từ chối tài khoản Khách hàng với cùng thông báo "Thông tin đăng nhập không đúng". |
| UC-02 | Portal quản trị không có nút "Quên mật khẩu". |
| UC-02 | Vượt rate limit trả HTTP 429. |
| UC-02 | Storefront và portal quản trị dùng 2 cookie phiên khác tên; một trình duyệt có thể đăng nhập cùng lúc vào cả hai cổng. |
| UC-03 | Toàn bộ UC này là giả định: BR-001 chỉ nêu đăng ký và đăng nhập, không nêu đăng xuất. |
| UC-03 | Đăng xuất chỉ kết thúc phiên trên thiết bị hiện tại. |
| UC-03 | Sau đăng xuất chuyển về trang chủ. |
| UC-04 | Địa chỉ trong tài khoản được điền khi khách bấm "Sử dụng thông tin hồ sơ" lúc đặt hàng. |
| UC-04 | Đổi email hoặc số điện thoại không cần xác minh lại. |
| UC-05 | Nhân viên và Admin cũng tự đổi được mật khẩu của mình. |
| UC-05 | Mật khẩu mới tối thiểu 6 ký tự và phải khác mật khẩu hiện tại. |
| UC-06 | Cấp mã và tạo account trong cùng một transaction. |
| UC-06 | Admin đặt mật khẩu ban đầu cho tài khoản; mật khẩu tối thiểu 6 ký tự. |
| UC-06 | Hệ thống có sẵn 1 tài khoản Admin khi khởi tạo. |
| UC-07 | Việc xem và tìm danh sách tài khoản gộp vào UC này. |
| UC-07 | Danh sách có phân trang; tìm theo họ tên, email hoặc số điện thoại. |
| UC-07 | Admin sửa được thông tin mọi tài khoản. |
| UC-07 | Đổi vai trò giữ nguyên thông tin cá nhân, email, số điện thoại, mật khẩu; lưu trong một transaction, lỗi thì hủy toàn bộ. |
| UC-08 | Khóa không xóa dữ liệu của tài khoản. |
| Chung | Cache khuyến mãi trong Redis: đã được thay bởi GD-134 và GD-145. |
| UC-14 | Danh sách giới tính và size cố định theo dữ liệu seed, thêm giá trị mới chỉ qua seed. |
| UC-14 | Form sản phẩm có ô Danh mục bắt buộc, chọn đúng một mục. Bộ sưu tập chỉ gắn tại UC-17. |
| UC-14 | Biến thể tạo cùng sản phẩm phải nhập giá bán, tồn kho và giá vốn bằng 0 theo DEFAULT cột; SKU lỗi thì rollback cả sản phẩm. |
| UC-14 | Cột Danh mục ở danh sách quản trị hiện danh mục duy nhất của sản phẩm. |
| UC-12 | Khối đề xuất: "cùng danh mục" là cùng `product_category_key`. |
| UC-18 | Khi đăng nhập, giỏ trong `localStorage` gộp vào giỏ tài khoản; dòng trùng cộng dồn nhưng không vượt tồn kho. |
| UC-18 | Dòng hết hàng/ngừng bán vẫn nằm trong giỏ nhưng không tính tiền và không đặt được. |
| UC-19 | Khách bấm "Sử dụng thông tin hồ sơ" để điền thông tin nhận hàng, sửa được cho riêng đơn này. |
| UC-19 | Lượt đã dùng của khuyến mãi được chọn (voucher hoặc khuyến mãi theo hóa đơn) tăng khi tạo đơn. |
| UC-19 | Các dòng đã đặt được xóa khỏi giỏ sau khi đặt thành công. |
| UC-19 | Giá hoặc mức giảm thay đổi trước khi xác nhận thì tính lại và yêu cầu khách xác nhận lại. |
| UC-21 | Danh sách đơn sắp xếp mới nhất trước, có phân trang. |
| UC-22 | Hủy đơn cũng hoàn lượt của khuyến mãi theo hóa đơn đã áp (voucher đã chốt). |
| UC-22 | Lý do hủy tối đa 500 ký tự. |
| UC-23 | UC này gồm cả xem danh sách đơn, có phân trang và lọc theo trạng thái. |
| UC-26 | Đơn COD được ghi nhận "Đã thanh toán" khi giao thành công. |
| UC-26 | Lỗi tạo hóa đơn không làm thay đổi trạng thái giao của đơn; hệ thống thử lại. |
| UC-27 | Nhân viên có trang danh sách hóa đơn, mới nhất trước, phân trang, tìm theo mã đơn hoặc mã hóa đơn. |
| UC-28 | Phần trăm giảm hợp lệ: lớn hơn 0 và nhỏ hơn 100. |
| UC-29 | Được phép có nhiều khuyến mãi theo hóa đơn cùng hiệu lực; UC-31 chọn cái giảm nhiều nhất trong số đủ điều kiện. |
| UC-29 | Đơn bị hủy thì hoàn lượt khuyến mãi theo hóa đơn (giảm số lượng đã dùng 1). |
| UC-29 | Phần trăm giảm hợp lệ: lớn hơn 0 và nhỏ hơn 100; số lượng được áp dụng ≥ 1. |
| UC-29 | Danh sách khuyến mãi hiển thị số lượng được áp dụng và số lượng đã dùng. |
| UC-30 | Mã voucher không phân biệt hoa thường. |
| UC-30 | Phần trăm giảm hợp lệ: lớn hơn 0 và nhỏ hơn 100. |
| UC-30 | Danh sách voucher hiển thị tổng lượt dùng và số lượt đã dùng. |
| UC-31 | Có nhiều khuyến mãi theo hóa đơn đủ điều kiện thì lấy mức giảm lớn nhất. |
| UC-31 | Mức giảm theo hóa đơn hoặc voucher tính trên tạm tính (đã gồm khuyến mãi theo sản phẩm), không áp vào phí vận chuyển, và không vượt quá tạm tính. |
| UC-31 | Số tiền thay đổi giữa lúc xem và lúc xác nhận thì không tạo đơn, yêu cầu khách xác nhận lại. |
| UC-31 | Đơn bị hủy thì hoàn cả lượt khuyến mãi theo hóa đơn. |
| UC-33 | Phiếu nhập có trạng thái: Nháp → Đã xác nhận \| Đã hủy; chỉ sửa và hủy được khi còn "Nháp". |
| UC-33 | Mỗi biến thể chỉ xuất hiện một dòng trong một phiếu. |
| UC-33 | Danh sách phiếu nhập lọc được theo trạng thái và nhà cung cấp. |
| UC-36 | Danh sách trên trang giả lập gồm: mã đơn, trạng thái, người nhận, số điện thoại, địa chỉ, người gửi, số tiền thu khi giao với đơn COD. |
| UC-38 | Trang danh sách yêu thích sắp theo `wishlist_item_added_at` giảm dần, rồi `wishlist_item_product_key` tăng dần khi trùng thời điểm. Mỗi trang hiển thị 12 mục. |
| UC-38 | Sản phẩm ngừng bán vẫn ở danh sách, hiển thị nhãn "Ngừng bán" và không mở được trang chi tiết. |
| UC-40 | Có thể bàn giao nhiều đơn một lúc; đơn không hợp lệ thì bỏ qua và báo lại. |

### Quyết định đã chốt 26/12/2026

| Mã | UC | Quyết định |
|---|---|---|
| GD-79 | UC-21, UC-46, UC-12 | Khách viết đánh giá từ chi tiết đơn đã giao; trang sản phẩm chỉ để đọc. |
| GD-80 | UC-43, UC-09 | Trang ưu đãi nằm trong module `promotion`. |
| GD-81 | UC-20, UC-21 | Trang đang hiện mã QR hỏi trạng thái đơn mỗi 5 giây. |
| GD-82 | UC-20, UC-21 | Trang tự hỏi trạng thái không gia hạn phiên. |
| GD-83 | UC-20 | Ảnh QR không tải được thì giữ đơn và hiện thông tin chuyển khoản dạng chữ. |
| GD-84 | UC-20, UC-21 | Quá 24 giờ, trong lúc chờ tự hủy, ẩn QR và báo quá hạn. |
| GD-88 | UC-48 | Giao dịch mới nhất trước, 10 giao dịch mỗi trang. |
| GD-89 | UC-48 | Portal hiện dữ liệu gốc SePay (`raw_payload`), chỉ xem. Chỉ giao dịch khớp có liên kết sang đơn. |
| GD-90 | UC-48 | Tìm một phần nội dung, không phân biệt hoa thường, kết hợp AND với bộ lọc. |
| GD-92 | UC-02 | Khách bấm tim ở trang ưu đãi, đăng nhập xong được quay lại trang đó. |
| GD-93 | UC-02, UC-21 | Trang đơn hàng được phép quay lại gồm cả danh sách và chi tiết đơn. |
| GD-94 | UC-42 | Email Nhân viên hoặc Admin được xử lý như email không có tài khoản. |
| GD-95 | UC-42 | Email không được gửi mã vẫn thấy cùng màn hình, đồng hồ, giới hạn sai và thông báo lỗi. |
| GD-96 | UC-42 | Khách có 5 phút để đặt mật khẩu mới sau khi nhập đúng mã. |
| GD-97 | UC-42 | Gửi email lỗi thì ghi log và vẫn hiện thông báo chung. |
| GD-98 | UC-42 | Khách đang đăng nhập mà mở trang quên mật khẩu thì về trang chủ. |
| GD-99 | UC-42 | Nếu tài khoản bị khóa trước khi lưu, không lưu mật khẩu mới và báo rõ tài khoản đã bị khóa. |
| GD-101 | UC-46, UC-47, UC-10, UC-11, UC-12, UC-38 | Điểm trung bình làm tròn theo `ROUND_HALF_UP`, lưu và hiện 1 chữ số thập phân. |
| GD-102 | UC-46 | Đếm tối đa 1.000 ký tự trên nhận xét khách gửi, kể cả khoảng trắng đầu và cuối. |
| GD-103 | UC-46 | Hết áp dụng vì khách không được sửa hay xóa đánh giá (GD-104). |
| GD-104 | UC-46 | Khách không được sửa, xóa hay viết lại đánh giá đã tạo, kể cả khi bị ẩn. Thay GD-63. |
| GD-105 | UC-46, UC-12, UC-09 | GD-105 đã được thay bởi GD-148. |
| GD-106 | UC-47 | Trang Đánh giá trên portal có danh sách chính là sản phẩm, danh sách con là đánh giá của sản phẩm đang chọn. Mỗi trang 10 dòng, đánh giá mới nhất trước. Lọc theo số sao, trạng thái, sản phẩm và ngày gửi. |
| GD-107 | UC-12 | Trang sản phẩm hiện sẵn 3 đánh giá mới nhất. Bấm "Xem thêm" mới hiện bộ lọc theo số sao, có nhận xét và danh sách 5 đánh giá mỗi trang. |
| GD-108 | UC-12 | Chưa có đánh giá thì ghi "Chưa có đánh giá nào", không hiện điểm 0. |
| GD-109 | UC-09, UC-11 | Sau 1 giây ngừng gõ, hiện danh mục, bộ sưu tập và sản phẩm khớp trong khung tìm kiếm. Xem GD-144. |
| GD-110 | UC-11 | Trang "Bán chạy trong tuần" hiện tối đa 15 sản phẩm trên một trang, không phân trang. Các danh sách sản phẩm khác vẫn 12 sản phẩm mỗi trang. |
| GD-111 | UC-46 | Vẫn đánh giá được sản phẩm đã ngừng bán. |
| GD-112 | UC-45 | Tiêu đề bài viết tối đa 255 ký tự. |
| GD-113 | UC-45 | Giữ ảnh trỏ tới trang web khác trong nội dung bài. |
| GD-114 | UC-45 | Nhân viên gỡ được ảnh đại diện để dùng lại ảnh mặc định. |
| GD-115 | UC-45 | Địa chỉ bài tự sinh từ tiêu đề, dùng chữ thường không dấu, trùng thì thêm số. Tiêu đề không có chữ hoặc số thì báo lỗi. |
| GD-116 | UC-45 | Mỗi lần chuyển từ Ẩn sang Hiển thị, kể cả lần đầu, bài xuống cuối thứ tự. |
| GD-119 | UC-44 | Trang bài viết hiện ngày tạo và đọc thẳng DB. Trang danh sách đọc Redis chung với khối trang chủ, thẻ bài không hiện ngày tạo. |
| GD-121 | UC-09, UC-30 | Trang chủ và thanh ưu đãi chỉ hiện voucher dùng được, tự ẩn khi hết lượt, hết hạn, bị ngừng hoặc chiến dịch hết ngân sách. |
| GD-122 | UC-09, UC-29 | Thanh ưu đãi lấy cả voucher và khuyến mãi theo hóa đơn qua Redis theo GD-134. Cả Redis và DB lỗi thì ẩn thanh. |
| GD-123 | UC-09 | Khối Đánh giá trang chủ đọc qua Redis theo GD-134. Xóa key khi có đánh giá mới hoặc Nhân viên ẩn hay hiện lại đánh giá. Tải lỗi thì chỉ ẩn khối này. |
| GD-124 | UC-09, UC-43 | Sao chép thất bại thì không báo gì, mã vẫn hiện trên thẻ. |
| GD-125 | UC-09, UC-17 | Tên bộ nằm trong ảnh. "Mô tả banner" hiện đè lên ảnh trên trang chủ ở vị trí như giao diện trước, thiếu mô tả thì để trống. Developer sẽ xem thực tế rồi chỉnh sau. |
| GD-126 | UC-09, UC-43, UC-31 | Khi đơn tối thiểu là 0đ, thẻ, thanh ưu đãi và thông báo áp dụng khuyến mãi lúc đặt hàng vẫn ghi “cho đơn từ 0đ”. |
| GD-127 | UC-09, UC-13 | Footer giữ liên kết Giới thiệu, FAQ và Chính sách. |
| GD-128 | UC-17 | Đổi tên bộ sưu tập mà không chọn ảnh mới thì vẫn lưu, giữ ảnh cũ, không nhắc, không chặn. |
| GD-131 | UC-43, UC-28 | Thứ tự chiến dịch trên trang ưu đãi do Nhân viên kéo thả ở portal. Chiến dịch mới nằm cuối. Chiến dịch bắt đầu, kết thúc hay hết ngân sách không làm đổi vị trí. |
| GD-132 | UC-43 | Trang ưu đãi vẫn hiện mờ ưu đãi hết lượt, hết hạn hoặc thuộc chiến dịch hết ngân sách với nhãn "Đã hết". Chỉ ẩn khi Nhân viên ngừng ưu đãi hoặc chiến dịch. Chỉ công khai voucher có thứ tự trang chủ. |
| GD-133 | UC-43 | Hiện hết ưu đãi trong mỗi chiến dịch, không phân trang; thứ tự từng loại ghi trong UC. |
| GD-134 | UC-09, UC đặt và hủy đơn, UC-28 đến UC-31, UC-43, UC-46, UC-47 | Trang ưu đãi dùng Redis theo cơ chế cache-aside. GET key, có thì dùng. Nếu thiếu hoặc Redis lỗi, SELECT PostgreSQL, SET kèm TTL rồi trả dữ liệu. Ghi log HIT hoặc MISS kèm tên key. Chỉ xóa key sau khi PostgreSQL commit. Xóa lỗi thì thử lại tối đa 3 lần, vẫn lỗi thì ghi log cảnh báo, không rollback và chờ TTL. Xóa key khi tạo hoặc ngừng chiến dịch hay ưu đãi, đổi thứ tự chiến dịch, đổi thứ tự voucher trang chủ, đặt hoặc hủy đơn làm đổi lượt hay ngân sách và khi sản phẩm liên quan thay đổi. Khi đặt hàng vẫn kiểm tra giá, lượt và ngân sách trong DB. Outbox table và background worker để giai đoạn 3. |
| GD-135 | UC-43 | Nếu Redis không có dữ liệu hoặc lỗi và DB cũng lỗi thì hiện trang lỗi chung của hệ thống. |
| GD-143 | UC-17 | Ảnh bộ sưu tập lưu trên R2 tại `sobie-collections/<tên bộ không dấu>/`. Đổi tên bộ không chuyển ảnh cũ. |
| GD-144 | UC-09, UC-11 | Khung tìm kiếm có từ khóa chọn nhanh và tối đa 8 sản phẩm cuộn ngang. Ô trống dùng lịch sử tìm kiếm hoặc sản phẩm bán chạy trong tuần. Bấm từ khóa mở kết quả của từ khóa đó. Bấm sản phẩm mở chi tiết. Enter hoặc nút tìm mở trang kết quả kể cả khi ô trống. Tải lỗi thì ẩn phần gợi ý, vẫn tìm được bằng Enter. |
| GD-145 | UC-43, UC-09, catalog | Key trang ưu đãi, thanh ưu đãi và khối Đánh giá có TTL 5 phút, rút ngắn nếu sắp đến mốc bắt đầu hoặc kết thúc chiến dịch. Các key catalog cũ giữ TTL tối đa 1 giờ. Thử lại tối đa 3 lần khi xóa lỗi áp dụng cho mọi key catalog hiện có. |
| GD-146 | UC-43 | Mục "Đã hết" và chiến dịch hết hạn giữ nguyên vị trí, chỉ hiện mờ. Mục "Đã hết" không có nút "Lưu mã". Sản phẩm hết khuyến mãi hiện giá gốc. Không hiện chiến dịch không có ưu đãi. Làm rõ ở GD-161. |
| GD-147 | UC-28 | Nhân viên ngừng được cả chiến dịch đã qua ngày kết thúc để gỡ khỏi trang ưu đãi. |
| GD-148 | UC-46, UC-12, UC-09, UC-47 | Với mọi khách, UC-09 và UC-12 chỉ hiện 8 ký tự đầu của `account_key` người đánh giá, ví dụ “3f9a1c7e”. HTML công khai không chứa họ tên hay `account_key` đầy đủ của người đánh giá. Portal UC-47 vẫn hiện họ tên đầy đủ. Thay GD-105 và GD-67. |
| GD-149 | UC-45 | Giữ ảnh ngoài trong nội dung bài nếu địa chỉ dùng HTTP hoặc HTTPS. Loại mọi kiểu địa chỉ ảnh ngoài khác, kể cả `javascript:` và `data:`. |
| GD-150 | UC-02, UC-20, UC-21, UC-25 | Hết phiên, trang QR ngừng tự hỏi và mời khách đăng nhập lại. Webhook UC-25 vẫn ghi nhận chuyển khoản khớp và chuyển đơn sang “Đã thanh toán” không phụ thuộc vào phiên đăng nhập. Sau khi đăng nhập lại, khách mở lại đơn để xem trạng thái mới hoặc mã QR nếu đơn còn “Chưa xử lý”, “Chưa thanh toán” và chưa đủ 24 giờ từ lúc đặt. |
| GD-151 | UC-48 | Mỗi giao dịch có nút “Dữ liệu gốc”. Phần này mặc định đóng, chỉ khi bấm mới hiện dữ liệu SePay dạng văn bản đã escape, chỉ đọc. |
| GD-152 | UC-09, UC-11 | Hiện tối đa 3 từ khóa chọn nhanh. Khi khách gửi tìm kiếm có nội dung, `localStorage` giữ 3 từ khóa gần nhất, đưa từ trùng lên đầu. Nếu không dùng được `localStorage`, coi như khách mới. Khi ô trống mà từ khóa gần nhất không khớp sản phẩm nào, ẩn phần “Sản phẩm gợi ý”, chỉ hiện từ khóa. |
| GD-153 | UC-28 | Danh sách sắp xếp gồm mọi chiến dịch chưa ngừng, có thêm nút Lên/Xuống cho bàn phím và cảm ứng, bấm Lưu mới áp dụng. Khi lưu, hệ thống khóa các chiến dịch trong danh sách bằng `SELECT ... FOR UPDATE`, so với thứ tự lúc Nhân viên mở trang rồi mới ghi, tất cả trong một transaction. Nếu thứ tự đã đổi thì không ghi, báo Nhân viên tải lại. Tên cột mới là `campaign_display_order_no` trong `promotion.campaign`. Dữ liệu mẫu đánh thứ tự theo mã chiến dịch tăng dần. |
| GD-154 | UC-46, UC-21 | Mỗi khách chỉ đánh giá một sản phẩm một lần. Đã đánh giá rồi thì đơn mua sau không được đánh giá nữa, kể cả khi đánh giá bị ẩn. Thay quy tắc mỗi đơn một đánh giá. |

### Quyết định bổ sung, chốt 26/12/2026 và 27/12/2026

| Mã | UC | Quyết định |
|---|---|---|
| GD-117 | UC-45 | Portal hiện mọi bài trên một trang, kéo thả hoặc dùng nút Lên/Xuống rồi bấm Lưu. Danh sách không khớp thì yêu cầu tải lại. |
| GD-118 | UC-44 | 12 bài mỗi trang. Chưa có bài thì báo "Chưa có bài viết" và ẩn phân trang. |
| GD-155 | UC-46, UC-47 | Bảng `review.review`, duy nhất theo khách và sản phẩm, giữ mã đơn, không lưu người ẩn. |
| GD-156 | UC-44, UC-45 | Bảng `content.article`, không có bảng ảnh riêng, không lưu người viết. |
| GD-157 | UC-35, UC-31 | Giao không thành công không hoàn lượt khuyến mãi và không hoàn ngân sách chiến dịch. |
| GD-158 | UC-31 | Voucher còn lượt nhưng chiến dịch không đủ ngân sách thì báo "Voucher đã hết lượt sử dụng". |
| GD-159 | UC-19, UC-20 | Biến thể về tồn 0 thì sau commit xóa `catalog:products` và key trang ưu đãi, kể cả đơn không dùng ưu đãi. |
| GD-160 | UC-19, UC-20, UC-22, UC-24, UC-28, UC-31 | Thứ tự khóa là sản phẩm (`product_key` tăng dần), biến thể (`variant_key` tăng dần), chiến dịch (`campaign_key` tăng dần), rồi khuyến mãi. Hủy đơn khóa dòng đơn trước. |
| GD-161 | UC-43 | Thẻ sản phẩm hết khuyến mãi chỉ hiện giá gốc, không làm mờ, không có nhãn "Đã hết". |
| GD-162 | UC-28, UC-29, UC-30 | Khuyến mãi con kết thúc theo chiến dịch. Khuyến mãi đã kết thúc không ngừng riêng, muốn gỡ khỏi trang ưu đãi thì ngừng cả chiến dịch. |
| GD-163 | UC-12, UC-13, UC-14 | Giữ ba bảng size Nữ, Nam, Trẻ em và hai bảng chân vịt, giày đi biển, giá trị hard-code. |
| GD-164 | UC-44 | Trang Góc SOBIE theo bản thiết kế mới, thay ảnh 12 và 13. Banner không có ba thẻ giới tính, trang chưa có bài có nút "Xem đồ bơi". |
| GD-165 | UC-44 | Bài nổi bật lấy theo thứ tự đã lưu. Trang 1 lấy 4 bài đầu, cột bên lấy 5 bài đầu trừ bài đang đọc. |
| GD-166 | UC-44, UC-45, UC-09 | Bài viết không có ảnh đại diện dùng `default-image.webp` trên R2. |
| GD-167 | UC-20, UC-25 | Dữ liệu mẫu có `SP-0199` giá 2.000đ, Free size, tồn 100 để demo thanh toán QR. |

### Còn chờ developer

| Mã | UC | Giả định |
|---|---|---|
| `[GD-140]` | UC giai đoạn 2 | Thứ tự làm và các UC phải xong trước ghi trong [docs/TASKS.md](../../docs/TASKS.md). |

## Câu hỏi mở (từ BR-GIAIDOAN1)

- Chung: phạm vi constraint cache — đã chốt 21/11/2026, cập nhật cho SSR (xem bảng quyết định, dòng "Cache"): danh sách quản trị không cache; không dùng `ETag`.
- Chung `[GD]`: cách gom In Scope thành 7 BR; Success Metric của từng BR suy ra từ metric tổng.

## History
- v1 (2026-12-26): Cập nhật quyết định bổ sung, GD-152 và GD-153.
- v2 (2026-12-26): chốt cách đọc danh sách Góc SOBIE, cho xóa bộ sưu tập còn sản phẩm và đồng bộ các dòng cũ với UC hiện hành.
- v3 (2026-12-26): thêm GD-154, mỗi khách chỉ đánh giá một sản phẩm một lần.
- v4 (2026-12-27): chốt GD-117, GD-118 và thêm GD-155 đến GD-167. Hai module `review` và `content` đã có bảng trong data model.

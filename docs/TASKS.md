# TASKS: Phụ thuộc giữa các UC

Cập nhật: 26/12/2026. Nguồn: [danh mục UC](../specs/use-cases/README.md), mục *Dependencies* của từng UC và [BR-GIAIDOAN2](../specs/business-requirements/BR-GIAIDOAN2.md).

Phần 1 đến 4 là thứ tự làm giai đoạn 2 cho 28 UC. Phần 5 là bảng phụ thuộc của cả 48 UC.

`[GD-140]` Thứ tự làm do agent suy ra từ đặc tả, chờ developer duyệt. Các ô đánh dấu để trống vì chưa UC nào được nghiệm thu theo đặc tả giai đoạn 2.

## 1. Sơ đồ phụ thuộc giai đoạn 2

Mũi tên đi từ UC phải xong trước tới UC làm sau. Nét đứt là UC chỉ cần nghiệm thu lại.

```mermaid
flowchart LR
  subgraph G0["Thanh toán QR"]
    U20["UC-20<br/>Đặt hàng thanh toán chuyển khoản QR"]
    U24["UC-24<br/>Tự hủy đơn chuyển khoản quá hạn"]
    U25["UC-25<br/>Tự đối soát chuyển khoản qua webhook SePay"]
    U48["UC-48<br/>Tra cứu giao dịch chuyển khoản"]
    U21["UC-21<br/>Theo dõi đơn hàng"]
    U23["UC-23<br/>Xác nhận đơn hàng"]
    U22["UC-22<br/>Hủy đơn hàng"]
    U27["UC-27<br/>Xem hóa đơn"]
    U19["UC-19<br/>Đặt hàng thanh toán COD"]
  end
  subgraph G1["Quên mật khẩu"]
    U42["UC-42<br/>Quên mật khẩu"]
    U02["UC-02<br/>Đăng nhập"]
  end
  subgraph G2["Đánh giá sản phẩm"]
    U46["UC-46<br/>Đánh giá sản phẩm"]
    U47["UC-47<br/>Quản lý đánh giá"]
    U21b["UC-21 (nút Đánh giá)<br/>Theo dõi đơn hàng"]
    U12["UC-12<br/>Xem chi tiết sản phẩm"]
    U10["UC-10<br/>Xem sản phẩm theo danh mục"]
    U38["UC-38<br/>Quản lý danh sách yêu thích"]
    U11["UC-11<br/>Tìm kiếm sản phẩm"]
  end
  subgraph G3["Góc SOBIE"]
    U45["UC-45<br/>Quản lý bài viết Góc SOBIE"]
    U44["UC-44<br/>Xem bài viết Góc SOBIE"]
  end
  subgraph G4["Ưu đãi"]
    U28["UC-28<br/>Quản lý khuyến mãi theo sản phẩm"]
    U29["UC-29<br/>Quản lý khuyến mãi theo giá trị hóa đơn"]
    U30["UC-30<br/>Quản lý voucher"]
    U31["UC-31<br/>Tính mức giảm cho đơn hàng"]
    U43["UC-43<br/>Xem trang ưu đãi"]
  end
  subgraph G5["Trang chủ"]
    U17["UC-17<br/>Quản lý danh mục và bộ sưu tập"]
    U13["UC-13<br/>Xem trang giới thiệu, chính sách, FAQ"]
    U09["UC-09<br/>Xem trang chủ"]
    U14["UC-14<br/>Quản lý sản phẩm"]
  end
  U20 --> U24
  U20 --> U25
  U25 --> U48
  U25 --> U21
  U25 -.-> U23
  U20 -.-> U22
  U20 -.-> U27
  U24 --> U19
  U25 --> U19
  U42 --> U02
  U46 --> U47
  U21 --> U21b
  U46 --> U21b
  U47 --> U12
  U47 --> U10
  U47 --> U38
  U47 --> U11
  U45 --> U44
  U10 --> U43
  U28 --> U43
  U30 --> U43
  U31 --> U43
  U11 --> U09
  U13 --> U09
  U17 --> U09
  U19 --> U09
  U29 --> U09
  U43 --> U09
  U44 --> U09
  U09 -.-> U14
```

Sơ đồ bỏ các mũi tên đã suy ra được qua UC trung gian. Bảng ở phần 3 ghi đủ.

## 2. Các lượt làm

Các UC cùng lượt không chờ nhau. UC ở lượt sau chỉ bắt đầu khi các UC nó cần đã xong.

| Lượt | UC |
|---|---|
| 1 | [UC-20](../specs/use-cases/ordering/UC-20-place-order-qr.md), [UC-42](../specs/use-cases/identity/UC-42-reset-forgotten-password.md), [UC-46](../specs/use-cases/review/UC-46-review-product.md), [UC-45](../specs/use-cases/content/UC-45-manage-articles.md), [UC-28](../specs/use-cases/promotion/UC-28-manage-product-promotion.md), [UC-29](../specs/use-cases/promotion/UC-29-manage-order-promotion.md), [UC-30](../specs/use-cases/promotion/UC-30-manage-vouchers.md), [UC-31](../specs/use-cases/promotion/UC-31-calculate-order-discount.md), [UC-17](../specs/use-cases/catalog/UC-17-manage-taxonomy.md), [UC-13](../specs/use-cases/catalog/UC-13-view-info-pages.md) |
| 2 | [UC-24](../specs/use-cases/ordering/UC-24-auto-cancel-overdue-qr-order.md), [UC-25](../specs/use-cases/payment/UC-25-confirm-bank-transfer.md), [UC-22](../specs/use-cases/ordering/UC-22-cancel-order.md), [UC-27](../specs/use-cases/ordering/UC-27-view-invoice.md), [UC-02](../specs/use-cases/identity/UC-02-login.md), [UC-47](../specs/use-cases/review/UC-47-moderate-reviews.md), [UC-44](../specs/use-cases/content/UC-44-view-articles.md) |
| 3 | [UC-48](../specs/use-cases/payment/UC-48-search-bank-transactions.md), [UC-21](../specs/use-cases/ordering/UC-21-track-order.md), [UC-23](../specs/use-cases/ordering/UC-23-confirm-order.md), [UC-19](../specs/use-cases/ordering/UC-19-place-order-cod.md), [UC-12](../specs/use-cases/catalog/UC-12-view-product-detail.md), [UC-10](../specs/use-cases/catalog/UC-10-browse-category.md), [UC-38](../specs/use-cases/shopping/UC-38-manage-wishlist.md), [UC-11](../specs/use-cases/catalog/UC-11-search-products.md) |
| 4 | [UC-21](../specs/use-cases/ordering/UC-21-track-order.md) (nút Đánh giá), [UC-43](../specs/use-cases/promotion/UC-43-view-offers-page.md) |
| 5 | [UC-09](../specs/use-cases/catalog/UC-09-view-home-page.md) |
| 6 | [UC-14](../specs/use-cases/catalog/UC-14-manage-products.md) |

Chuỗi dài nhất: UC-46 → UC-47 → UC-10 → UC-43 → UC-09 → UC-14. Chậm ở chuỗi này thì trang chủ chậm theo.

Hai UC cùng lượt vẫn có thể sửa chung file. Cần thống nhất trước ở các chỗ sau:

- **Thẻ sản phẩm dùng chung:** UC-10, UC-11, UC-38, UC-12.
- **Trang chi tiết đơn:** UC-20, UC-21, UC-22.
- **Popup tạo khuyến mãi:** UC-29, UC-30.
- **Header và footer chung:** UC-09, UC-10, UC-11, UC-13.

## 3. Danh sách việc

### Thanh toán QR

| Xong | UC | Việc chính | Cần xong trước | Mở đường cho | Đang chờ |
|---|---|---|---|---|---|
| [ ] | [UC-20](../specs/use-cases/ordering/UC-20-place-order-qr.md) Đặt hàng thanh toán chuyển khoản QR | Trang đơn tự cập nhật khi tiền về; đã có code, đang tắt bằng cờ `QR_PAYMENT_ENABLED` | Không | UC-24, UC-25, UC-21, UC-23, UC-22, UC-27, UC-19 | TT-06 |
| [ ] | [UC-24](../specs/use-cases/ordering/UC-24-auto-cancel-overdue-qr-order.md) Tự hủy đơn chuyển khoản quá hạn | Tác vụ tự hủy mỗi 1 phút, hoàn tồn kho, lượt và ngân sách | UC-20 | UC-19 | Không |
| [ ] | [UC-25](../specs/use-cases/payment/UC-25-confirm-bank-transfer.md) Tự đối soát chuyển khoản qua webhook SePay | Webhook SePay, đối soát, công cụ webhook mẫu ở dev | UC-20 | UC-48, UC-21, UC-23, UC-19 | TT-06 |
| [ ] | [UC-48](../specs/use-cases/payment/UC-48-search-bank-transactions.md) Tra cứu giao dịch chuyển khoản | Màn hình tra cứu giao dịch cho Nhân viên | UC-25 | Không | Không |
| [ ] | [UC-21](../specs/use-cases/ordering/UC-21-track-order.md) Theo dõi đơn hàng | Tự cập nhật trạng thái thanh toán, vào từ "Tra cứu đơn hàng" | UC-20, UC-25 | UC-21 (nút Đánh giá) | Không |
| [ ] | [UC-23](../specs/use-cases/ordering/UC-23-confirm-order.md) Xác nhận đơn hàng | Nghiệm thu lọc và xác nhận đơn QR | UC-20, UC-25 | Không | Không |
| [ ] | [UC-22](../specs/use-cases/ordering/UC-22-cancel-order.md) Hủy đơn hàng | Nghiệm thu hủy đơn QR đã thanh toán và hoàn ngân sách | UC-20 | Không | Không |
| [ ] | [UC-27](../specs/use-cases/ordering/UC-27-view-invoice.md) Xem hóa đơn | Nghiệm thu hóa đơn của đơn QR | UC-20 | Không | Không |
| [ ] | [UC-19](../specs/use-cases/ordering/UC-19-place-order-cod.md) Đặt hàng thanh toán COD | Mở lựa chọn QR ở checkout | UC-20, UC-24, UC-25 | UC-09 | Không |

### Quên mật khẩu

| Xong | UC | Việc chính | Cần xong trước | Mở đường cho | Đang chờ |
|---|---|---|---|---|---|
| [ ] | [UC-42](../specs/use-cases/identity/UC-42-reset-forgotten-password.md) Quên mật khẩu | Luồng quên mật khẩu bằng OTP email | Không | UC-02 | Không |
| [ ] | [UC-02](../specs/use-cases/identity/UC-02-login.md) Đăng nhập | Nối nút "Quên mật khẩu", thêm đích quay lại | UC-42 | Không | Không |

### Đánh giá sản phẩm

| Xong | UC | Việc chính | Cần xong trước | Mở đường cho | Đang chờ |
|---|---|---|---|---|---|
| [ ] | [UC-46](../specs/use-cases/review/UC-46-review-product.md) Đánh giá sản phẩm | Module `review`: viết đánh giá một lần cho mỗi sản phẩm trong đơn, tính điểm | Không | UC-47, UC-21 (nút Đánh giá), UC-12, UC-10, UC-38, UC-11, UC-09, UC-14 | Không |
| [ ] | [UC-47](../specs/use-cases/review/UC-47-moderate-reviews.md) Quản lý đánh giá | Ẩn và hiện lại đánh giá trên portal | UC-46 | UC-12, UC-10, UC-38, UC-11, UC-09 | Không |
| [ ] | [UC-21](../specs/use-cases/ordering/UC-21-track-order.md) (nút Đánh giá) Theo dõi đơn hàng | Nút "Đánh giá" trong chi tiết đơn đã giao | UC-21, UC-46 | Không | Không |
| [ ] | [UC-12](../specs/use-cases/catalog/UC-12-view-product-detail.md) Xem chi tiết sản phẩm | Điểm sao và danh sách đánh giá | UC-46, UC-47 | Không | Không |
| [ ] | [UC-10](../specs/use-cases/catalog/UC-10-browse-category.md) Xem sản phẩm theo danh mục | Điểm sao trên thẻ sản phẩm dùng chung, header mới | UC-46, UC-47 | UC-43, UC-09 | Không |
| [ ] | [UC-38](../specs/use-cases/shopping/UC-38-manage-wishlist.md) Quản lý danh sách yêu thích | Điểm sao và nút tim trên thẻ | UC-46, UC-47 | Không | Không |
| [ ] | [UC-11](../specs/use-cases/catalog/UC-11-search-products.md) Tìm kiếm sản phẩm | Điểm sao, bán chạy tối đa 15, ô tìm kiếm mở từ header | UC-46, UC-47 | UC-09 | Không |

### Góc SOBIE

| Xong | UC | Việc chính | Cần xong trước | Mở đường cho | Đang chờ |
|---|---|---|---|---|---|
| [ ] | [UC-45](../specs/use-cases/content/UC-45-manage-articles.md) Quản lý bài viết Góc SOBIE | Module `content`: quản lý bài viết | Không | UC-44 | TT-04 |
| [ ] | [UC-44](../specs/use-cases/content/UC-44-view-articles.md) Xem bài viết Góc SOBIE | Trang danh sách và chi tiết bài viết | UC-45 | UC-09 | TT-04 |

### Ưu đãi

| Xong | UC | Việc chính | Cần xong trước | Mở đường cho | Đang chờ |
|---|---|---|---|---|---|
| [ ] | [UC-28](../specs/use-cases/promotion/UC-28-manage-product-promotion.md) Quản lý khuyến mãi theo sản phẩm | Kéo thả thứ tự chiến dịch, ngừng chiến dịch đã hết hạn, trạng thái "Sắp diễn ra" | Không | UC-43 | Không |
| [ ] | [UC-29](../specs/use-cases/promotion/UC-29-manage-order-promotion.md) Quản lý khuyến mãi theo giá trị hóa đơn | Popup ghi số tiền giảm | Không | UC-09 | Không |
| [ ] | [UC-30](../specs/use-cases/promotion/UC-30-manage-vouchers.md) Quản lý voucher | Popup ghi số tiền giảm, xóa cache voucher | Không | UC-43, UC-09 | Không |
| [ ] | [UC-31](../specs/use-cases/promotion/UC-31-calculate-order-discount.md) Tính mức giảm cho đơn hàng | Tách báo lỗi "Mã chưa có hiệu lực" và "Mã đã hết hạn" | Không | UC-43 | Không |
| [ ] | [UC-43](../specs/use-cases/promotion/UC-43-view-offers-page.md) Xem trang ưu đãi | Trang ưu đãi theo chiến dịch, giữ thứ tự Nhân viên đặt | UC-10, UC-28, UC-30, UC-31 | UC-09 | Không |

### Trang chủ

| Xong | UC | Việc chính | Cần xong trước | Mở đường cho | Đang chờ |
|---|---|---|---|---|---|
| [ ] | [UC-17](../specs/use-cases/catalog/UC-17-manage-taxonomy.md) Quản lý danh mục và bộ sưu tập | Bỏ giới hạn 5 bộ sưu tập, đổi tên giữ ảnh cũ nếu không chọn ảnh mới | Không | UC-09 | TT-04 |
| [ ] | [UC-13](../specs/use-cases/catalog/UC-13-view-info-pages.md) Xem trang giới thiệu, chính sách, FAQ | Đổi trả 7 ngày, câu FAQ mới, phần liên hệ | Không | UC-09 | TT-02, TT-07 |
| [ ] | [UC-09](../specs/use-cases/catalog/UC-09-view-home-page.md) Xem trang chủ | Trang chủ 10 khối, header, footer, thanh ưu đãi, bộ màu | UC-10, UC-11, UC-13, UC-17, UC-19, UC-29, UC-30, UC-43, UC-44, UC-46, UC-47 | UC-14 | TT-02 đến TT-04, TT-07 |
| [ ] | [UC-14](../specs/use-cases/catalog/UC-14-manage-products.md) Quản lý sản phẩm | Nghiệm thu lại: sản phẩm ngừng bán rời các khối trang chủ mới, điểm sao | UC-09, UC-46 | Không | Không |

## 4. Điều kiện cần chuẩn bị

| Việc | Chặn UC | Ghi chú |
|---|---|---|
| Thêm bảng đánh giá và bảng bài viết vào data model và `init.sql` | UC-46, UC-45 | Hai module `review`, `content` chưa có bảng |
| Bỏ ràng buộc vị trí 1–5 của bộ sưu tập ở database và model | UC-17 | Giới hạn cũ của giai đoạn 1 |
| Thêm sản phẩm demo giá 2.000đ vào dữ liệu mẫu | UC-20, UC-25 | Dùng khi demo QR |
| TT-06: tài khoản ngân hàng liên kết SePay | UC-20, UC-25 | API key điền thẳng vào `.env` |
| TT-02, TT-07: điều kiện đổi trả, bảo hành, câu trả lời FAQ | UC-13, UC-09 | Developer cung cấp |
| TT-03, TT-04: mạng xã hội, ảnh | UC-09, UC-17, UC-44, UC-45 | Developer cung cấp |
| Áp dụng thời gian chiến dịch và trạng thái "Sắp diễn ra" cho khuyến mãi theo sản phẩm | UC-28, UC-43 | Đã chốt 26/12/2026 |
| Đổi cột `product_total_score_review` trong `init.sql` và model sang `numeric(2,1)` theo data model | UC-46, UC-47 | `init.sql` và model đang dùng `numeric(3,2)` |
| Thêm cột thứ tự chiến dịch vào `init.sql`, model và dữ liệu mẫu | UC-28, UC-43 | Đã chốt 26/12/2026 (GD-153) |

Mở QR (UC-19) phải xong trước hoặc cùng lúc với trang chủ mới (UC-09), vì trang chủ ghi "Nhiều hình thức" thanh toán.

## 5. Phụ thuộc của cả 48 UC

Bảng lấy từ mục *Dependencies* của từng UC. Quan hệ này gồm cả dữ liệu và điều hướng nên có thể trỏ qua lại, không dùng làm thứ tự làm.

| UC | Tên | Module | Phụ thuộc vào | UC dùng tới |
|---|---|---|---|---|
| [UC-01](../specs/use-cases/identity/UC-01-register-account.md) | Đăng ký tài khoản | identity | Không ghi | UC-02, UC-04 |
| [UC-02](../specs/use-cases/identity/UC-02-login.md) | Đăng nhập | identity | UC-01, UC-06, UC-08 | UC-03, UC-04, UC-05, UC-12, UC-18, UC-19, UC-20, UC-21, UC-38, UC-42 |
| [UC-03](../specs/use-cases/identity/UC-03-logout.md) | Đăng xuất | identity | UC-02 | Không ghi |
| [UC-04](../specs/use-cases/identity/UC-04-update-customer-profile.md) | Cập nhật hồ sơ khách hàng | identity | UC-01, UC-02 | UC-19, UC-20 |
| [UC-05](../specs/use-cases/identity/UC-05-change-password.md) | Đổi mật khẩu | identity | UC-02 | Không ghi |
| [UC-06](../specs/use-cases/identity/UC-06-create-account.md) | Admin tạo tài khoản (mọi vai trò) | identity | UC-02 | UC-07, UC-08 |
| [UC-07](../specs/use-cases/identity/UC-07-edit-account.md) | Sửa tài khoản | identity | UC-01, UC-02, UC-06 | UC-08 |
| [UC-08](../specs/use-cases/identity/UC-08-lock-unlock-account.md) | Khóa và mở khóa tài khoản | identity | UC-07 | UC-02 |
| [UC-09](../specs/use-cases/catalog/UC-09-view-home-page.md) | Xem trang chủ | catalog | UC-14, UC-15, UC-16, UC-17, UC-19, UC-20, UC-22, UC-24, UC-25, UC-28, UC-29, UC-30, UC-31, UC-34, UC-35, UC-36, UC-44, UC-45, UC-46, UC-47 | UC-02, UC-10, UC-11, UC-12, UC-13, UC-18, UC-21, UC-38, UC-43, UC-44 |
| [UC-10](../specs/use-cases/catalog/UC-10-browse-category.md) | Xem sản phẩm theo danh mục | catalog | UC-14, UC-15, UC-16, UC-17, UC-28, UC-46, UC-47 | UC-12 |
| [UC-11](../specs/use-cases/catalog/UC-11-search-products.md) | Tìm kiếm sản phẩm | catalog | UC-14, UC-16, UC-17, UC-28, UC-46, UC-47 | UC-12 |
| [UC-12](../specs/use-cases/catalog/UC-12-view-product-detail.md) | Xem chi tiết sản phẩm | catalog | UC-02, UC-14, UC-15, UC-16, UC-28, UC-46, UC-47 | UC-18, UC-38 |
| [UC-13](../specs/use-cases/catalog/UC-13-view-info-pages.md) | Xem trang giới thiệu, chính sách, FAQ | catalog | UC-09 | UC-09 |
| [UC-14](../specs/use-cases/catalog/UC-14-manage-products.md) | Quản lý sản phẩm | catalog | UC-02 | UC-09, UC-10, UC-11, UC-12, UC-15, UC-16, UC-17, UC-28, UC-33, UC-38 |
| [UC-15](../specs/use-cases/catalog/UC-15-manage-variants.md) | Quản lý biến thể màu × size | catalog | UC-02, UC-14 | UC-10, UC-12, UC-14, UC-16, UC-18, UC-19, UC-20, UC-33, UC-34, UC-39 |
| [UC-16](../specs/use-cases/catalog/UC-16-manage-size-prices.md) | Quản lý giá bán theo size | catalog | UC-02, UC-14, UC-15 | UC-10, UC-12, UC-14, UC-18, UC-19, UC-20, UC-28 |
| [UC-17](../specs/use-cases/catalog/UC-17-manage-taxonomy.md) | Quản lý danh mục và bộ sưu tập | catalog | UC-02, UC-14 | UC-09, UC-10, UC-11, UC-12, UC-14, UC-39 |
| [UC-18](../specs/use-cases/shopping/UC-18-manage-cart.md) | Quản lý giỏ hàng | shopping | UC-01, UC-06, UC-12, UC-15, UC-16, UC-28 | UC-19, UC-20 |
| [UC-19](../specs/use-cases/ordering/UC-19-place-order-cod.md) | Đặt hàng thanh toán COD | ordering | UC-02, UC-04, UC-14, UC-15, UC-18, UC-31 | UC-20, UC-21, UC-22, UC-23 |
| [UC-20](../specs/use-cases/ordering/UC-20-place-order-qr.md) | Đặt hàng thanh toán chuyển khoản QR | ordering | UC-02, UC-04, UC-14, UC-15, UC-18, UC-31 | UC-21, UC-22, UC-23, UC-24, UC-25 |
| [UC-21](../specs/use-cases/ordering/UC-21-track-order.md) | Theo dõi đơn hàng | ordering | UC-02, UC-19, UC-20, UC-23, UC-24, UC-25, UC-36, UC-40 | UC-22, UC-27, UC-46 |
| [UC-22](../specs/use-cases/ordering/UC-22-cancel-order.md) | Hủy đơn hàng | ordering | UC-19, UC-20, UC-21, UC-23, UC-40 | UC-37, UC-39 |
| [UC-23](../specs/use-cases/ordering/UC-23-confirm-order.md) | Xác nhận đơn hàng | ordering | UC-19, UC-20, UC-25 | UC-21, UC-22, UC-40 |
| [UC-24](../specs/use-cases/ordering/UC-24-auto-cancel-overdue-qr-order.md) | Tự hủy đơn chuyển khoản quá hạn | ordering | UC-20, UC-25, UC-31 | UC-21, UC-37 |
| [UC-25](../specs/use-cases/payment/UC-25-confirm-bank-transfer.md) | Tự đối soát chuyển khoản qua webhook SePay | payment | UC-20 | UC-21, UC-23, UC-24, UC-48 |
| [UC-26](../specs/use-cases/ordering/UC-26-issue-invoice.md) | Tự xuất hóa đơn | ordering | UC-36 | UC-27, UC-37 |
| [UC-27](../specs/use-cases/ordering/UC-27-view-invoice.md) | Xem hóa đơn | ordering | UC-21, UC-26 | Không ghi |
| [UC-28](../specs/use-cases/promotion/UC-28-manage-product-promotion.md) | Quản lý khuyến mãi theo sản phẩm | promotion | UC-02, UC-14, UC-16 | UC-12, UC-31, UC-37, UC-43 |
| [UC-29](../specs/use-cases/promotion/UC-29-manage-order-promotion.md) | Quản lý khuyến mãi theo giá trị hóa đơn | promotion | UC-02 | UC-09, UC-31, UC-37, UC-43 |
| [UC-30](../specs/use-cases/promotion/UC-30-manage-vouchers.md) | Quản lý voucher | promotion | UC-02 | UC-09, UC-31, UC-37, UC-43 |
| [UC-31](../specs/use-cases/promotion/UC-31-calculate-order-discount.md) | Tính mức giảm cho đơn hàng | promotion | UC-18, UC-28, UC-29, UC-30, UC-43 | UC-19, UC-20, UC-22, UC-23, UC-24, UC-37 |
| [UC-32](../specs/use-cases/inventory/UC-32-manage-suppliers.md) | Quản lý nhà cung cấp | inventory | UC-02 | UC-33, UC-37 |
| [UC-33](../specs/use-cases/inventory/UC-33-create-goods-receipt.md) | Lập phiếu nhập | inventory | UC-02, UC-15, UC-32 | UC-34, UC-37 |
| [UC-34](../specs/use-cases/inventory/UC-34-confirm-goods-receipt.md) | Xác nhận phiếu nhập | inventory | UC-02, UC-33 | UC-12, UC-18, UC-19, UC-20, UC-37, UC-39 |
| [UC-35](../specs/use-cases/inventory/UC-35-restock-failed-delivery.md) | Tự cộng lại tồn kho khi giao không thành công | inventory | UC-36 | UC-09, UC-10, UC-12, UC-18, UC-37, UC-39 |
| [UC-36](../specs/use-cases/shipping/UC-36-update-shipment-status.md) | Cập nhật trạng thái giao hàng (trang giả lập) | shipping | UC-40 | UC-21, UC-22, UC-26, UC-35 |
| [UC-37](../specs/use-cases/reporting/UC-37-view-dashboard.md) | Xem dashboard | reporting | UC-19, UC-20, UC-23, UC-26, UC-31, UC-32, UC-34, UC-35, UC-36 | Không ghi |
| [UC-38](../specs/use-cases/shopping/UC-38-manage-wishlist.md) | Quản lý danh sách yêu thích | shopping | UC-01, UC-02, UC-06, UC-10, UC-12, UC-14, UC-46, UC-47 | UC-12 |
| [UC-39](../specs/use-cases/inventory/UC-39-view-stock.md) | Xem tồn kho | inventory | UC-02, UC-15, UC-19, UC-20, UC-22, UC-24, UC-34, UC-35 | Không ghi |
| [UC-40](../specs/use-cases/shipping/UC-40-hand-over-to-shipping.md) | Bàn giao đơn cho vận chuyển | shipping | UC-23 | UC-21, UC-22, UC-36 |
| [UC-41](../specs/use-cases/search/UC-41-portal-global-search.md) | Tìm kiếm toàn cục trên portal | search | UC chưa có mục Dependencies | UC chưa có mục Dependencies |
| [UC-42](../specs/use-cases/identity/UC-42-reset-forgotten-password.md) | Quên mật khẩu | identity | UC-02, UC-08 | UC-02 |
| [UC-43](../specs/use-cases/promotion/UC-43-view-offers-page.md) | Xem trang ưu đãi | promotion | UC-09, UC-28, UC-29, UC-30 | UC-12, UC-18, UC-31, UC-38 |
| [UC-44](../specs/use-cases/content/UC-44-view-articles.md) | Xem bài viết Góc SOBIE | content | UC-45 | UC-09 |
| [UC-45](../specs/use-cases/content/UC-45-manage-articles.md) | Quản lý bài viết Góc SOBIE | content | Không ghi | UC-09, UC-44 |
| [UC-46](../specs/use-cases/review/UC-46-review-product.md) | Đánh giá sản phẩm | review | Không ghi | UC-09, UC-10, UC-11, UC-12, UC-38 |
| [UC-47](../specs/use-cases/review/UC-47-moderate-reviews.md) | Quản lý đánh giá | review | Không ghi | UC-09, UC-10, UC-11, UC-12, UC-38 |
| [UC-48](../specs/use-cases/payment/UC-48-search-bank-transactions.md) | Tra cứu giao dịch chuyển khoản | payment | UC-25 | UC-23 |

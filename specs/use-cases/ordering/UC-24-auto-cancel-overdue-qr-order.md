# UC-24: Tự hủy đơn chuyển khoản quá hạn

## Metadata
- **ID:** UC-24
- **Module:** ordering
- **Liên quan tới BR:** BR-003, BR-006 (BR-GIAIDOAN2)
- **Status:** draft
- **Phạm vi:** Giai đoạn 2

Use case này thuộc phạm vi nghiệm thu giai đoạn 2.

## Actor
Hệ thống (tác vụ chạy định kỳ)

## Trigger
Tác vụ định kỳ chạy mỗi 1 phút một lần.

## Preconditions
- Có đơn QR ở trạng thái "Chưa xử lý", "Chưa thanh toán", thời điểm hiện tại ≥ thời điểm đặt + 24 giờ.

## Main Flow
1. Hệ thống tìm các đơn QR "Chưa xử lý", "Chưa thanh toán" đã đủ hoặc vượt 24 giờ kể từ lúc đặt.
2. Với từng đơn, hệ thống mở transaction riêng, khóa đơn và kiểm tra lại điều kiện ở bước 1. Các dòng cần hoàn khóa tiếp theo thứ tự sản phẩm (`product_key` tăng dần), biến thể (`variant_key` tăng dần), chiến dịch (`campaign_key` tăng dần), rồi khuyến mãi (GD-160). Nếu đơn không còn đủ điều kiện thì bỏ qua. Nếu đủ, chuyển đơn sang "Đã hủy" với lý do "Quá hạn thanh toán", cộng lại tồn kho qua facade `catalog` và lưu lịch sử trạng thái với nguồn là Hệ thống. Trong cùng transaction, qua facade `promotion`, hoàn một lượt voucher hoặc khuyến mãi theo hóa đơn nếu đã áp và hoàn vào hạn mức ngân sách từng chiến dịch đúng số tiền giảm đã trừ khi đặt đơn, gồm giảm theo sản phẩm và giảm cấp đơn (UC-31 luồng 7a).
   - Sau khi commit thành công, gửi `DEL catalog:products` và xóa key trang ưu đãi nếu biến thể chuyển tồn từ 0 lên dương. Khi hoàn lượt hoặc ngân sách, xóa key trang ưu đãi và key thanh ưu đãi sau commit theo UC-43. Xóa thêm `catalog:home_vouchers` khi hoàn lượt voucher hoặc ngân sách và `catalog:products` khi hoàn ngân sách.
3. Khách thấy đơn ở "Đã hủy" trong UC-21; mã QR không còn hiển thị.

## Alternative Flows
- **1a. Không có đơn quá hạn:** tác vụ kết thúc, không thay đổi gì.

## Exceptions
- **E1. Tranh chấp với UC-25:** nếu UC-25 ghi nhận thanh toán hợp lệ trước, tác vụ bỏ qua đơn và không hoàn gì. Nếu tác vụ hủy trước, UC-25 ghi nhận giao dịch không khớp và không đổi trạng thái thanh toán.
- **E2. Lỗi khi hủy một đơn:** rollback riêng đơn đó, ghi log, các đơn khác vẫn được xử lý; lần chạy sau thử lại.

## Postconditions
- Mỗi đơn hủy thành công ở trạng thái "Đã hủy". Tồn kho, lượt voucher hoặc khuyến mãi theo hóa đơn và số tiền giảm đã trừ vào ngân sách từng chiến dịch đều được hoàn đúng một lần.
- Lịch sử trạng thái mỗi đơn bị hủy có thêm 1 dòng: "Chưa xử lý → Đã hủy", nguồn là Hệ thống, thời điểm.

## Acceptance Criteria

### AC-1: Hủy đơn quá 24 giờ
Given: đơn QR đặt lúc 10:00 ngày 20/11/2026, "Chưa xử lý", "Chưa thanh toán", có "Đỏ / M" số lượng 1, tồn kho "Đỏ / M" là 4
When: tác vụ chạy lúc 10:01 ngày 21/11/2026
Then: đơn chuyển sang "Đã hủy" với lý do "Quá hạn thanh toán"
And: tồn kho "Đỏ / M" là 5

### AC-2: Chưa đủ 24 giờ thì không hủy
Given: đơn QR đặt lúc 10:00 ngày 20/11/2026, "Chưa thanh toán"
When: tác vụ chạy lúc 09:59 ngày 21/11/2026
Then: đơn vẫn "Chưa xử lý"

### AC-3: Đơn đã thanh toán không bị hủy
Given: đơn QR đặt quá 24 giờ nhưng đã "Đã thanh toán"
When: tác vụ chạy
Then: đơn không bị hủy

### AC-4: Đơn COD không bị ảnh hưởng
Given: đơn COD "Chưa xử lý" đặt quá 24 giờ
When: tác vụ chạy
Then: đơn COD vẫn "Chưa xử lý"

### AC-5: Hoàn lượt voucher
Given: đơn QR quá hạn dùng voucher còn 9 lượt
When: tác vụ hủy đơn
Then: voucher còn 10 lượt

### AC-6: Hoàn lượt khuyến mãi theo hóa đơn
Given: đơn QR quá hạn áp khuyến mãi theo hóa đơn H, H đã dùng 5 lượt
When: tác vụ hủy đơn
Then: H còn 4 lượt đã dùng

### AC-7: Lưu lịch sử trạng thái
Given: đơn QR quá hạn "Chưa xử lý"
When: tác vụ hủy đơn
Then: lịch sử trạng thái đơn ghi "Chưa xử lý → Đã hủy", nguồn là Hệ thống

### AC-8: Hoàn đúng ngân sách từng chiến dịch
Given: đơn QR quá hạn đã giảm sản phẩm 20.000đ từ chiến dịch A và giảm voucher 30.000đ từ chiến dịch B, A còn 80.000đ và B còn 120.000đ
When: tác vụ hủy đơn
Then: A còn 100.000đ, B còn 150.000đ, voucher được hoàn một lượt và tồn kho tăng đúng số lượng đã đặt

### AC-9: Đúng 24 giờ
Given: đơn QR "Chưa xử lý", "Chưa thanh toán" đặt lúc 10:00 ngày 20/11/2026
When: tác vụ chạy lúc 10:00 ngày 21/11/2026
Then: đơn chuyển sang "Đã hủy" với lý do "Quá hạn thanh toán"

### AC-10: Rollback riêng đơn lỗi
Given: hai đơn QR A và B cùng quá hạn, cùng chưa xử lý và chưa thanh toán
When: hoàn ngân sách cho A thất bại sau khi đã cộng tồn và hoàn lượt
Then: A vẫn "Chưa xử lý", tồn kho, lượt, ngân sách và lịch sử của A giữ nguyên, B vẫn được hủy và hoàn đầy đủ
When: lỗi đã hết và tác vụ chạy lại sau 1 phút
Then: hệ thống thử lại và hủy A nếu vẫn đủ điều kiện

### AC-11: Không hoàn hai lần
Given: đơn QR đã được tác vụ hủy và hoàn đầy đủ
When: tác vụ chạy lại
Then: tồn kho, lượt, ngân sách từng chiến dịch và số dòng lịch sử đều không đổi

### AC-12: Chỉ một bên cập nhật được đơn
Given: UC-25 và tác vụ tự hủy cùng xử lý một đơn QR sát hạn
When: UC-25 ghi nhận thanh toán hợp lệ trước khi tác vụ kiểm tra lại
Then: đơn đã thanh toán, không bị hủy và không hoàn tồn, lượt hay ngân sách
When: trong trường hợp ngược lại, tác vụ hủy trước khi UC-25 kiểm tra đơn
Then: đơn vẫn "Đã hủy", "Chưa thanh toán", giao dịch không khớp và các khoản chỉ được hoàn một lần

### AC-13: Trả hàng về kho ở lần chạy kế tiếp
Given: tác vụ vừa chạy lúc 10:00:00 và đơn QR chưa thanh toán hết hạn lúc 10:00:01
When: tác vụ chạy lần kế tiếp lúc 10:01:00
Then: đơn bị hủy và hàng về kho sau 59 giây, không trễ quá một chu kỳ 1 phút

### AC-14: Xóa cache sau khi hoàn ngân sách
Given: đơn có hoàn ngân sách dù tồn kho và lượt voucher trước khi hoàn đều còn dương
When: transaction hủy đơn commit thành công
Then: sau commit, hệ thống xóa `catalog:products`, `catalog:home_vouchers`, key trang ưu đãi và key thanh ưu đãi
And: nếu xóa lỗi, xử lý theo UC-43, giữ kết quả đã lưu

## Dependencies
- **Upstream UC:** UC-20 Đặt hàng thanh toán chuyển khoản QR, UC-25 Tự đối soát chuyển khoản qua webhook SePay, [UC-31 Tính mức giảm cho đơn hàng](../promotion/UC-31-calculate-order-discount.md)
- **Downstream UC:** UC-21 Theo dõi đơn hàng, UC-37 Xem dashboard
- **External Systems:** Redis (xóa key sau commit)

## Notes
- Với đơn QR chưa xử lý và chưa thanh toán, hạn tự hủy tính từ lúc đủ 24 giờ kể từ khi đặt. Tác vụ hoàn tồn kho, lượt ưu đãi và ngân sách theo các khoản đã trừ lúc đặt đơn.
- Thời gian lưu và so sánh ở UTC; chỉ đổi sang Asia/Ho_Chi_Minh khi hiển thị (AGENTS.md).
- Hàng về kho ở lần chạy kế tiếp sau khi hết hạn, trễ tối đa một chu kỳ 1 phút nếu không gặp lỗi E2.

### Quyết định đã chốt
- Trạng thái đơn: Chưa xử lý → Đã xác nhận → Chờ lấy hàng → Đang giao → Giao thành công | Giao không thành công; Đã hủy (đã chốt 15/11/2026, cập nhật 20/11/2026: thêm "Chờ lấy hàng", bỏ "Bị từ chối").
- Đơn bị hủy (khách hủy, Nhân viên hủy hoặc hệ thống tự hủy) thì cộng lại tồn kho và hoàn lượt của khuyến mãi đã áp — cả voucher lẫn khuyến mãi theo hóa đơn (đã chốt 15/11/2026; xác nhận hoàn lượt hóa đơn 23/11/2026 theo data model v2 / UC-31).
- Tác vụ chạy mỗi 1 phút. Khi tự hủy, hoàn tồn kho, lượt ưu đãi và đúng số tiền giảm sản phẩm và cấp đơn vào ngân sách từng chiến dịch trong cùng transaction (đã chốt 25/12/2026).
- Mỗi lần đơn đổi trạng thái, hệ thống lưu lịch sử: trạng thái cũ, trạng thái mới, nguồn thay đổi, người đổi (nếu có), thời điểm (theo ERD).
- Xóa cache sau commit khi hoàn lượt hoặc ngân sách (GD-134, đã chốt 26/12/2026).

### Giả định [GD]
Không còn giả định chờ duyệt.

## History
- v1 (2026-11-15): initial
- v2 (2026-11-15): chốt bộ trạng thái đơn, cộng lại tồn kho và hoàn lượt voucher khi tự hủy
- v3 (2026-11-15): hoàn lượt khuyến mãi theo hóa đơn khi tự hủy; lưu lịch sử trạng thái đơn (theo ERD); thêm AC-6, AC-7
- v4 (2026-11-20): đồng bộ BR-GIAIDOAN1 — thêm trạng thái "Chờ lấy hàng", bỏ "Bị từ chối"; UC-25 đổi thành đối soát qua webhook SePay
- v5 (2026-11-24): chuyển hoàn lượt khuyến mãi theo hóa đơn từ giả định sang quyết định đã chốt (đồng bộ UC-31 / data model v2)
- v6 (2026-12-03): đặc tả DEL sau commit khi hủy đơn làm sản phẩm có hàng hoặc voucher có lượt trở lại.
- v7 (2026-12-09): đưa use case và các tiêu chí nghiệm thu vào giai đoạn 2.
- v8 (2026-12-25): chốt chu kỳ 1 phút, hoàn ngân sách cùng tồn kho và lượt, bổ sung xử lý cache và AC-8–AC-14.
- v9 (2026-12-26): bổ sung xóa cache trang và thanh ưu đãi sau commit.
- v10 (2026-12-26): xóa thêm key trang ưu đãi khi biến thể có hàng trở lại.
- v11 (2026-12-27): ghi thứ tự khóa khi tự hủy đơn (GD-160).

# UC-42: Quên mật khẩu

## Metadata
- **ID:** UC-42
- **Module:** identity
- **Liên quan tới BR:** BR-010 (BR-GIAIDOAN2)
- **Status:** draft
- **Phạm vi:** Giai đoạn 2

## Actor
Khách hàng chưa đăng nhập ở storefront.

## Trigger
Khách bấm "Quên mật khẩu" trên trang đăng nhập storefront (UC-02, luồng 1b).

## Preconditions
- Khách chưa đăng nhập ở storefront.

## Main Flow
1. Hệ thống mở màn hình nhập email ở storefront. Portal không có chức năng này.
2. Khách nhập email. Hệ thống kiểm tra định dạng email.
3. Nếu email thuộc tài khoản Khách hàng đang Hoạt động, hệ thống gửi OTP qua `facade.send_email` của module notification. Mã có hiệu lực 5 phút kể từ lúc gửi.
4. Với mọi email đúng định dạng, hệ thống hiển thị cùng một thông báo và cùng màn hình nhập mã, kể cả khi không gửi mã. Đồng hồ đếm ngược hiển thị thời gian còn lại đến lúc được gửi lại, kể cả khi tải lại trang. Nút "Gửi lại mã" chỉ bật khi hết thời gian chờ.
5. Khách nhập OTP. Hệ thống chỉ chấp nhận mã mới nhất còn hạn, chưa bị khóa, chưa dùng, đúng email và đúng luồng đặt lại mật khẩu. Xác minh thành công thì mã không dùng lại được.
6. Hệ thống mở màn hình đặt mật khẩu. Khách có 5 phút từ lúc xác minh thành công để nhập mật khẩu mới, nhập lại và gửi yêu cầu.
7. Hệ thống kiểm tra kết quả xác minh của đúng email và luồng đặt lại mật khẩu còn hiệu lực. Mật khẩu mới phải có ít nhất 6 ký tự, khác mật khẩu hiện tại nếu đã có và khớp với ô nhập lại.
8. Trong cùng một transaction, hệ thống kiểm tra lại tài khoản còn Hoạt động, lưu mật khẩu mới đã băm bằng bcrypt và xóa mọi phiên đăng nhập của tài khoản.
9. Hệ thống chuyển khách về trang đăng nhập storefront kèm thông báo đặt lại mật khẩu thành công. Khách tự đăng nhập theo UC-02, hệ thống không tự cấp phiên.

## Alternative Flows
- **1a. Đã đăng nhập storefront:** khách không có trang quên mật khẩu. Nếu mở trực tiếp địa chỉ này, hệ thống chuyển khách về trang chủ.
- **3a. Không gửi mã:** email không có tài khoản hoặc tài khoản bị khóa thì hệ thống không gửi OTP. Email của Nhân viên hoặc Admin cũng xử lý như vậy. Tiếp tục bước 4. Đồng hồ, giới hạn 5 lần sai, thông báo lỗi và phản hồi khi gửi lại giống trường hợp có gửi mã, nhưng khách không thể xác minh thành công.
- **4a. Gửi lại mã:** khách được yêu cầu gửi lại sau đủ 5 phút từ lần gửi gần nhất. Nếu mã bị khóa, tính 5 phút từ lần sai thứ năm. Hệ thống thực hiện lại bước 3 và 4. Mã mới thay mã cũ và có hiệu lực 5 phút từ lần gửi mới. Với email không được gửi mã, đồng hồ tính từ lần yêu cầu được chấp nhận hoặc lần sai thứ năm.
- **7a. Tài khoản chỉ dùng Google:** bỏ qua kiểm tra trùng mật khẩu hiện tại. Hệ thống lưu mật khẩu Sobie đầu tiên theo bước 8 và giữ nguyên liên kết Google. Khách có thể đăng nhập bằng cả hai cách.

## Exceptions
- **E1. Email trống hoặc sai định dạng:** báo lỗi tại trường email, không gửi mã.
- **E2. Gửi email lỗi:** hệ thống ghi log và vẫn thực hiện bước 4 với cùng thông báo. Khách được yêu cầu gửi lại sau đủ 5 phút từ lần gửi lỗi.
- **E3. Gửi lại quá sớm:** hệ thống từ chối yêu cầu, không gửi mã mới, kể cả khi khách quay lại bước 2 và nhập lại cùng email.
- **E4. Mã không hợp lệ:** mã sai, hết hạn, đã dùng, đã bị thay thế, thuộc email khác hoặc luồng khác đều bị từ chối. Hệ thống báo lỗi trên màn hình nhập mã, không cho đặt mật khẩu.
- **E5. Sai lần thứ năm:** hệ thống khóa mã và trả HTTP `429` ngay lần này và mọi lần xác minh tiếp theo với mã đã khóa. Đồng hồ đếm lại 5 phút từ lần sai thứ năm.
- **E6. Chưa xác minh:** hệ thống từ chối yêu cầu đặt mật khẩu gửi thẳng khi chưa xác minh OTP cho đúng email và đúng luồng.
- **E7. Quá hạn đặt mật khẩu:** quá 5 phút sau khi xác minh, hệ thống từ chối lưu và yêu cầu nhập email lại từ đầu.
- **E8. Mật khẩu không hợp lệ:** bỏ trống một trong hai ô, mật khẩu dưới 6 ký tự, trùng mật khẩu hiện tại hoặc nhập lại không khớp thì báo lỗi tại trường tương ứng. Khách ở lại màn hình đặt mật khẩu, mật khẩu và các phiên giữ nguyên.
- **E9. Tài khoản bị khóa sau khi xác minh:** hệ thống không lưu mật khẩu và thông báo "Tài khoản đã bị khóa". Các phiên đã kết thúc theo UC-08 không được khôi phục.
- **E10. Lỗi khi lưu mật khẩu hoặc xóa phiên:** hệ thống hoàn tác toàn bộ transaction và báo đặt lại mật khẩu không thành công.

## Postconditions
- Thành công thì mật khẩu mới dùng được ngay, mật khẩu cũ không còn dùng được. Liên kết Google nếu có vẫn giữ nguyên.
- Mọi phiên của tài khoản trên mọi thiết bị hết hiệu lực ngay. Khách phải đăng nhập lại.
- Nếu thất bại, thao tác đặt lại mật khẩu không thay đổi mật khẩu hoặc phiên đăng nhập.

## Acceptance Criteria

### AC-1: Mở chức năng từ storefront
Given: khách chưa đăng nhập ở storefront
When: khách bấm "Quên mật khẩu" trên trang đăng nhập
Then: hệ thống mở màn hình nhập email

### AC-2: Portal không có chức năng quên mật khẩu
Given: người dùng chưa đăng nhập portal
When: người dùng mở trang đăng nhập portal
Then: trang không có nút "Quên mật khẩu"

### AC-3: Khách đã đăng nhập
Given: khách có phiên storefront hợp lệ
When: khách mở trang quên mật khẩu
Then: hệ thống chuyển khách về trang chủ

### AC-4: Email không hợp lệ
Given: khách đang ở bước nhập email
When: khách bỏ trống email hoặc nhập email sai định dạng
Then: hệ thống báo lỗi tại trường email và không gửi OTP

### AC-5: So sánh phản hồi theo trạng thái tài khoản
Given: ba email đúng định dạng lần lượt thuộc Khách hàng Hoạt động, không có tài khoản và thuộc tài khoản Bị khóa
When: khách yêu cầu đặt lại mật khẩu riêng cho từng email
Then: cả ba lần hiển thị thông báo giống hệt nhau và cùng màn hình nhập mã
And: hệ thống chỉ gọi notification qua `facade.send_email` để gửi OTP đến email thứ nhất

### AC-6: Email nội bộ
Given: email thuộc Nhân viên hoặc Admin
When: khách yêu cầu đặt lại mật khẩu ở storefront
Then: hệ thống không gửi OTP và hiển thị cùng thông báo như với email không có tài khoản

### AC-7: Không phân biệt email qua bước nhập mã
Given: khách thử riêng với email được gửi mã và các email không được gửi mã ở 3a
When: khách tải lại trang, nhập sai 5 lần rồi thử thêm một lần và yêu cầu gửi lại khi đủ thời gian chờ
Then: các trường hợp có cùng đồng hồ, thông báo lỗi và phản hồi gửi lại
And: lần sai thứ năm và lần tiếp theo đều nhận HTTP `429`, không trường hợp nào mở màn hình đặt mật khẩu
And: chỉ email đủ điều kiện nhận mã mới

### AC-8: Gửi email lỗi
Given: email thuộc Khách hàng Hoạt động
When: dịch vụ gửi email báo lỗi
Then: hệ thống ghi log, hiển thị cùng thông báo và màn hình nhập mã như khi gửi thành công
And: hệ thống từ chối gửi lại sau 4 phút 59 giây và cho phép gửi lại khi đủ 5 phút từ lần gửi lỗi

### AC-9: Mã còn hạn và chỉ dùng một lần
Given: khách có OTP đặt lại mật khẩu chưa dùng
When: khách nhập đúng mã cho đúng email sau 4 phút 59 giây
Then: hệ thống mở màn hình đặt mật khẩu
And: nếu xác minh lại bằng chính mã đó ngay khi vẫn còn hạn, hệ thống từ chối

### AC-10: Mã hết hạn
Given: khách chưa dùng OTP và chưa yêu cầu mã mới
When: khách nhập đúng mã sau 5 phút 1 giây từ lúc gửi
Then: hệ thống báo lỗi tại màn hình nhập mã và không cho đặt mật khẩu

### AC-11: Mã của email khác hoặc luồng khác
Given: khách đang đặt lại mật khẩu cho email A
When: khách nhập OTP đặt lại mật khẩu của email B hoặc OTP đăng ký của UC-01 dù mã còn hạn
Then: hệ thống báo lỗi và không xác minh yêu cầu đặt lại mật khẩu cho A

### AC-12: Giới hạn số lần nhập sai
Given: mã còn hạn và khách đã nhập sai 3 lần
When: khách nhập sai lần thứ tư
Then: hệ thống báo lỗi, mã chưa bị khóa và khách vẫn có thể nhập đúng mã
When: khách tiếp tục nhập sai lần thứ năm
Then: hệ thống khóa mã và trả HTTP `429` ngay lần thứ năm và mọi lần thử tiếp theo với mã đó, kể cả khi nhập đúng

### AC-13: Gửi lại theo lần gửi gần nhất
Given: khách nhận mã chưa bị khóa
When: khách tải lại trang sau 4 phút 59 giây từ lần gửi gần nhất
Then: đồng hồ còn 1 giây, nút gửi lại bị vô hiệu hóa, yêu cầu gửi lại trực tiếp hoặc nhập lại cùng email ở bước đầu đều bị từ chối
When: đủ 5 phút và khách bấm nút vừa được bật
Then: hệ thống gửi mã mới, từ chối mã cũ và chấp nhận mã mới khi nhập đúng sau 4 phút 59 giây từ lần gửi mới

### AC-14: Gửi lại sau khi khóa mã
Given: khách nhập sai lần thứ năm sau 2 phút kể từ lúc gửi mã
When: khách tải lại trang sau 4 phút 59 giây từ lần sai thứ năm
Then: đồng hồ còn 1 giây, nút gửi lại chưa bật và hệ thống từ chối yêu cầu gửi lại
When: đủ 5 phút từ lần sai thứ năm và khách bấm nút gửi lại
Then: hệ thống gửi mã mới và khách có thể xác minh bằng mã mới

### AC-15: Gửi thẳng yêu cầu đặt mật khẩu
Given: khách chưa xác minh OTP đặt lại mật khẩu cho email đang yêu cầu
When: khách gửi trực tiếp mật khẩu mới và xác nhận hợp lệ
Then: hệ thống từ chối, mật khẩu và các phiên giữ nguyên

### AC-16: Đặt mật khẩu thành công
Given: khách đã xác minh đúng OTP và tài khoản vẫn Hoạt động
When: sau 4 phút 59 giây từ lúc xác minh, khách gửi hai lần nhập giống nhau gồm đúng 6 ký tự khác mật khẩu hiện tại
Then: hệ thống lưu mật khẩu băm bằng bcrypt và xóa mọi phiên trong cùng một transaction
And: khách về trang đăng nhập storefront với thông báo thành công, không được tự cấp phiên
And: đăng nhập bằng mật khẩu cũ bị từ chối, bằng mật khẩu mới thì thành công

### AC-17: Hết thời gian đặt mật khẩu
Given: khách đã xác minh đúng OTP
When: khách gửi mật khẩu hợp lệ sau 5 phút 1 giây từ lúc xác minh
Then: hệ thống yêu cầu nhập lại email từ đầu, mật khẩu và các phiên giữ nguyên

### AC-18: Mật khẩu hoặc xác nhận không hợp lệ
Given: khách đang ở màn hình đặt mật khẩu và kết quả xác minh còn hiệu lực
When: khách bỏ trống một trong hai ô, nhập mật khẩu dài 5 ký tự, trùng mật khẩu hiện tại hoặc nhập lại không khớp
Then: hệ thống báo lỗi tại trường tương ứng và giữ khách ở màn hình đặt mật khẩu
And: mật khẩu và các phiên hiện có không thay đổi

### AC-19: Kết thúc phiên trên thiết bị khác
Given: tài khoản còn phiên trên điện thoại và máy tính bảng
When: khách đặt lại mật khẩu thành công trên máy tính
Then: thao tác tiếp theo cần đăng nhập trên cả điện thoại và máy tính bảng đều yêu cầu đăng nhập lại

### AC-20: Tạo mật khẩu đầu tiên cho tài khoản chỉ dùng Google
Given: tài khoản chỉ dùng Google và khách đã xác minh OTP đặt lại mật khẩu
When: khách nhập hai lần cùng mật khẩu hợp lệ trong thời hạn cho phép
Then: hệ thống bỏ qua kiểm tra trùng mật khẩu cũ, lưu mật khẩu Sobie và giữ liên kết Google
And: khách đăng nhập được vào cùng tài khoản bằng mật khẩu vừa tạo và bằng Google

### AC-21: Tài khoản bị khóa trước khi lưu
Given: khách đã xác minh OTP rồi tài khoản bị khóa theo UC-08
When: khách gửi mật khẩu mới hợp lệ trong thời hạn cho phép
Then: hệ thống không lưu mật khẩu, không khôi phục phiên đã kết thúc và thông báo "Tài khoản đã bị khóa"

### AC-22: Hoàn tác khi lưu thất bại
Given: khách đã xác minh OTP, mật khẩu mới hợp lệ và tài khoản còn nhiều phiên
When: xảy ra lỗi khi lưu mật khẩu hoặc khi xóa phiên sau khi đã ghi mật khẩu
Then: hệ thống báo đặt lại mật khẩu không thành công và hoàn tác toàn bộ transaction
And: mật khẩu trước khi lưu và mọi phiên trước thao tác đều giữ nguyên

## Dependencies
- **Upstream UC:** [UC-02 Đăng nhập](UC-02-login.md), [UC-08 Khóa và mở khóa tài khoản](UC-08-lock-unlock-account.md)
- **Downstream UC:** [UC-02 Đăng nhập](UC-02-login.md)
- **External Systems:** Dịch vụ gửi email OTP.
- **Module nội bộ:** notification (gửi email OTP qua `facade.send_email`).

## Notes
- Áp dụng quy tắc OTP của [UC-01](UC-01-register-account.md) và quy tắc mật khẩu mới của [UC-05](UC-05-change-password.md). Khách xác minh bằng OTP, không cần nhập mật khẩu hiện tại.

### Quyết định đã chốt
- Chỉ Khách hàng dùng chức năng quên mật khẩu ở storefront. Portal không có nút này (đã chốt 25/12/2026).
- OTP qua email có hiệu lực 5 phút, sai lần thứ năm thì khóa mã. Gửi lại sau đủ 5 phút theo UC-01 (đã chốt 25/12/2026).
- Email không có tài khoản hoặc tài khoản bị khóa không nhận mã và vẫn thấy cùng thông báo như email đủ điều kiện (đã chốt 25/12/2026).
- Tài khoản chỉ dùng Google được tạo mật khẩu Sobie và đăng nhập bằng cả hai cách (đã chốt 25/12/2026).
- Mật khẩu mới theo UC-05. Đặt lại thành công kết thúc mọi phiên và đưa khách về trang đăng nhập để tự đăng nhập lại (đã chốt 25/12/2026).
- Email Nhân viên hoặc Admin được xử lý như email không có tài khoản, cùng thông báo và không gửi mã (GD-94, đã chốt 26/12/2026).
- Email không được gửi mã vẫn có cùng màn hình nhập mã, đồng hồ gửi lại, giới hạn 5 lần sai và thông báo lỗi như email được gửi mã (GD-95, đã chốt 26/12/2026).
- Khách có 5 phút từ lúc xác minh đúng mã để đặt mật khẩu mới. Quá hạn phải nhập lại email (GD-96, đã chốt 26/12/2026).
- Gửi email lỗi thì ghi log, giữ cùng thông báo và cho gửi lại sau đủ 5 phút (GD-97, đã chốt 26/12/2026).
- Khách đã đăng nhập storefront mở trang quên mật khẩu được chuyển về trang chủ như UC-01 luồng 1a (GD-98, đã chốt 26/12/2026).
- Nếu tài khoản bị khóa giữa lúc xác minh mã và lúc lưu mật khẩu, hệ thống không lưu và thông báo "Tài khoản đã bị khóa" (GD-99, đã chốt 26/12/2026).

### Giả định [GD]
Không còn giả định chờ duyệt.

## History
- v1 (2026-12-25): mô tả luồng quên mật khẩu ở storefront theo BR-010 và AC-1 đến AC-22.
- v2 (2026-12-26): chốt xử lý email và phiên đăng nhập, giới hạn đặt mật khẩu mới còn 5 phút và báo rõ khi tài khoản bị khóa.

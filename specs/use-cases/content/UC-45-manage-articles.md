# UC-45: Quản lý bài viết Góc SOBIE

## Metadata
- **ID:** UC-45
- **Module:** content
- **Liên quan tới BR:** BR-009 (BR-GIAIDOAN2)
- **Status:** draft
- **Phạm vi:** Giai đoạn 2

## Actor
Nhân viên

## Trigger
Nhân viên mở mục quản lý bài viết Góc SOBIE tại portal.

## Preconditions
- Nhân viên đã đăng nhập portal và có phiên hợp lệ.

## Main Flow
1. Hệ thống kiểm tra quyền Nhân viên cho mỗi yêu cầu. Portal đọc DB trực tiếp, hiện mọi bài theo thứ tự đã lưu, gồm cả bài Ẩn, không phân trang. Các trang quản lý không cache và trả `Cache-Control: no-store`.
2. Nhân viên chọn tạo bài, nhập tiêu đề và nội dung, có thể tải ảnh đại diện và chèn ảnh vào nội dung rồi bấm lưu.
3. Máy chủ cắt khoảng trắng hai đầu tiêu đề, yêu cầu từ 1 đến 255 ký tự.
4. Máy chủ lọc nội dung trước khi lưu. Chỉ giữ văn bản và 6 loại định dạng gồm đề mục, chữ đậm, chữ nghiêng, danh sách, liên kết và ảnh. Loại script, thuộc tính sự kiện, liên kết `javascript:` và mọi thành phần ngoài danh sách cho phép. Giữ ảnh ngoài trong nội dung bài nếu địa chỉ dùng HTTP hoặc HTTPS. Loại mọi kiểu địa chỉ ảnh ngoài khác, kể cả `javascript:` và `data:`.
5. Hệ thống yêu cầu nội dung sau lọc có chữ hoặc ảnh, tối đa 20.000 ký tự chữ. Với tệp tải lên làm ảnh đại diện hoặc ảnh trong bài, hệ thống nhận diện JPEG, PNG hoặc WebP bằng chữ ký tệp, giới hạn 5 MB mỗi ảnh và tải ảnh hợp lệ lên R2.
6. Trong một transaction, hệ thống sinh địa chỉ duy nhất từ tiêu đề, lưu bài ở trạng thái Ẩn, cuối thứ tự, cùng thời điểm tạo và cập nhật theo UTC. Địa chỉ dùng chữ thường không dấu và số, nối bằng dấu gạch ngang. Nếu trùng, thêm số vào cuối địa chỉ bài sau, kể cả khi ghi đồng thời.
7. Sau khi PostgreSQL commit, hệ thống xóa cache Redis của danh sách bài Hiển thị, dọn ảnh hết tham chiếu theo 7a và báo thành công. Áp dụng cho tạo, sửa, đổi trạng thái, đổi thứ tự và xóa bài.

## Alternative Flows
- **2a. Sửa bài:** Nhân viên sửa tiêu đề, nội dung hoặc ảnh rồi lưu. Có thể gỡ ảnh đại diện để dùng lại ảnh mặc định của Sobie. Áp dụng bước 3–5. Trong một transaction, cập nhật bài và thời điểm cập nhật, giữ thời điểm tạo, trạng thái và thứ tự. Giữ địa chỉ nếu tiêu đề không đổi. Nếu đổi tiêu đề, sinh địa chỉ mới theo bước 6, địa chỉ cũ trả 404, không chuyển hướng. Sau bước 7, khách tải lại chi tiết bài Hiển thị sẽ thấy nội dung mới.
- **2b. Đổi trạng thái:** Nhân viên ẩn hoặc cho hiển thị bài. Trong một transaction, hệ thống lưu trạng thái và đưa bài xuống cuối mỗi lần chuyển từ Ẩn sang Hiển thị, kể cả lần đầu. Yêu cầu hiện bài đang Hiển thị giữ nguyên thứ tự. Sau bước 7, bài Ẩn rời danh sách và trang chủ, chi tiết trả 404.
- **2c. Xóa bài:** Nhân viên chọn xóa. Nếu hủy xác nhận, giữ nguyên bài và ảnh. Nếu xác nhận, xóa hẳn bài trong một transaction rồi thực hiện bước 7. Không thể khôi phục bài đã xóa.
- **2d. Đổi thứ tự:** Nhân viên kéo thả hoặc dùng bàn phím kích hoạt nút Lên/Xuống rồi bấm lưu thứ tự. Trong một transaction, hệ thống kiểm tra danh sách gửi lên có đúng mỗi bài hiện có một lần rồi lưu thứ tự chung cho trang chủ và danh sách. Tiếp tục bước 7.
- **7a. Dọn ảnh:** Sau khi thay, gỡ ảnh hoặc xóa bài, chỉ dọn ảnh R2 do chức năng bài viết quản lý khi xác nhận không còn tham chiếu trong DB. Áp dụng cùng điều kiện cho ảnh mới của lần lưu thất bại.

## Exceptions
- **E1. Sai quyền:** Từ chối Admin và Khách hàng kể cả khi gửi yêu cầu trực tiếp. Không trả dữ liệu quản lý hay ghi thay đổi.
- **E2. Thiếu hoặc sai dữ liệu:** Tiêu đề rỗng, quá dài, không có chữ cái hay chữ số nào để sinh địa chỉ, nội dung sau lọc không có chữ và không có ảnh, hoặc nội dung quá 20.000 ký tự thì báo lỗi và từ chối lưu.
- **E3. Lỗi ảnh:** Chỉ cần một tệp sai định dạng, vượt 5 MB hoặc tải lên R2 thất bại, từ chối cả lần lưu. Báo lỗi, giữ dữ liệu đã nhập và bài hiện có. Dọn ảnh theo 7a.
- **E4. Danh sách thay đổi:** Nếu danh sách gửi lên không còn khớp do bài được thêm hoặc xóa, từ chối toàn bộ thứ tự mới và yêu cầu tải lại.
- **E5. Lỗi ghi DB:** Khi rollback, giữ nguyên dữ liệu cũ, không xóa cache và áp dụng 7a. Nếu chưa rõ kết quả commit, giữ ảnh và ghi log theo UC-14 E11.
- **E6. Redis lỗi sau commit:** Thử lại tối đa 3 lần (GD-134). Nếu vẫn lỗi, ghi log cảnh báo và vẫn báo thành công. Danh sách và trang chủ có thể còn dữ liệu cũ tới lần xóa cache thành công tiếp theo hoặc hết TTL còn lại.

## Postconditions
- Thao tác thành công lưu trọn vẹn thay đổi. UC-44 chỉ cho khách mở chi tiết bài Hiển thị.
- Hủy xóa hoặc từ chối lưu không làm thay đổi bài và thứ tự đã lưu.

## Acceptance Criteria

### AC-1: Phân quyền portal
Given: Admin và Khách hàng đều đã đăng nhập
When: mỗi người yêu cầu danh sách, tạo, sửa, ẩn, hiện, xóa và lưu thứ tự trực tiếp
Then: cả 14 yêu cầu bị từ chối, không trả dữ liệu quản lý và không thay đổi bài

### AC-2: Danh sách quản lý
Given: có 13 bài gồm 5 bài Ẩn xen giữa các bài Hiển thị
When: Nhân viên mở mục quản lý
Then: hiện đủ 13 bài theo thứ tự đã lưu trên 1 trang, không có phân trang

### AC-3: Tạo bài không có ảnh
Given: đã có 2 bài
When: Nhân viên lưu bài thứ 3 có tiêu đề và nội dung hợp lệ, không tải ảnh
Then: bài mới đứng thứ 3, ở trạng thái Ẩn, có địa chỉ sinh từ tiêu đề và đủ 2 thời điểm UTC, khách mở bài nhận 404

### AC-4: Giới hạn tiêu đề
Given: nội dung có 1 đoạn văn
When: Nhân viên lưu lần lượt tiêu đề gồm toàn khoảng trắng, 255 và 256 ký tự có thêm khoảng trắng hai đầu
Then: chỉ lần thứ 2 thành công, tiêu đề lưu đúng 255 ký tự sau khi cắt

### AC-5: Giữ định dạng hợp lệ
Given: Nhân viên nhập 1 đề mục, 1 đoạn đậm, 1 đoạn nghiêng, 1 danh sách, 1 liên kết hợp lệ và 1 ảnh tải lên
When: Nhân viên lưu rồi mở lại bài
Then: cả 6 loại còn nguyên

### AC-6: Lọc trên máy chủ
Given: yêu cầu gửi trực tiếp chứa chữ "Bơi", script, thuộc tính sự kiện, liên kết `javascript:`, video và ảnh ngoài `https://example.org/boi.jpg`
When: máy chủ lưu bài
Then: giữ chữ “Bơi” và ảnh ngoài với nguyên địa chỉ HTTPS, loại script, thuộc tính sự kiện, liên kết `javascript:` và video

### AC-7: Kiểm tra nội dung sau lọc
Given: tiêu đề hợp lệ
When: Nhân viên lần lượt gửi nội dung trống, chỉ có script, chỉ có ảnh `javascript:alert(1)`, chỉ có ảnh `data:image/png;base64,AA==`, chỉ có ảnh `http://example.org/a.jpg`, chỉ có ảnh `https://example.org/a.jpg` và chỉ có 1 ảnh hợp lệ tải lên
Then: 4 lần đầu báo thiếu nội dung, 3 lần cuối lưu được ảnh

### AC-8: Định dạng và dung lượng ảnh
Given: có 3 tệp JPEG, PNG và WebP đúng chữ ký, mỗi tệp 5 MB
When: Nhân viên lần lượt dùng từng tệp làm ảnh đại diện và ảnh trong bài
Then: cả 6 trường hợp đều lưu được ảnh trên R2

### AC-9: Từ chối toàn bộ lần lưu
Given: bài A có 1 ảnh và Nhân viên đã sửa nội dung
When: ở từng vị trí ảnh đại diện và ảnh trong bài, thử tệp giả đuôi JPEG có chữ ký sai, ảnh vượt 5 MB đúng 1 byte và lỗi tải R2
Then: cả 6 lần đều báo lỗi, giữ nội dung vừa nhập trên form, DB giữ nguyên bài A và ảnh cũ

### AC-10: Trùng địa chỉ
Given: 2 tiêu đề sinh cùng địa chỉ
When: Nhân viên tạo 2 bài lần lượt hoặc gửi 2 yêu cầu đồng thời
Then: mỗi kịch bản lưu đủ 2 bài có địa chỉ khác nhau, địa chỉ bài sau có thêm số ở cuối
And: tiêu đề "Chọn size đồ bơi" sinh địa chỉ "chon-size-do-boi", tiêu đề "???" bị báo lỗi và không lưu

### AC-11: Sửa nội dung
Given: A đang Hiển thị ở vị trí 2, tạo ngày 23/12/2026
When: Nhân viên sửa nội dung ngày 25/12/2026 UTC và giữ tiêu đề
Then: A giữ địa chỉ, thời điểm tạo, trạng thái và vị trí 2, thời điểm cập nhật đổi sang ngày 25/12 UTC, khách tải lại thấy nội dung mới

### AC-12: Đổi tiêu đề
Given: A đang Hiển thị với tiêu đề "Chọn size"
When: Nhân viên đổi thành "Bảo quản đồ bơi"
Then: địa chỉ mới theo tiêu đề mới mở đúng A, địa chỉ cũ trả HTTP 404, không chuyển hướng

### AC-13: Gỡ ảnh đại diện
Given: A có 1 ảnh đại diện và 1 ảnh nội dung
When: Nhân viên gỡ ảnh đại diện và lưu
Then: A dùng ảnh mặc định của Sobie, ảnh nội dung vẫn còn

### AC-14: Hiện lần đầu và hiện lặp
Given: thứ tự A, B, C với A chưa từng hiện, B và C đang hiện
When: Nhân viên cho hiện A rồi yêu cầu hiện B lần nữa
Then: sau mỗi thao tác thứ tự đều là B, C, A và cả 3 bài đều Hiển thị

### AC-15: Ẩn rồi hiện lại
Given: A, B, C đang Hiển thị theo thứ tự đó, xóa cache thành công
When: Nhân viên ẩn A rồi cho hiện lại
Then: khi ẩn chỉ còn B, C ở cả 2 nơi và chi tiết A trả 404, khi hiện lại cả 2 nơi có thứ tự B, C, A

### AC-16: Hủy xóa
Given: A có 2 ảnh
When: Nhân viên chọn xóa rồi hủy
Then: A giữ nguyên trạng thái, vị trí, nội dung và cả 2 ảnh

### AC-17: Xác nhận xóa
Given: A đang Hiển thị có 2 ảnh riêng và 1 ảnh còn được bài B dùng
When: Nhân viên xác nhận xóa A
Then: A bị xóa hẳn, không thể khôi phục, chi tiết trả 404, dọn 2 ảnh riêng sau commit và giữ ảnh B còn dùng

### AC-18: Lưu thứ tự chung
Given: 4 bài A, B, C, D đang Hiển thị
When: Nhân viên kéo D lên đầu rồi bấm lưu
Then: trước khi lưu thứ tự vẫn là A, B, C, D, sau khi lưu danh sách là D, A, B, C và trang chủ là D, A, B

### AC-19: Sắp bằng bàn phím
Given: portal có A, B, C theo thứ tự đó
When: chỉ dùng bàn phím đưa C lên 2 lần, xuống 1 lần rồi lưu
Then: mở lại portal thấy A, C, B

### AC-20: Danh sách cũ
Given: Nhân viên đang xếp 3 bài
When: trước khi lưu có người thêm 1 bài hoặc xóa 1 bài
Then: cả 2 trường hợp đều từ chối lưu, yêu cầu tải lại và giữ thứ tự hiện hành của 4 hoặc 2 bài

### AC-21: Dọn ảnh khi sửa
Given: A có 2 ảnh riêng và 1 ảnh dùng chung với B
When: Nhân viên thay 1 ảnh riêng và gỡ 2 ảnh còn lại
Then: sau commit chỉ dọn 2 ảnh riêng cũ, giữ ảnh mới và ảnh B còn dùng

### AC-22: Rollback
Given: đã tải 2 ảnh mới lên R2, cả 2 chưa được bài khác dùng
When: ghi bài lỗi giữa transaction và DB rollback
Then: bài, ảnh cũ và thứ tự không đổi, không gửi lệnh xóa cache, dọn 2 ảnh mới sau khi xác minh hết tham chiếu

### AC-23: Chưa rõ kết quả commit
Given: đã tải 1 ảnh lên R2
When: mất kết nối khi commit và chưa xác minh được kết quả
Then: giữ ảnh vừa tải và ghi log, không xóa cache khi chưa xác nhận commit

### AC-24: Xóa cache sau commit
Given: Redis có danh sách bài Hiển thị
When: Nhân viên lần lượt tạo, sửa, hiện, ẩn, đổi thứ tự và xóa bài
Then: cả 6 lần đều chỉ xóa cache danh sách sau khi transaction tương ứng commit thành công

### AC-25: Redis lỗi
Given: danh sách còn TTL 120 giây
When: DB đã commit thao tác ẩn 1 bài nhưng xóa cache bị timeout
Then: hệ thống thử lại 3 lần, vẫn lỗi thì ghi log cảnh báo, portal báo thành công, chi tiết trả 404 ngay, bản cache cũ tồn tại tối đa 120 giây nếu không được xóa sớm hơn

### AC-26: Không cache portal
Given: Redis có 1 danh sách công khai cũ
When: Nhân viên mở danh sách, trang tạo và trang sửa
Then: cả 3 phản hồi có `Cache-Control: no-store`, không cache HTML hay dữ liệu portal, danh sách phản ánh DB hiện tại

### AC-27: Giới hạn chức năng
Given: Nhân viên có 1 bài
When: Nhân viên mở danh sách, trang tạo và trang sửa
Then: cả 3 trang không có hẹn giờ đăng, bình luận, chia sẻ, phân loại, tìm kiếm bài viết hay xem trước

### AC-28: Giới hạn số ký tự của nội dung
Given: tiêu đề hợp lệ
When: Nhân viên lần lượt lưu nội dung có 20.000 và 20.001 ký tự chữ, cả hai có thêm định dạng và ảnh
Then: lần đầu lưu được, lần sau báo lỗi kèm số ký tự hiện có, không tạo bài và giữ nội dung đã nhập
And: nội dung ngắn dán kèm hơn 1 MB định dạng và ảnh nhúng vẫn lưu được, phần dán kèm bị loại

## Dependencies
- **Downstream UC:** [UC-44 Xem bài viết Góc SOBIE](UC-44-view-articles.md), [UC-09 Xem trang chủ](../catalog/UC-09-view-home-page.md).
- **Related:** [UC-14 E11](../catalog/UC-14-manage-products.md) về ảnh và [UC-17 E4](../catalog/UC-17-manage-taxonomy.md) về lỗi Redis sau commit.
- **External Systems:** R2, Redis.

## Notes
- Ảnh HTTP có thể không hiện khi trang chạy HTTPS.
### Quyết định đã chốt
- Module `content` có schema riêng, lưu tiêu đề, nội dung đã lọc, địa chỉ duy nhất, ảnh, trạng thái, thứ tự và thời điểm tạo, cập nhật. Trang chủ lấy bài qua `facade` của `content` (đã chốt 25/12/2026).
- Chỉ Nhân viên quản lý bài. Bài có 2 trạng thái Ẩn và Hiển thị. Xóa sau xác nhận là xóa hẳn (đã chốt 25/12/2026).
- Tiêu đề dài tối đa 255 ký tự sau khi cắt khoảng trắng hai đầu. (GD-112, đã chốt 26/12/2026)
- Giữ ảnh trong nội dung bài trỏ tới trang web khác. (GD-113, đã chốt 26/12/2026)
- Nhân viên có thể gỡ ảnh đại diện để bài dùng lại ảnh mặc định của Sobie. (GD-114, đã chốt 26/12/2026)
- Địa chỉ dùng chữ thường không dấu và số, nối bằng dấu gạch ngang. Khi trùng, thêm số vào cuối địa chỉ bài sau kể cả khi tạo đồng thời. Tiêu đề không có chữ cái hay chữ số nào thì báo lỗi. (GD-115, đã chốt 26/12/2026)
- Mỗi lần chuyển từ Ẩn sang Hiển thị đều đưa bài xuống cuối, kể cả lần đầu, còn yêu cầu hiện lặp giữ nguyên thứ tự. (GD-116, đã chốt 26/12/2026)

- Giữ ảnh ngoài trong nội dung bài nếu địa chỉ dùng HTTP hoặc HTTPS. Loại mọi kiểu địa chỉ ảnh ngoài khác, kể cả `javascript:` và `data:`. (GD-149, đã chốt 26/12/2026)
- Portal hiện mọi bài trên một trang theo thứ tự đã lưu, cho kéo thả hoặc dùng nút Lên/Xuống rồi bấm Lưu. Danh sách không còn khớp với DB thì từ chối và yêu cầu tải lại. (GD-117, đã chốt 27/12/2026)
- Bảng `content.article` không có bảng ảnh riêng. Khi dọn ảnh R2, hệ thống tìm địa chỉ ảnh trong ảnh đại diện và nội dung của các bài còn lại. Không lưu người viết. (GD-156, đã chốt 26/12/2026)
- Bài không có ảnh đại diện dùng ảnh mặc định ghi ở UC-44. (GD-166, đã chốt 27/12/2026)
- Nội dung mỗi bài tối đa 20.000 ký tự, chỉ đếm chữ người đọc thấy kể cả khoảng trắng, không tính tiêu đề, ảnh và mã định dạng. Không giới hạn theo dung lượng. (đã chốt 27/12/2026)

### Giả định [GD]
Không còn giả định chờ duyệt.

## History
- v1 (2026-12-25): Đặc tả quản lý bài viết Góc SOBIE tại portal.
- v2 (2026-12-26): Chốt giới hạn tiêu đề, ảnh ngoài, gỡ ảnh đại diện, địa chỉ bài và thứ tự khi hiện lại.
- v3 (2026-12-26): Chấp nhận ảnh ngoài HTTP và HTTPS trong nội dung bài.
- v4 (2026-12-26): thử lại tối đa 3 lần khi xóa cache lỗi, theo quy tắc chung của UC dùng cache.
- v5 (2026-12-27): chốt cách xếp thứ tự (GD-117), bảng `content.article` (GD-156) và ảnh mặc định (GD-166).
- v6 (2026-12-27): giới hạn nội dung 20.000 ký tự, thêm AC-28.

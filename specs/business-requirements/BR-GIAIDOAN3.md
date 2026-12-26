# BR-GIAIDOAN3: Yêu cầu nghiệp vụ giai đoạn 3

> Danh sách hạng mục developer chuyển từ giai đoạn 2 sang. Chưa viết BR chi tiết.

| Hạng mục | Nguồn | Hiện trạng ở giai đoạn 2 |
|---|---|---|
| Đăng ký nhận ưu đãi qua email | GD-07 của [BR-GIAIDOAN2](BR-GIAIDOAN2.md), chốt 25/12/2026 | Footer có ô nhập email, bấm gửi thì báo "Tính năng sắp ra mắt", không lưu email |
| Outbox table và background worker để xóa cache | GD-134, chốt 26/12/2026 | Xóa key lỗi thì thử lại tối đa 3 lần, vẫn lỗi thì chờ TTL |

## History

- v1 (2026-12-25): tạo tài liệu với hạng mục đăng ký nhận ưu đãi qua email.
- v2 (2026-12-26): thêm outbox table và background worker để xóa cache theo GD-134.

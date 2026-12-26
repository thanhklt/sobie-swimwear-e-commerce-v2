@AGENTS.md

## Hàm dùng chung trong app/

`app/helper.py` chứa các hàm dùng chung cho các thư mục cùng cấp trong `app/` như `database/`, `security/`, `shared/` và `modules/`. Hiện có hai hàm `get_file_hash` và `static_url`.

Trong template, mọi liên kết CSS/JS nội bộ phải dùng `static_url` để có `?v=`, ví dụ `static_url(request, 'css/ten-file.css')`.
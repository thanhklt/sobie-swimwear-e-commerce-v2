"""Đổi chữ tiếng Việt thành dạng địa chỉ."""

import re
import unicodedata


def slugify(value: str) -> str:
    """Chữ thường không dấu và số, nối bằng gạch ngang; rỗng khi không có chữ hay số nào dùng được."""
    value = unicodedata.normalize("NFD", value.lower().replace("đ", "d"))
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub("[^a-z0-9]+", "-", value).strip("-")

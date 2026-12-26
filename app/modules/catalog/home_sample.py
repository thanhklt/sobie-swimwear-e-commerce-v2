"""Ba ô điều hướng theo giới tính trên trang chủ."""

from urllib.parse import urlencode

from app.modules.catalog.schemas import HomeCategoryTile
from app.shared.web.rendering import asset_url

HOME_CATEGORY_TILES = tuple(
    HomeCategoryTile(
        ("Đồ bơi", gender.lower()),
        asset_url(f"sobie-hinh-danh-muc/trang-chu-{image}.webp"),
        alt,
        f"/products?{urlencode({'gender': gender})}",
    )
    for gender, image, alt in (
        ("Nữ", "nu", "Nữ vận động viên chỉnh kính bơi"),
        ("Nam", "nam", "Nam vận động viên bơi trên biển"),
        ("Trẻ em", "tre-em", "Áo bơi trẻ em trên cát"),
    )
)

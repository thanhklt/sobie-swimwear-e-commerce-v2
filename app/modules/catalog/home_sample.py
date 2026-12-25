"""Ba ô điều hướng theo giới tính trên trang chủ."""

from urllib.parse import urlencode

from app.modules.catalog.schemas import HomeCategoryTile

HOME_CATEGORY_TILES = tuple(
    HomeCategoryTile(
        ("Đồ bơi", gender.lower()),
        f"/static/images/home/tile-{image}.jpg",
        alt,
        f"/products?{urlencode({'gender': gender})}",
    )
    for gender, image, alt in (
        ("Nữ", "women", "Nữ vận động viên chỉnh kính bơi"),
        ("Nam", "men", "Nam vận động viên bơi trên biển"),
        ("Trẻ em", "kids", "Áo bơi trẻ em trên cát"),
    )
)

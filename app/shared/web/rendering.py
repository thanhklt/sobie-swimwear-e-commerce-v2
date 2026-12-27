"""Cấu hình Jinja dùng chung để render HTML phía server.

Layout chung và trang lỗi dùng tên trần. Template của module dùng tiền tố module.
"""

from pathlib import Path

from fastapi.templating import Jinja2Templates
from jinja2 import ChoiceLoader, Environment, FileSystemLoader, PrefixLoader

from app.config.settings import Config
from app.config.store import STORE_FACEBOOK_URL, STORE_INSTAGRAM_URL, STORE_HOTLINE, STORE_SHIPPING_FEE, STORE_ZALO_URL
from app.helper import static_url
from app.shared import formatting

_APP_DIR = Path(__file__).resolve().parents[2]
_modules: dict[str, FileSystemLoader] = {}

templates = Jinja2Templates(
    context_processors=[lambda _request: {"qr_payment_enabled": Config.QR_PAYMENT_ENABLED}],
    env=Environment(
        autoescape=True,
        loader=ChoiceLoader([
            FileSystemLoader([
                _APP_DIR / "shared" / "web" / "templates",
                _APP_DIR / "error" / "templates",
            ]),
            PrefixLoader(_modules),
        ]),
    ),
)


def asset_url(key: str) -> str:
    return f"{Config.R2_PUBLIC_BASE_URL.rstrip('/')}/{key.lstrip('/')}"


templates.env.globals["asset_url"] = asset_url
templates.env.globals["static_url"] = static_url
templates.env.filters["review_score"] = formatting.review_score
templates.env.filters["vnd"] = formatting.vnd_storefront
templates.env.filters["vnd_admin"] = formatting.vnd_portal
templates.env.filters["vndate"] = formatting.vn_date
templates.env.filters["vntime"] = formatting.vn_datetime
# Giờ hiện tại theo Asia/Ho_Chi_Minh cho đồng hồ trên header portal (render sẵn trước khi JS chạy).
templates.env.globals["vn_now"] = formatting.vn_now
templates.env.filters["vn_weekday"] = formatting.vn_weekday
templates.env.globals["store"] = {
    "facebook_url": STORE_FACEBOOK_URL,
    "instagram_url": STORE_INSTAGRAM_URL,
    "hotline": STORE_HOTLINE,
    "zalo_url": STORE_ZALO_URL,
    "shipping_fee": STORE_SHIPPING_FEE,
}


def register_templates(module: str, directory: Path) -> None:
    _modules[module] = FileSystemLoader(directory)

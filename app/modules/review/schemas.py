from dataclasses import dataclass
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ReviewParams(BaseModel):
    order_code: str = Field(pattern=r"^[0-9A-HJKMNP-TV-Z]{8}$")
    product_id: str = Field(pattern=r"^SP-[0-9]{4}$")


class ReviewForm(BaseModel):
    model_config = ConfigDict(extra="allow")

    # Đọc đủ các phần multipart để file không bị che bởi giá trị cùng tên gửi sau.
    ratings: list[object] = Field(default_factory=list, alias="rating")
    comments: list[object] = Field(default_factory=list, alias="comment")

    @property
    def rating(self) -> str:
        return self.ratings[0] if len(self.ratings) == 1 and isinstance(self.ratings[0], str) else ""

    def errors(self) -> dict[str, str]:
        errors = {}
        if self.model_extra or any(not isinstance(item, str) for item in self.ratings + self.comments):
            errors["form"] = "Đánh giá chỉ gồm số sao và nhận xét, không kèm ảnh."
        if self.rating not in ("1", "2", "3", "4", "5"):
            errors["rating"] = "Vui lòng chọn số sao nguyên từ 1 đến 5."
        if len(self.normalized_comment) > 1000:
            errors["comment"] = "Nhận xét tối đa 1.000 ký tự."
        elif "\x00" in self.normalized_comment:
            errors["comment"] = "Nhận xét chứa ký tự không hợp lệ."
        return errors

    @property
    def normalized_comment(self) -> str:
        return "".join(item for item in self.comments if isinstance(item, str)).replace("\r\n", "\n")


@dataclass(frozen=True)
class PublicReview:
    reviewer_code: str
    rating: int
    comment: str | None
    created_at: datetime


@dataclass(frozen=True)
class ProductReviews:
    count: int
    latest: tuple[PublicReview, ...]

class ProductNotFound(Exception):
    """Không có sản phẩm trong đơn của khách."""


class ReviewDenied(Exception):
    """Đơn chưa giao thành công hoặc khách đã đánh giá."""


class ReviewFormError(Exception):
    def __init__(self, product, messages):
        self.product = product
        self.messages = messages


class ReviewSaveError(Exception):
    def __init__(self, product):
        self.product = product

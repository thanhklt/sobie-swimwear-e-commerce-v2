"""Lọc HTML của bài viết bằng cách dựng lại từ đầu theo danh sách thẻ, thuộc tính được phép.

Kết quả chỉ gồm những gì file này tự ghi ra, không có đoạn nào chép nguyên từ đầu vào.
"""

import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit

_ALIASES = {"h1": "h2", "h4": "h3", "h5": "h3", "h6": "h3", "b": "strong", "i": "em"}
_BLOCKS = frozenset({"p", "h2", "h3"})
_LISTS = frozenset({"ul", "ol"})
_INLINE = frozenset({"strong", "em", "a"})
# Thẻ khối ngoài danh sách: bỏ thẻ nhưng vẫn ngắt đoạn, để hai đoạn không dính vào nhau.
_BREAKS = frozenset(
    "address article aside blockquote dd div dl dt fieldset figcaption figure footer form header hr main nav pre "
    "section table tbody td tfoot th thead tr".split()
)
# Bỏ cả nội dung bên trong.
_DROPPED = frozenset(
    "audio canvas iframe math noembed noframes noscript object script select style svg template textarea title "
    "video".split()
)
_MAX_DEPTH = 20

_CONTROLS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\ud800-\udfff]")
_URL_CONTROLS = re.compile(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff]")


@dataclass(frozen=True)
class ArticleHtml:
    html: str
    image_urls: frozenset[str]
    has_content: bool
    text_length: int  # số ký tự chữ được giữ lại, kể cả khoảng trắng


def clean_text(value: str) -> str:
    """Bỏ ký tự điều khiển, kể cả NUL mà PostgreSQL không lưu được. Giữ tab và xuống dòng."""
    return _CONTROLS.sub("", value)


def clean(html: str, uploads: Mapping[str, str] | None = None) -> ArticleHtml:
    """Lọc `html`. `uploads` đổi địa chỉ tạm của ảnh vừa chọn (`upload:0`) thành địa chỉ được ghi ra."""
    parser = _Rebuilder(uploads or {})
    # Sau dấu ">" cuối cùng không còn thẻ nào trọn vẹn. Escape sẵn để html.parser không quét lại nhiều lần.
    end = html.rfind(">") + 1
    parser.feed(html[:end] + html[end:].replace("<", "&lt;"))
    parser.close()
    parser.finish()
    return ArticleHtml(
        "".join(parser.out), frozenset(parser.image_urls), parser.has_text or bool(parser.image_urls),
        parser.text_length,
    )


def _clean_url(value: str) -> str:
    # Trình duyệt bỏ tab và xuống dòng ở mọi vị trí trong địa chỉ, nên phải bỏ trước khi xét scheme.
    return _URL_CONTROLS.sub("", value).strip().replace(" ", "%20")


def _is_web_url(value: str) -> bool:
    try:
        parts = urlsplit(value)
        return parts.scheme in ("http", "https") and bool(parts.hostname)
    except ValueError:
        return False


def _link_url(value: str) -> str | None:
    url = _clean_url(value)
    internal = url.startswith("/") and url[1:2] not in ("/", "\\")
    if internal or _is_web_url(url) or re.match(r"(?:mailto|tel):.", url, re.IGNORECASE):
        return url
    return None


class _Rebuilder(HTMLParser):
    def __init__(self, uploads: Mapping[str, str]):
        super().__init__(convert_charrefs=True)
        self.uploads = uploads
        self.out: list[str] = []
        self.open: list[tuple[str, int]] = []  # (thẻ đang mở, vị trí thẻ mở trong out)
        self.dropped: str | None = None
        self.dropped_depth = 0
        self.has_text = False
        self.text_length = 0
        self.image_urls: list[str] = []

    def finish(self) -> None:
        while self.open:
            self._pop()

    def _push(self, tag: str, attributes: str = "") -> None:
        self.open.append((tag, len(self.out)))
        self.out.append(f"<{tag}{attributes}>")

    def _pop(self) -> str:
        tag, start = self.open.pop()
        if len(self.out) == start + 1:
            del self.out[start]  # thẻ rỗng
        else:
            self.out.append(f"</{tag}>")
        return tag

    def _close(self, tag: str) -> None:
        while self._pop() != tag:
            pass

    def _is_open(self, tag: str) -> bool:
        return any(name == tag for name, _ in self.open)

    def _top(self) -> str | None:
        return self.open[-1][0] if self.open else None

    def _close_block(self) -> None:
        while self.open and self._top() not in _LISTS and self._top() != "li":
            self._pop()

    def _open_flow(self) -> None:
        """Chữ và thẻ trong dòng luôn nằm trong đoạn, đề mục hoặc mục danh sách."""
        if not self.open:
            self._push("p")
        elif self._top() in _LISTS:
            self._push("li")

    def _open_list_item(self) -> None:
        self._close_block()
        if not any(name in _LISTS for name, _ in self.open):
            self._push("ul")
        while self._top() not in _LISTS:
            self._pop()
        self._push("li")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self.dropped:
            self.dropped_depth += tag == self.dropped
            return
        if tag in _DROPPED:
            self.dropped, self.dropped_depth = tag, 1
            return
        tag = _ALIASES.get(tag, tag)
        attributes = {name: value or "" for name, value in reversed(attrs)}  # trùng tên thì lấy giá trị đầu
        if tag in _BREAKS:
            self._close_block()
        elif tag in _BLOCKS:
            self._close_block()
            if self._top() in _LISTS:
                self._push("li")
            self._push(tag)
        elif tag == "li":
            self._open_list_item()
        elif tag == "br":
            self._open_flow()
            self.out.append("<br>")
        elif tag == "img":
            self._add_image(attributes)
        elif len(self.open) >= _MAX_DEPTH:
            return
        elif tag in _LISTS:
            self._close_block()
            if self._top() in _LISTS:
                self._push("li")
            self._push(tag)
        elif tag in _INLINE:
            self._open_inline(tag, attributes)

    def _open_inline(self, tag: str, attributes: dict[str, str]) -> None:
        url = _link_url(attributes.get("href", "")) if tag == "a" else None
        if tag == "a" and self._is_open("a"):
            self._close("a")
        if tag == "a" and url is None:
            return
        self._open_flow()
        self._push(tag, f' href="{escape(url)}"' if url else "")

    def _add_image(self, attributes: dict[str, str]) -> None:
        url = _clean_url(attributes.get("src", ""))
        url = self.uploads.get(url, url if _is_web_url(url) else "")
        if not url:
            return
        self._open_flow()
        alt = clean_text(attributes.get("alt", ""))
        self.out.append(f'<img src="{escape(url)}" alt="{escape(alt)}">')
        self.image_urls.append(url)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        # Trình duyệt bỏ qua dấu "/" ở <script/>; chỉ svg và math tự đóng thật.
        if tag not in _DROPPED or tag in ("svg", "math"):
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if self.dropped:
            self.dropped_depth -= tag == self.dropped
            if not self.dropped_depth:
                self.dropped = None
            return
        tag = _ALIASES.get(tag, tag)
        if tag in _BREAKS:
            self._close_block()
        elif self._is_open(tag):
            self._close(tag)

    def handle_data(self, data: str) -> None:
        data = clean_text(data)
        if self.dropped or not data:
            return
        if (not self.open or self._top() in _LISTS) and not data.strip():
            return  # khoảng trắng giữa các khối
        self._open_flow()
        self.out.append(escape(data, quote=False))
        self.text_length += len(data)
        self.has_text = self.has_text or any(
            not char.isspace() and unicodedata.category(char)[0] != "C" for char in data
        )

    def parse_marked_section(self, i: int, report: int = 1) -> int:
        # Bản gốc ném AssertionError với "<![" lạ; trình duyệt coi đó là chú thích.
        return self.parse_bogus_comment(i)

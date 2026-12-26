"""Tạo URL tệp tĩnh theo nội dung."""

import hashlib
from functools import lru_cache
from pathlib import Path

from fastapi import Request

STATIC_DIR = Path(__file__).parent / "static"
STATIC_PREFIXES = {
    "identity": STATIC_DIR.parent / "modules" / "identity" / "css",
    "shared": STATIC_DIR.parent / "shared" / "static",
}


@lru_cache(maxsize=None)
def get_file_hash(filepath: str) -> str:
    prefix, _, relative_path = filepath.partition("/")
    if prefix in STATIC_PREFIXES:
        full_path = STATIC_PREFIXES[prefix] / relative_path
    else:
        full_path = STATIC_DIR / filepath
    if not full_path.exists():
        return "1"
    content = full_path.read_bytes()
    return hashlib.sha256(content).hexdigest()[:8]


def static_url(request: Request, path: str) -> str:
    base_url = request.url_for("static", path=path).path
    file_hash = get_file_hash(path)
    return f"{base_url}?v={file_hash}"

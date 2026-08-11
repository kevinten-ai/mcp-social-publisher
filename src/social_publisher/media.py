"""Bounded, signature-checked media access for opt-in publishing."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Iterator

MAX_PATH_CHARS = 4_096
MAX_IMAGE_BYTES = 5 * 1024 * 1024

_IMAGE_MIMES = {
    ".jpeg": "image/jpeg",
    ".jpg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}


@dataclass(frozen=True)
class ImageAsset:
    path: Path
    mime_type: str
    size: int


class _LimitedReader:
    def __init__(self, source: BinaryIO, *, max_bytes: int, expected_size: int):
        self._source = source
        self._max_bytes = max_bytes
        self._expected_size = expected_size
        self._read = 0

    def read(self, size: int = -1) -> bytes:
        chunk = self._source.read(size)
        self._read += len(chunk)
        if self._read > self._max_bytes or self._read > self._expected_size:
            raise ValueError("Image changed or exceeded its limit after validation")
        if (size < 0 or not chunk) and self._read != self._expected_size:
            raise ValueError("Image changed or exceeded its limit after validation")
        return chunk

    def __getattr__(self, name: str):
        return getattr(self._source, name)


def validate_image(file_path: str) -> ImageAsset:
    if not isinstance(file_path, str) or not file_path:
        raise ValueError("Image path must be a non-empty string")
    if len(file_path) > MAX_PATH_CHARS:
        raise ValueError(f"Image path exceeds the {MAX_PATH_CHARS}-character maximum")
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Image not found: {file_path}")
    mime_type = _IMAGE_MIMES.get(path.suffix.lower())
    if mime_type is None:
        raise ValueError("Image must be PNG, JPEG, or WebP")
    size = path.stat().st_size
    if size <= 0:
        raise ValueError("Image is empty")
    if size > MAX_IMAGE_BYTES:
        raise ValueError(f"Image exceeds the {MAX_IMAGE_BYTES}-byte maximum")

    with path.open("rb") as source:
        header = source.read(12)
    valid = {
        "image/png": header.startswith(b"\x89PNG\r\n\x1a\n"),
        "image/jpeg": header.startswith(b"\xff\xd8\xff"),
        "image/webp": (
            len(header) >= 12 and header.startswith(b"RIFF") and header[8:12] == b"WEBP"
        ),
    }
    if not valid[mime_type]:
        raise ValueError(f"Image bytes do not match {mime_type}")
    return ImageAsset(path=path, mime_type=mime_type, size=size)


@contextmanager
def open_validated_image(file_path: str) -> Iterator[tuple[ImageAsset, BinaryIO]]:
    asset = validate_image(file_path)
    with asset.path.open("rb") as source:
        yield (
            asset,
            _LimitedReader(
                source,
                max_bytes=MAX_IMAGE_BYTES,
                expected_size=asset.size,
            ),
        )

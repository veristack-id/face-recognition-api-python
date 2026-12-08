"""HTTP core for the Veristack API.

Every request sends the ``X-API-Key`` header. Keep the key on the server:
never ship it in browser or mobile code.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, BinaryIO, Iterable, Union

import requests

DEFAULT_BASE_URL = "https://veristack.id/api/v1"

# An image can be a file path, raw bytes, or an open binary file.
Image = Union[str, os.PathLike, bytes, BinaryIO]


class VeristackError(Exception):
    """Raised for any non-2xx response. ``body`` holds the parsed JSON error, when there is one.

    Face and document endpoints answer ``{"error": {"code", "message"}, "request_id"}``;
    synthetic document endpoints answer ``{"error": "code", "message"}``. Both are read here.
    """

    def __init__(self, status: int, body: Any, path: str):
        msg = None
        if isinstance(body, dict):
            err = body.get("error")
            if isinstance(err, dict):
                msg = err.get("message")
            msg = msg or body.get("message") or (err if isinstance(err, str) else None)
        elif body:
            msg = str(body)
        super().__init__(f"{path} -> {status}: {msg or f'HTTP {status}'}")
        self.status = status
        self.body = body
        self.path = path

    @property
    def code(self) -> str | None:
        """The error code, e.g. "insufficient_funds", "rate_limited", "no_face"."""
        if not isinstance(self.body, dict):
            return None
        err = self.body.get("error")
        return err.get("code") if isinstance(err, dict) else err

    @property
    def request_id(self) -> str | None:
        """The request id to quote when you report a problem, when the API sent one."""
        return self.body.get("request_id") if isinstance(self.body, dict) else None


def _file_tuple(image: Image) -> tuple[str, Any, str]:
    if isinstance(image, (str, os.PathLike)):
        p = Path(image)
        mime = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
        return (p.name, p.read_bytes(), mime)
    if isinstance(image, (bytes, bytearray)):
        return ("image.jpg", bytes(image), "image/jpeg")
    if hasattr(image, "read"):
        return (Path(getattr(image, "name", "image.jpg")).name, image.read(), "image/jpeg")
    raise TypeError("Image must be a path, bytes or a binary file object.")


class VeristackCore:
    def __init__(self, api_key: str, base_url: str = DEFAULT_BASE_URL, timeout: float = 60.0):
        if not api_key:
            raise ValueError("Veristack: api_key is required (set VERISTACK_API_KEY).")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"X-API-Key": api_key, "Accept": "application/json"})

    def request(self, method: str, path: str, *, json: Any = None, files: Any = None, params: dict | None = None) -> Any:
        """Send a request and return parsed JSON (or text). Raises VeristackError on non-2xx."""
        params = {k: v for k, v in (params or {}).items() if v not in (None, "")}
        res = self.session.request(
            method, self.base_url + path, json=json, files=files, params=params, timeout=self.timeout
        )
        try:
            data = res.json() if res.content else None
        except ValueError:
            data = res.text
        if not res.ok:
            raise VeristackError(res.status_code, data, path)
        return data

    def multipart(
        self, path: str, files: Iterable[tuple[str, Image | None]], fields: dict[str, Any] | None = None
    ) -> Any:
        """POST multipart/form-data. ``files`` is a list of (field, image) pairs and ``fields``
        a dict of plain form values; None images and values are skipped."""
        parts: list[tuple[str, Any]] = [(field, _file_tuple(img)) for field, img in files if img is not None]
        for key, value in (fields or {}).items():
            if value is None:
                continue
            text = ("true" if value else "false") if isinstance(value, bool) else str(value)
            parts.append((key, (None, text)))
        return self.request("POST", path, files=parts)

    def download(self, url: str) -> bytes:
        """Download a URL returned by the API (preview_url, download_url, ...)."""
        res = self.session.get(url, timeout=self.timeout)
        if not res.ok:
            raise VeristackError(res.status_code, res.text, url)
        return res.content


def load_dotenv(path: Path) -> None:
    """Tiny .env loader (KEY=value lines; variables already set win)."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip().strip("'\"")
        os.environ.setdefault(key.strip(), value)

"""Security helpers — SSRF and upload path hardening."""
from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlparse


_SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_filename(name: str) -> str:
    base = (name or "upload.bin").replace("\\", "/").split("/")[-1]
    base = _SAFE_NAME.sub("_", base).strip("._") or "upload.bin"
    return base[:200]


def validate_public_http_url(url: str) -> str | None:
    """Return error message if URL is not a safe public http(s) URL."""
    try:
        parsed = urlparse(url.strip())
    except Exception:
        return "Invalid URL"
    if parsed.scheme not in {"http", "https"}:
        return "Only http/https URLs are allowed"
    if not parsed.hostname:
        return "URL must include a hostname"
    host = parsed.hostname.lower().strip("[]")
    if host in {"localhost", "metadata.google.internal", "0.0.0.0"}:
        return "Localhost and metadata hosts are not allowed"
    try:
        ip = ipaddress.ip_address(host)
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
            or ip.is_unspecified
        ):
            return "Private or reserved IP addresses are not allowed"
    except ValueError:
        if host.endswith((".local", ".internal", ".localhost")):
            return "Internal hostnames are not allowed"
    return None

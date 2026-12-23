"""HTTP client for our own backend and its photos.

A VPN or system proxy normally captures every request Python makes. Requests to THIS computer
(127.0.0.1 / localhost) can't be forwarded by a proxy, which fails with "Server disconnected without
sending a response". So local addresses skip the proxy settings; everything else still follows them
(Telegram keeps using the VPN).
"""
from urllib.parse import urlparse

import httpx

_LOCAL = {"127.0.0.1", "localhost", "::1", "0.0.0.0"}


def is_local(url: str) -> bool:
    host = urlparse(url if "//" in url else "//" + url).hostname or ""
    return host in _LOCAL or host.endswith(".localhost")


def client(url: str, timeout: float) -> httpx.AsyncClient:
    """An async client for talking to `url`; ignores proxy settings only when `url` is on this computer."""
    return httpx.AsyncClient(timeout=timeout, trust_env=not is_local(url))

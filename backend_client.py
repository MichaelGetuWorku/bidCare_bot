"""Client for the AdisBeauty backend (Django API). Active only when BACKEND_URL is set.

.env:  BACKEND_URL=http://127.0.0.1:8000/api/v1   and   BOT_API_KEY=<same key as the backend>
"""
import logging
import os

import httpx

import http_client

log = logging.getLogger("bidcare.backend")
TIMEOUT = 10.0


class BackendError(Exception):
    """`code` is the backend's error code (e.g. PHONE_TAKEN) or UNAVAILABLE."""

    def __init__(self, code: str, status: int | None = None, message: str = "", data: dict | None = None):
        super().__init__(f"{code} {message}".strip())
        self.code, self.status, self.message, self.data = code, status, message, data or {}


def enabled() -> bool:
    return bool(os.environ.get("BACKEND_URL"))


async def _request(method: str, path: str, json: dict | None = None, params: dict | None = None,
                   data: dict | None = None, files: dict | None = None):
    base = os.environ["BACKEND_URL"].rstrip("/")
    headers = {"Authorization": f"Bearer {os.environ.get('BOT_API_KEY', '')}"}
    try:
        async with http_client.client(base, TIMEOUT) as client:
            resp = await client.request(method, base + path, json=json, params=params, data=data, files=files,
                                        headers=headers)
    except httpx.HTTPError as e:  # timeout, connection refused, ...
        log.error("Backend unreachable at %s (%s: %s)", base, type(e).__name__, e)
        raise BackendError("UNAVAILABLE") from e
    log.info("Backend %s %s -> HTTP %s", method, path, resp.status_code)
    try:
        data = resp.json()
    except ValueError:
        data = {}
    if resp.status_code >= 400:
        if resp.status_code == 401:
            log.error("Backend rejected the key: BOT_API_KEY must match in both .env files")
        raise BackendError(data.get("code", f"HTTP_{resp.status_code}"), resp.status_code, data.get("message", ""),
                           data if isinstance(data, dict) else {})
    return data


async def register_customer(telegram_id: int, name: str, phone: str, username: str | None, language: str) -> dict:
    return await _request("POST", "/customers/register", {
        "telegram_id": telegram_id, "name": name, "phone": phone,
        "username": username, "language": language,
    })


async def set_language(telegram_id: int, language: str) -> dict:
    return await _request("PATCH", f"/customers/{telegram_id}", {"language": language})


async def get_customer(telegram_id: int) -> dict:
    return await _request("GET", f"/customers/{telegram_id}")


async def get_balance(telegram_id: int) -> str:
    """Balance as text, e.g. "120.00"."""
    return (await _request("GET", f"/wallet/{telegram_id}"))["balance"]


async def place_bid(telegram_id: int, draw_id: int, amount: str) -> dict:
    return await _request("POST", "/bids/place", {"telegram_id": telegram_id, "draw_id": draw_id, "amount": amount})


async def place_bids(telegram_id: int, draw_id: int, amounts: list[str]) -> dict:
    """Pay for several bids at once (one fee each); all or nothing."""
    return await _request("POST", "/bids/place-many", {"telegram_id": telegram_id, "draw_id": draw_id, "amounts": amounts})


async def bid_slots(telegram_id: int, draw_id: int) -> dict:
    """{"amounts": [...], "max": 5, "remaining": n} for one draw."""
    return await _request("GET", f"/customers/{telegram_id}/bid-slots/{draw_id}")


async def my_bids(telegram_id: int, lang: str = "en") -> list:
    return await _request("GET", f"/customers/{telegram_id}/bids", params={"lang": lang})


async def demo_deposit(telegram_id: int, amount: str) -> dict:
    return await _request("POST", f"/wallet/{telegram_id}/demo-deposit", {"amount": amount})


async def my_orders(telegram_id: int, lang: str = "en") -> list:
    return await _request("GET", f"/customers/{telegram_id}/orders", params={"lang": lang})


async def payment_info(lang: str = "en") -> dict:
    """{telebirr_number, account_name, note}: where customers send money (staff change it in the admin)."""
    return await _request("GET", "/wallet/payment-info", params={"lang": lang})


async def create_deposit(telegram_id: int, amount: str, receipt: bytes) -> dict:
    """Send a deposit for approval: the amount and the photo of the Telebirr receipt."""
    return await _request("POST", f"/wallet/{telegram_id}/deposits", data={"amount": amount},
                          files={"receipt": ("receipt.jpg", receipt, "image/jpeg")})


async def my_deposits(telegram_id: int) -> list:
    return await _request("GET", f"/wallet/{telegram_id}/deposits", params={"limit": 20})


async def my_offers(telegram_id: int, lang: str = "en") -> list:
    return await _request("GET", f"/offers/{telegram_id}", params={"lang": lang})


async def buy_offer(telegram_id: int, offer_id: int, lang: str = "en") -> dict:
    return await _request("POST", f"/offers/{offer_id}/buy", {"telegram_id": telegram_id}, params={"lang": lang})


async def pending_notifications(limit: int = 50) -> list:
    """Messages the backend wants sent (you won / result announced / draw extended)."""
    return await _request("GET", "/notifications/pending", params={"limit": limit})


async def notification_result(notification_id: int, outcome: str, error: str = "") -> dict:
    """outcome: delivered | failed (never retry) | retry (try again later)."""
    return await _request("POST", f"/notifications/{notification_id}/result",
                          {"outcome": outcome, "error": error[:400]})


async def log_status() -> None:
    """Called once at startup: says clearly whether registrations will reach the backend."""
    if not enabled():
        log.warning(
            "BACKEND SYNC IS OFF: BACKEND_URL is not set in the BOT's environment/.env. "
            "New registrations are saved only in the bot's local file and will NOT appear in the backend.")
        return
    url = os.environ["BACKEND_URL"]
    if "localhost" in url:
        log.warning("BACKEND_URL uses 'localhost'. If connections fail, use 127.0.0.1 instead (Windows quirk).")
    try:
        await _request("GET", "/health")
    except BackendError as e:
        log.error("BACKEND NOT REACHABLE at %s (%s). Is 'python manage.py runserver' running? "
                  "Registrations will fail until it is.", url, e.code)
        return
    try:
        await _request("GET", "/customers/0")  # a 404 here proves the API key is accepted
    except BackendError as e:
        if e.code == "CUSTOMER_NOT_FOUND":
            log.info("BACKEND SYNC IS ON: %s is reachable and the API key is accepted.", url)
        elif e.status == 401:
            log.error("BACKEND REJECTED THE API KEY: BOT_API_KEY in the bot's .env must equal "
                      "BOT_API_KEY in the backend's .env.")
        else:
            log.error("Backend check failed: %s", e)


async def draw_pdf(draw_id: int, stage: str, language: str) -> bytes:
    """The bidders PDF of a draw (stage "locked" or "result") as raw bytes."""
    base = os.environ["BACKEND_URL"].rstrip("/")
    headers = {"Authorization": f"Bearer {os.environ.get('BOT_API_KEY', '')}"}
    try:
        async with http_client.client(base, 30.0) as client:
            resp = await client.get(f"{base}/draws/{draw_id}/bids-pdf", params={"stage": stage, "lang": language},
                                    headers=headers)
    except httpx.HTTPError as e:
        log.error("PDF download failed (%s: %s)", type(e).__name__, e)
        raise BackendError("UNAVAILABLE") from e
    log.info("Backend GET /draws/%s/bids-pdf?stage=%s -> HTTP %s", draw_id, stage, resp.status_code)
    if resp.status_code != 200 or not resp.content.startswith(b"%PDF"):
        raise BackendError(f"HTTP_{resp.status_code}", resp.status_code)
    return resp.content

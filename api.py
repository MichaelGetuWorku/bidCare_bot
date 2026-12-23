"""Draw API client.

With BACKEND_URL set (and BOT_API_KEY), items come from the Django backend:
    GET {BACKEND_URL}/draws/open?lang=am     open draws
    GET {BACKEND_URL}/draws/past?lang=am     completed draws with winners
Without BACKEND_URL the bot uses built-in mock data (with a short delay so the
loading screen is visible). Both read the environment when called, so the order
in which .env is loaded does not matter.

Open draw:  {"id", "title", "description", "image" (URL), "fee": "30.00",
             "draw_date": ISO 8601, "max_bid": "100.00"}
Past draw:  {"id", "title", "description", "image", "winner": "Selam M.",
             "winning_bid": "3.47", "announced_at": ISO 8601, "bids_count": null | int}
"""
import asyncio
import logging
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import httpx

import http_client

log = logging.getLogger("bidcare.api")

EAT = timezone(timedelta(hours=3), "EAT")  # East Africa Time (Addis Ababa)
TIMEOUT = 10.0


class ApiError(Exception):
    """The API can't be used. `code` is translated by the bot (api_<code>):
    timeout, http, network or format."""

    def __init__(self, code: str, status: int | None = None):
        super().__init__(code)
        self.code, self.status = code, status


def _normalize(raw: dict) -> dict | None:
    try:
        when = _parse_date(raw["draw_date"])
        return {
            "id": int(raw["id"]),
            "title": str(raw["title"]),
            "description": str(raw.get("description") or ""),
            "image": raw.get("image") or raw.get("image_url"),
            "fee": float(raw["fee"]),
            "draw_date": when,
            # new bids stop here (the backend says when; older backends: the draw time)
            "closes_at": _parse_date(raw["bidding_closes_at"]) if raw.get("bidding_closes_at") else when,
            "max_bid": float(raw.get("max_bid") or 100),
        }
    except (KeyError, TypeError, ValueError) as e:
        log.warning("Skipping invalid item %r: %s", raw, e)
        return None


def _parse_date(value) -> datetime:
    when = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return when if when.tzinfo else when.replace(tzinfo=EAT)


def _normalize_past(raw: dict) -> dict | None:
    try:
        return {
            "id": int(raw["id"]),
            "title": str(raw["title"]),
            "description": str(raw.get("description") or ""),
            "image": raw.get("image") or raw.get("image_url"),
            "winner": str(raw["winner"]),
            "winning_bid": f"{Decimal(str(raw['winning_bid'])):.2f}",
            "announced_at": _parse_date(raw["announced_at"]),
            "bids_count": int(raw["bids_count"]) if raw.get("bids_count") is not None else None,
        }
    except (KeyError, TypeError, ValueError, ArithmeticError) as e:
        log.warning("Skipping invalid past draw %r: %s", raw, e)
        return None


async def _mock_past() -> list[dict]:
    await asyncio.sleep(1.5)
    now = datetime.now(EAT)

    def ago(days: int, hour: int) -> str:
        return (now - timedelta(days=days)).replace(hour=hour, minute=0, second=0, microsecond=0).isoformat()

    return [
        {"id": 2001, "title": "Nail Polish Collection", "description": "8 gel-finish nail polishes in trending colors.",
         "image": "assets/draws/2001.jpg", "winner": "Selam M.", "winning_bid": "3.47", "announced_at": ago(2, 18), "bids_count": 412},
        {"id": 2002, "title": "Vitamin C Face Serum", "description": "30 ml brightening serum duo.",
         "image": "assets/draws/2002.jpg", "winner": "Hanna T.", "winning_bid": "1.93", "announced_at": ago(5, 20), "bids_count": 268},
        {"id": 2003, "title": "Beauty Gift Hamper", "description": "Makeup and skincare essentials in a gift box.",
         "image": "assets/draws/2003.jpg", "winner": "Meron A.", "winning_bid": "8.25", "announced_at": ago(9, 15), "bids_count": 530},
        {"id": 2004, "title": "Compact Powder & Mirror", "description": "Matte finish compact powder, travel size.",
         "image": "assets/draws/2004.jpg", "winner": "Rahel B.", "winning_bid": "5.61", "announced_at": ago(14, 12), "bids_count": 187},
    ]


async def _mock() -> list[dict]:
    await asyncio.sleep(2.0)  # pretend the network is slow
    now = datetime.now(EAT)

    def at(days: int, hour: int) -> str:
        return (now + timedelta(days=days)).replace(hour=hour, minute=0, second=0, microsecond=0).isoformat()

    return [
        {"id": 1001, "title": "Luxury Perfume 100 ml", "description": "Eau de parfum with floral and woody notes. Long-lasting, 100 ml bottle.",
         "image": "assets/draws/1001.jpg", "fee": 30, "draw_date": at(2, 18), "max_bid": 100},
        {"id": 1002, "title": "Lipstick Collection", "description": "Set of 6 long-wear matte lipsticks in everyday and statement shades.",
         "image": "assets/draws/1002.jpg", "fee": 20, "draw_date": at(1, 20), "max_bid": 100},
        {"id": 1003, "title": "Eyeshadow Palette Pro", "description": "12 highly pigmented matte and shimmer shades.",
         "image": "assets/draws/1003.jpg", "fee": 25, "draw_date": at(5, 15), "max_bid": 100},
        {"id": 1004, "title": "Skincare Glow Set", "description": "Cleanser, brightening serum and moisturizer for glowing skin.",
         "image": "assets/draws/1004.jpg", "fee": 40, "draw_date": at(12, 12), "max_bid": 100},
        {"id": 1005, "title": "Makeup Brush Set", "description": "12 soft synthetic brushes for face and eyes, with travel case.",
         "image": "assets/draws/1005.jpg", "fee": 15, "draw_date": at(1, 9), "max_bid": 100},
    ]


def _base() -> str:
    return os.environ.get("BACKEND_URL", "").rstrip("/")


async def _get_json(path: str, lang: str = "en"):
    """GET the backend. The user's language goes as ?lang=xx and Accept-Language."""
    headers = {"Accept-Language": lang, "Authorization": f"Bearer {os.environ.get('BOT_API_KEY', '')}"}
    try:
        async with http_client.client(_base(), TIMEOUT) as client:
            resp = await client.get(_base() + path, headers=headers, params={"lang": lang})
            resp.raise_for_status()
            return resp.json()
    except httpx.TimeoutException as e:
        raise ApiError("timeout") from e
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 401:
            log.error("Backend rejected the key: BOT_API_KEY must match in both .env files")
        raise ApiError("http", e.response.status_code) from e
    except (httpx.HTTPError, ValueError) as e:
        log.error("Backend unreachable at %s: %s", _base(), e)
        raise ApiError("network") from e


def _as_list(raw) -> list[dict]:
    if isinstance(raw, dict):
        raw = raw.get("draws")
    if not isinstance(raw, list):
        raise ApiError("format")
    return [r for r in raw if isinstance(r, dict)]


async def fetch_draws(lang: str = "en") -> list[dict]:
    """Open draws (what users can bid on), or raise ApiError.
    The backend returns title/description in `lang` (falling back to English)."""
    raw = await _mock() if not _base() else await _get_json("/draws/open", lang)
    return [d for d in (_normalize(r) for r in _as_list(raw)) if d]


async def fetch_past_draws(lang: str = "en") -> list[dict]:
    """Completed draws with winners, or raise ApiError."""
    raw = await _mock_past() if not _base() else await _get_json("/draws/past", lang)
    return [d for d in (_normalize_past(r) for r in _as_list(raw)) if d]

"""Cache + caption helpers for the photo-card views (all captions are translated)."""
import html
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from telegram.ext import ContextTypes

import http_client

from api import EAT
from i18n import t

BASE_DIR = Path(__file__).parent
PLACEHOLDER = BASE_DIR / "assets" / "placeholder.jpg"
BIDDABLE_VIEWS = ("new", "up")  # views whose items users can bid on

_AM_DAYS = ["ሰኞ", "ማክሰኞ", "ረቡዕ", "ሐሙስ", "አርብ", "ቅዳሜ", "እሑድ"]  # Monday first
_AM_MONTHS = ["ጃንዋሪ", "ፌብሩዋሪ", "ማርች", "ኤፕሪል", "ሜይ", "ጁን", "ጁላይ", "ኦገስት",
              "ሴፕቴምበር", "ኦክቶበር", "ኖቬምበር", "ዲሴምበር"]


# ---- cache (per chat, in memory) ----
def store(context: ContextTypes.DEFAULT_TYPE, key: str, items: list[dict]) -> None:
    context.chat_data.setdefault("views", {})[key] = items


def get(context: ContextTypes.DEFAULT_TYPE, key: str) -> list[dict]:
    return context.chat_data.get("views", {}).get(key) or []


def find(context: ContextTypes.DEFAULT_TYPE, draw_id: int) -> dict | None:
    """Find a biddable item by id (used by the bid flow)."""
    for key in BIDDABLE_VIEWS:
        for d in get(context, key):
            if d["id"] == draw_id:
                return d
    return None


# ---- formatting helpers ----
def is_open(draw: dict) -> bool:
    """Can people still bid? Bidding stops before the draw time (BID_CUTOFF_MINUTES on the backend)."""
    return draw.get("closes_at", draw["draw_date"]) > datetime.now(timezone.utc)


def countdown(dt: datetime, lang: str = "en") -> str:
    secs = max(0, int((dt - datetime.now(timezone.utc)).total_seconds()))
    d, rem = divmod(secs, 86400)
    h, rem = divmod(rem, 3600)
    parts = ([f"{d}{t('u_d', lang)}"] if d else []) + ([f"{h}{t('u_h', lang)}"] if d or h else []) \
        + [f"{rem // 60}{t('u_m', lang)}"]
    return " ".join(parts)


def fmt_dt(dt: datetime, lang: str = "en") -> str:
    """Standard 12-hour clock (not the Ethiopian 6-hour-offset clock)."""
    dt = dt.astimezone(EAT)
    hour, minute = dt.hour % 12 or 12, f"{dt.minute:02d}"
    if lang == "am":
        ampm = "ጥዋት" if dt.hour < 12 else "ከሰዓት"
        return f"{_AM_DAYS[dt.weekday()]}፣ {dt.day} {_AM_MONTHS[dt.month - 1]} {dt.year} · {hour}:{minute} {ampm} EAT"
    return f"{dt:%a, %d %b %Y} · {hour}:{minute} {'AM' if dt.hour < 12 else 'PM'} EAT"


def money(value) -> str:
    return f"{Decimal(str(value)):,.2f}"


_esc = html.escape


# ---- captions ----
def caption_full(draw: dict, lang: str = "en") -> str:
    """New Bids: the detailed card."""
    lines = [f"<b>{_esc(draw['title'])}</b>"]
    if draw["description"]:
        lines.append(_esc(draw["description"][:280]))
    lines += [
        "",
        t("c_id", lang, id=draw["id"]),
        t("c_date", lang, when=fmt_dt(draw["draw_date"], lang)),
        t("c_closes", lang, left=countdown(draw.get("closes_at", draw["draw_date"]), lang)) if is_open(draw) else t("c_closed", lang),
        t("c_fee", lang, fee=f"{draw['fee']:g}"),
        t("c_range", lang, max=money(draw["max_bid"])),
        "",
        t("c_nonref", lang),
    ]
    return "\n".join(lines)


def caption_mini(draw: dict, lang: str = "en") -> str:
    """Upcoming draws: the minimal card."""
    return (
        f"<b>{_esc(draw['title'])}</b> · <code>#{draw['id']}</code>\n"
        f"🗓 {fmt_dt(draw['draw_date'], lang)}\n"
        + (t("c_mini_fee", lang, fee=f"{draw['fee']:g}") if is_open(draw) else t("c_closed", lang))
    )


def caption_past(item: dict, lang: str = "en") -> str:
    """Past draws: winner card."""
    lines = [f"<b>{_esc(item['title'])}</b>"]
    if item["description"]:
        lines.append(_esc(item["description"][:200]))
    lines += [
        "",
        t("c_winner", lang, winner=_esc(item["winner"])),
        t("c_winbid", lang, bid=item["winning_bid"]),
        t("c_id", lang, id=item["id"]),
        t("c_announced", lang, when=fmt_dt(item["announced_at"], lang)),
    ]
    if item.get("bids_count") is not None:
        lines.append(t("c_total", lang, n=f"{item['bids_count']:,}"))
    return "\n".join(lines)


def _placed(bid: dict, lang: str) -> str:
    raw = bid.get("placed_at")
    try:
        try:  # from the backend: ISO 8601, e.g. 2026-11-28T15:00:00Z
            when = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        except ValueError:  # local file: UTC "YYYY-MM-DD HH:MM"
            when = datetime.strptime(raw, "%Y-%m-%d %H:%M")
        return fmt_dt(when if when.tzinfo else when.replace(tzinfo=timezone.utc), lang)
    except (TypeError, ValueError):
        return "—"


def _won_bid(item: dict, bid: dict) -> bool:
    past = item.get("past")
    if not past:
        return False
    return bid.get("won", past["winning_bid"] == bid["amount"])  # the backend says which bid won


def _bid_status(item: dict, lang: str) -> str:
    draw, past = item.get("draw"), item.get("past")
    if past:
        if item.get("won") or any(_won_bid(item, b) for b in item["bids"]):
            return t("c_won", lang)
        return t("c_done", lang, bid=past["winning_bid"])
    if draw:
        if is_open(draw):
            return t("c_active", lang, left=countdown(draw.get("closes_at", draw["draw_date"]), lang))
        return t("c_await", lang)
    return t("c_na", lang)


def caption_bid(item: dict, lang: str = "en") -> str:
    """My Bids: one card per item, listing all of the user's bids on it."""
    draw = item.get("draw")
    bids = sorted(item["bids"], key=lambda b: Decimal(str(b["amount"])))
    lines = [
        f"<b>{_esc(item['title'])}</b>",
        "",
        t("c_id", lang, id=item["id"]),
        t("c_yourbids", lang, count=len(bids)),
    ]
    for n, bid in enumerate(bids, 1):
        row = t("c_bid_row", lang, n=n, amount=bid["amount"], when=_placed(bid, lang))
        lines.append(row + (" 🏆" if _won_bid(item, bid) else ""))
    if draw:
        lines += ["", t("c_date_plain", lang, when=fmt_dt(draw["draw_date"], lang))]
    lines += ["", _bid_status(item, lang)]
    return "\n".join(lines)


# ---- pictures ----
def photo_sources(context: ContextTypes.DEFAULT_TYPE, item: dict) -> list[tuple[str, object]]:
    """Ordered (cache_key, source) options: cached file_id, real image, placeholder."""
    ids = context.bot_data.setdefault("file_ids", {})
    out = []
    image = item.get("image")
    if image:
        if image in ids:
            out.append((image, ids[image]))
        out.append((image, image if str(image).startswith("http") else BASE_DIR / image))
    if "__placeholder__" in ids:
        out.append(("__placeholder__", ids["__placeholder__"]))
    out.append(("__placeholder__", PLACEHOLDER))
    return out


def remember(context: ContextTypes.DEFAULT_TYPE, key: str, message) -> None:
    """Cache Telegram's file_id so the picture isn't uploaded again."""
    if message is not True and getattr(message, "photo", None):
        context.bot_data.setdefault("file_ids", {})[key] = message.photo[-1].file_id


async def resolve(source):
    """Telegram's servers can't open http://127.0.0.1/... (your own computer), so for photo
    URLs we download the picture and upload the bytes. The file_id is cached afterwards,
    so each picture is only downloaded once. File ids and local paths pass through."""
    if isinstance(source, str) and source.startswith(("http://", "https://")):
        async with http_client.client(source, 15) as client:
            resp = await client.get(source)
            resp.raise_for_status()
            return resp.content
    return source

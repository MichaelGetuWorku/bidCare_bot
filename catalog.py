"""Cache + caption helpers for the photo-card views."""
import html
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from telegram.ext import ContextTypes

from api import EAT

BASE_DIR = Path(__file__).parent
PLACEHOLDER = BASE_DIR / "assets" / "placeholder.jpg"
BIDDABLE_VIEWS = ("new", "up")  # views whose items users can bid on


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
    return draw["draw_date"] > datetime.now(timezone.utc)


def countdown(dt: datetime) -> str:
    secs = max(0, int((dt - datetime.now(timezone.utc)).total_seconds()))
    d, rem = divmod(secs, 86400)
    h, rem = divmod(rem, 3600)
    return " ".join(([f"{d}d"] if d else []) + ([f"{h}h"] if d or h else []) + [f"{rem // 60}m"])


def fmt_dt(dt: datetime) -> str:
    dt = dt.astimezone(EAT)
    return f"{dt:%a, %d %b %Y} · {dt.hour % 12 or 12}:{dt.minute:02d} {'AM' if dt.hour < 12 else 'PM'} EAT"


def money(value) -> str:
    return f"{Decimal(str(value)):,.2f}"


_esc = html.escape


# ---- captions ----
def caption_full(draw: dict) -> str:
    """New Bids: the detailed card."""
    lines = [f"<b>{_esc(draw['title'])}</b>"]
    if draw["description"]:
        lines.append(_esc(draw["description"][:280]))
    lines += [
        "",
        f"🆔 Item ID: <code>#{draw['id']}</code>",
        f"🗓 Draw date: <b>{fmt_dt(draw['draw_date'])}</b>",
        f"⏳ Closes in: {countdown(draw['draw_date'])}" if is_open(draw) else "🔒 Bidding closed",
        f"💰 Bid fee: {draw['fee']:g} ETB",
        f"🎯 Bid range: 0.01 – {money(draw['max_bid'])} ETB",
        "",
        "<i>ⓘ Bid fee is non-refundable.</i>",
    ]
    return "\n".join(lines)


def caption_mini(draw: dict) -> str:
    """Upcoming draws: the minimal card."""
    return (
        f"<b>{_esc(draw['title'])}</b> · <code>#{draw['id']}</code>\n"
        f"🗓 {fmt_dt(draw['draw_date'])}\n"
        + (f"💰 {draw['fee']:g} ETB fee · non-refundable" if is_open(draw) else "🔒 Bidding closed")
    )


def caption_past(item: dict) -> str:
    """Past draws: winner card."""
    lines = [f"<b>{_esc(item['title'])}</b>"]
    if item["description"]:
        lines.append(_esc(item["description"][:200]))
    lines += [
        "",
        f"🏆 <b>WINNER · {_esc(item['winner'])}</b>",
        f"🎯 Winning bid: <b>{item['winning_bid']} ETB</b>",
        f"🆔 Item ID: <code>#{item['id']}</code>",
        f"📢 Announced: {fmt_dt(item['announced_at'])}",
    ]
    if item.get("bids_count") is not None:
        lines.append(f"👥 Total bids: {item['bids_count']:,}")
    return "\n".join(lines)


def _placed(bid: dict) -> str:
    try:  # stored as UTC "YYYY-MM-DD HH:MM"
        return fmt_dt(datetime.strptime(bid["placed_at"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc))
    except (KeyError, TypeError, ValueError):
        return "—"


def _bid_status(item: dict) -> str:
    bid, draw, past = item["bid"], item.get("draw"), item.get("past")
    if past:
        if past["winning_bid"] == bid["amount"]:
            return "🏆 <b>You won!</b>"
        return f"✅ Draw completed · winning bid {past['winning_bid']} ETB"
    if draw:
        if is_open(draw):
            return f"⏳ <b>Active</b> · closes in {countdown(draw['draw_date'])}"
        return "🔒 Closed · awaiting results"
    return "ℹ️ Draw details unavailable"


def caption_bid(item: dict) -> str:
    """My Bids: the user's own bid."""
    bid, draw = item["bid"], item.get("draw")
    lines = [
        f"<b>{_esc(item['title'])}</b>",
        "",
        f"🆔 Item ID: <code>#{item['id']}</code>",
        f"💵 Your bid: <b>{bid['amount']} ETB</b>",
        f"🕒 Placed: {_placed(bid)}",
    ]
    if draw:
        lines.append(f"🗓 Draw date: {fmt_dt(draw['draw_date'])}")
    lines += ["", _bid_status(item)]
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

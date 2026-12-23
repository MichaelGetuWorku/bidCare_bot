"""Tiny JSON-file storage for users. Swap for a real database later."""
import json
import threading
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

DB_FILE = Path(__file__).parent / "data" / "users.json"
_lock = threading.Lock()


MAX_BIDS = 5  # bids one person may place on one item (the backend has its own setting)


def _load() -> dict:
    if not DB_FILE.exists():
        return {}
    try:
        return json.loads(DB_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _save(data: dict) -> None:
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    DB_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def get_user(telegram_id: int) -> dict | None:
    return _load().get(str(telegram_id))


def is_registered(telegram_id: int) -> bool:
    return get_user(telegram_id) is not None


def register_user(telegram_id: int, name: str, phone: str, username: str | None) -> None:
    with _lock:
        data = _load()
        data[str(telegram_id)] = {
            "name": name,
            "phone": phone,
            "username": username,
            "registered_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "balance": 0,
            "orders": [],
            "bids": [],
        }
        _save(data)


def get_bids(telegram_id: int) -> list:
    user = get_user(telegram_id)
    return user.get("bids", []) if user else []


def get_balance(telegram_id: int) -> Decimal:
    user = get_user(telegram_id)
    return Decimal(str(user.get("balance", 0))) if user else Decimal(0)


def add_balance(telegram_id: int, amount) -> Decimal:
    """Add funds (used by the demo top-up button). Returns the new balance."""
    with _lock:
        data = _load()
        user = data.get(str(telegram_id))
        if not user:
            return Decimal(0)
        new = Decimal(str(user.get("balance", 0))) + Decimal(str(amount))
        user["balance"] = f"{new:.2f}"
        _save(data)
        return new


def get_orders(telegram_id: int) -> list:
    user = get_user(telegram_id)
    return user.get("orders", []) if user else []


def add_bid(telegram_id: int, draw_id: int, draw_title: str, amount: str) -> bool:
    """Save a bid. `amount` is kept as a string like "1.11" to avoid float errors."""
    with _lock:
        data = _load()
        user = data.get(str(telegram_id))
        if not user:
            return False
        user.setdefault("bids", []).append({
            "draw_id": draw_id,
            "draw": draw_title,
            "amount": amount,
            "placed_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
        })
        _save(data)
        return True


def has_bid(telegram_id: int, draw_id: int, amount: str) -> bool:
    return any(
        b.get("draw_id") == draw_id and b.get("amount") == amount
        for b in get_bids(telegram_id)
    )


def place_bids(telegram_id: int, draw_id: int, draw_title: str, amounts: list, fee) -> str:
    """Charge one fee per bid and save all the bids in one step, or nothing.

    Returns "ok", "too_many", "duplicate", "low_balance" or "no_user".
    """
    with _lock:
        data = _load()
        user = data.get(str(telegram_id))
        if not user:
            return "no_user"
        taken = [Decimal(b["amount"]) for b in user.get("bids", []) if b.get("draw_id") == draw_id]
        new = [Decimal(a) for a in amounts]
        if len(taken) + len(new) > MAX_BIDS:
            return "too_many"
        if len(set(taken + new)) != len(taken) + len(new):
            return "duplicate"
        balance, fee = Decimal(str(user.get("balance", 0))), Decimal(str(fee))
        if balance < fee * len(new):
            return "low_balance"
        user["balance"] = f"{balance - fee * len(new):.2f}"
        for amount in amounts:
            user.setdefault("bids", []).append({
                "draw_id": draw_id,
                "draw": draw_title,
                "amount": amount,
                "fee": f"{fee:.2f}",
                "placed_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
            })
        _save(data)
        return "ok"


# ---- language preference (kept separately so it works before registration) ----
def has_lang(telegram_id: int) -> bool:
    return "lang" in _load().get("_prefs", {}).get(str(telegram_id), {})


def get_lang(telegram_id: int) -> str:
    return _load().get("_prefs", {}).get(str(telegram_id), {}).get("lang", "en")


def set_lang(telegram_id: int, lang: str) -> None:
    with _lock:
        data = _load()
        data.setdefault("_prefs", {}).setdefault(str(telegram_id), {})["lang"] = lang
        _save(data)

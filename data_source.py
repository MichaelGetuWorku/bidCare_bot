"""Where the bot's money and bid data lives.

With BACKEND_URL set, everything goes to the Django backend (the single source of truth).
Without it, the bot falls back to its local file (storage.py), which is handy for quick demos.
Handlers call these functions and never care which one is active.
"""
import logging
from decimal import Decimal

import backend_client as bc
import storage

log = logging.getLogger("bidcare.data")


class ServiceUnavailable(Exception):
    """The backend can't be used right now (down, wrong key, unexpected error)."""


def _unavailable(e: bc.BackendError) -> ServiceUnavailable:
    log.error("Backend call failed: %s", e)
    return ServiceUnavailable(str(e))


async def get_profile(uid: int) -> dict | None:
    """{name, phone, username, registered_at, balance (Decimal), bids_count} or None if unknown."""
    if bc.enabled():
        try:
            c = await bc.get_customer(uid)
        except bc.BackendError as e:
            if e.code == "CUSTOMER_NOT_FOUND":
                return None
            raise _unavailable(e)
        return {"name": c["name"], "phone": c["phone"], "username": c["username"],
                "registered_at": c["created_at"][:10], "balance": Decimal(c["balance"]), "bids_count": c["bids_count"]}
    user = storage.get_user(uid)
    if not user:
        return None
    return {"name": user["name"], "phone": user["phone"], "username": user.get("username"),
            "registered_at": user["registered_at"], "balance": storage.get_balance(uid),
            "bids_count": len(user.get("bids", []))}


async def get_balance(uid: int) -> Decimal:
    if bc.enabled():
        try:
            return Decimal(await bc.get_balance(uid))
        except bc.BackendError as e:
            raise _unavailable(e)
    return storage.get_balance(uid)


async def get_bid_slots(uid: int, draw_id: int) -> dict:
    """{"amounts": what the user already paid for on this item, "max": the limit, "remaining": how many more}."""
    if bc.enabled():
        try:
            return await bc.bid_slots(uid, draw_id)
        except bc.BackendError as e:
            raise _unavailable(e)
    amounts = sorted((b["amount"] for b in storage.get_bids(uid) if b.get("draw_id") == draw_id), key=Decimal)
    return {"amounts": amounts, "max": storage.MAX_BIDS, "remaining": max(0, storage.MAX_BIDS - len(amounts))}


# backend error code -> result word used by the bid flow
_BID_ERRORS = {"TOO_MANY_BIDS": "too_many", "DUPLICATE_AMOUNT": "duplicate", "INSUFFICIENT_FUNDS": "low_balance",
               "DRAW_CLOSED": "closed", "DRAW_NOT_FOUND": "closed", "CUSTOMER_BLOCKED": "blocked",
               "INVALID_AMOUNT": "wrong", "CUSTOMER_NOT_FOUND": "wrong"}


async def place_bids(uid: int, draw: dict, amounts: list[str]) -> tuple[str, dict]:
    """Charge one fee per bid and save them all, or nothing. Returns (result, info):
    ok (info.balance = new balance) | too_many | duplicate | low_balance | closed | blocked | wrong."""
    if bc.enabled():
        try:
            data = await bc.place_bids(uid, draw["id"], amounts)
        except bc.BackendError as e:
            if e.code in _BID_ERRORS:
                return _BID_ERRORS[e.code], e.data
            raise _unavailable(e)
        return "ok", {"balance": Decimal(data["balance"])}
    result = storage.place_bids(uid, draw["id"], draw["title"], amounts, draw["fee"])
    if result == "ok":
        return "ok", {"balance": storage.get_balance(uid)}
    return result if result in ("too_many", "duplicate", "low_balance") else "wrong", {}


async def get_bid_history(uid: int) -> list[dict]:
    """[{"draw": title, "amount": "5.00"}], newest first (profile > auction history)."""
    if bc.enabled():
        try:
            return [{"draw": b["title"], "amount": b["amount"]} for b in await bc.my_bids(uid)]
        except bc.BackendError as e:
            raise _unavailable(e)
    return list(reversed(storage.get_bids(uid)))


async def add_demo_funds(uid: int, amount: int = 500) -> bool:
    """Test money for demos. False when the backend has demo deposits turned off."""
    if bc.enabled():
        try:
            await bc.demo_deposit(uid, str(amount))
        except bc.BackendError as e:
            if e.code == "DEMO_DEPOSITS_DISABLED":
                return False
            raise _unavailable(e)
        return True
    storage.add_balance(uid, amount)
    return True


async def get_orders(uid: int, lang: str = "en") -> list[dict]:
    """What the user won: [{"item", "status": pending|paid|cancelled, "amount"}], newest first."""
    if bc.enabled():
        try:
            return [{"item": o["title"], "status": o["status"], "amount": o["amount_due"]}
                    for o in await bc.my_orders(uid, lang)]
        except bc.BackendError as e:
            raise _unavailable(e)
    return [{"item": o["item"], "status": o["status"], "amount": ""} for o in storage.get_orders(uid)]

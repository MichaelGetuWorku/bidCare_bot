import asyncio
import logging
from datetime import datetime, timezone

from telegram import Update
from telegram.ext import ContextTypes

import api
import backend_client
import browse
import catalog
import storage
from i18n import lang_of, t

log = logging.getLogger("bidcare.my_bids")


def _when(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


async def _fetch_backend(uid: int, lang: str) -> list:
    """The backend already knows each bid's draw, picture and result."""
    try:
        rows = await backend_client.my_bids(uid, lang)
    except backend_client.BackendError as e:
        log.error("Could not load bids from the backend: %s", e)
        raise api.ApiError("network") from e
    items = []
    for b in rows:  # newest first (the backend sorts)
        items.append({
            "bid": {"amount": b["amount"], "placed_at": b["placed_at"]},
            "id": b["draw_id"], "title": b["title"], "image": b["image"],
            "draw": {"draw_date": _when(b["draw_date"])},
            "past": {"winning_bid": b["winning_bid"]} if b["status"] == "announced" else None,
            "won": b["won"],
        })
    return items


async def _fetch_local(uid: int, lang: str) -> list:
    """Local-file mode: join the saved bids with the draws list."""
    bids = storage.get_bids(uid)
    if not bids:
        return []
    try:
        open_draws, past_draws = await asyncio.gather(api.fetch_draws(lang), api.fetch_past_draws(lang))
    except api.ApiError as e:  # still show the bids, just without pictures/dates
        log.warning("Item details unavailable: %s", e)
        open_draws, past_draws = [], []
    open_by = {d["id"]: d for d in open_draws}
    past_by = {d["id"]: d for d in past_draws}
    items = []
    for bid in reversed(bids):
        draw, past = open_by.get(bid.get("draw_id")), past_by.get(bid.get("draw_id"))
        source = draw or past
        items.append({
            "bid": bid, "id": bid.get("draw_id"),
            "title": source["title"] if source else bid.get("draw", "Item"),
            "draw": draw, "past": past, "image": source.get("image") if source else None,
        })
    return items


async def _fetch(update, context) -> list:
    uid, lang = update.effective_user.id, lang_of(update)
    if backend_client.enabled():
        return await _fetch_backend(uid, lang)
    return await _fetch_local(uid, lang)


browse.register(browse.View(
    key="mine", header="hdr_mine", loading="ld_mine", empty="em_mine",
    fetch=_fetch, caption=catalog.caption_bid, extras=lambda item, lang: [],
    retry_on_empty=False,
    empty_args=lambda lang: {"button": t("btn_new_bids", lang)},
))


async def my_bids(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await browse.open_view(update, context, "mine")

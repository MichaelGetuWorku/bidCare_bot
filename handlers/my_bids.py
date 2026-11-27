import asyncio
import logging

from telegram import Update
from telegram.ext import ContextTypes

import api
import browse
import catalog
import storage

log = logging.getLogger("bidcare.my_bids")


async def _fetch(update, context) -> list:
    """The user's bids (newest first), joined with item details from the API."""
    bids = storage.get_bids(update.effective_user.id)
    if not bids:
        return []
    try:
        open_draws, past_draws = await asyncio.gather(api.fetch_draws(), api.fetch_past_draws())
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
            "bid": bid, "id": bid.get("draw_id"), "title": source["title"] if source else bid.get("draw", "Item"),
            "draw": draw, "past": past, "image": source.get("image") if source else None,
        })
    return items


browse.register(browse.View(
    key="mine", header="🎯 My bids", loading="Loading your bids",
    fetch=_fetch, caption=catalog.caption_bid, extras=lambda item: [],
    empty="🎯 You haven't placed any bids yet.\nTap “🆕 New Bids Available” to place your first one.",
    retry_on_empty=False,
))


async def my_bids(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await browse.open_view(update, context, "mine")

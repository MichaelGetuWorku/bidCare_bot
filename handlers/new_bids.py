from telegram import Update
from telegram.ext import ContextTypes

import api
import browse
import catalog
import keyboards as kb


async def _fetch(update, context) -> list:
    return await api.fetch_draws()


def _extras(item: dict) -> list:
    return [kb.bid_row(item["id"], "new")] if catalog.is_open(item) else []


browse.register(browse.View(
    key="new", header="🆕 New bids", loading="Fetching available bids",
    fetch=_fetch, caption=catalog.caption_full, extras=_extras,
    empty="😕 No bids are available right now. Check back soon!",
))


async def new_bids(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await browse.open_view(update, context, "new")

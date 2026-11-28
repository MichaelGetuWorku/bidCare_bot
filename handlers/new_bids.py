from telegram import Update
from telegram.ext import ContextTypes

import api
import browse
import catalog
import keyboards as kb
from i18n import lang_of


async def _fetch(update, context) -> list:
    return await api.fetch_draws(lang_of(update))


def _extras(item: dict, lang: str) -> list:
    return [kb.bid_row(item["id"], "new", lang)] if catalog.is_open(item) else []


browse.register(browse.View(
    key="new", header="hdr_new", loading="ld_new", empty="em_new",
    fetch=_fetch, caption=catalog.caption_full, extras=_extras,
))


async def new_bids(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await browse.open_view(update, context, "new")

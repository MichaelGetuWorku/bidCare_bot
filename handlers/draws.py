"""Draws: a menu with Past draws (winners) and Upcoming draws (bid from here too)."""
from telegram import Update
from telegram.ext import ContextTypes

import api
import browse
import catalog
import cleanup
import keyboards as kb
import storage
from i18n import lang_of, t


async def _past(update, context) -> list:
    draws = await api.fetch_past_draws(lang_of(update))
    return sorted(draws, key=lambda d: d["announced_at"], reverse=True)  # newest first


async def _upcoming(update, context) -> list:
    draws = await api.fetch_draws(lang_of(update))
    return sorted(draws, key=lambda d: d["draw_date"])  # soonest first


def _upcoming_extras(item: dict, lang: str) -> list:
    rows = [kb.bid_row(item["id"], "up", lang)] if catalog.is_open(item) else []
    return rows + [kb.back_to_draws_row(lang)]


browse.register(browse.View(
    key="past", header="hdr_past", loading="ld_past", empty="em_past",
    fetch=_past, caption=catalog.caption_past, extras=lambda item, lang: [kb.back_to_draws_row(lang)],
))
browse.register(browse.View(
    key="up", header="hdr_up", loading="ld_up", empty="em_up",
    fetch=_upcoming, caption=catalog.caption_mini, extras=_upcoming_extras,
))


async def _menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang = lang_of(update)
    await cleanup.send(update, context, t("draws_ask", lang), title=t("btn_draws", lang),
                       reply_markup=kb.draws_inline(lang))


async def draws_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not storage.is_registered(update.effective_user.id):
        await cleanup.send(update, context, t("need_register", lang_of(update)))
        return
    await _menu(update, context)


async def show_past(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.callback_query.answer()
    await browse.show(update, context, "past")


async def show_upcoming(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.callback_query.answer()
    await browse.show(update, context, "up")


async def draws_back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.callback_query.answer()
    await _menu(update, context)

"""Draws: a menu with Past draws (winners) and Upcoming draws (bid from here too)."""
import api
import browse
import catalog
import cleanup
import keyboards as kb
import storage
from telegram import Update
from telegram.ext import ContextTypes


async def _past(update, context) -> list:
    draws = await api.fetch_past_draws()
    return sorted(draws, key=lambda d: d["announced_at"], reverse=True)  # newest first


async def _upcoming(update, context) -> list:
    draws = await api.fetch_draws()
    return sorted(draws, key=lambda d: d["draw_date"])  # soonest first


def _upcoming_extras(item: dict) -> list:
    rows = [kb.bid_row(item["id"], "up")] if catalog.is_open(item) else []
    return rows + [kb.back_to_draws_row()]


browse.register(browse.View(
    key="past", header="📜 Past draws", loading="Loading past draws",
    fetch=_past, caption=catalog.caption_past, extras=lambda item: [kb.back_to_draws_row()],
    empty="No completed draws yet.",
))
browse.register(browse.View(
    key="up", header="⏳ Upcoming draws", loading="Loading upcoming draws",
    fetch=_upcoming, caption=catalog.caption_mini, extras=_upcoming_extras,
    empty="😕 No upcoming draws right now. Check back soon!",
))


async def _menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await cleanup.send(update, context, "Which draws would you like to see?",
                       title="🏆 Draws", reply_markup=kb.draws_inline())


async def draws_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not storage.is_registered(update.effective_user.id):
        await cleanup.send(update, context, "Please register first.", reply_markup=kb.main_menu(False))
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

"""Generic paginated photo-card browser.

New Bids, My Bids, Past draws and Upcoming draws are all "views": each one says
how to fetch its items and how to draw a card. This module does the rest:
loading screen, cards, Prev/Next paging, refresh and error handling.
"""
import logging
from dataclasses import dataclass
from typing import Awaitable, Callable

from telegram import InputMediaPhoto, Update
from telegram.constants import ParseMode
from telegram.error import BadRequest, TelegramError
from telegram.ext import ContextTypes

import api
import catalog
import cleanup
import keyboards as kb
import storage
from loading import Loading

log = logging.getLogger("bidcare.browse")
Ctx = ContextTypes.DEFAULT_TYPE


@dataclass
class View:
    key: str                                              # short id used in callback data
    header: str                                           # small title message (carries the menu)
    loading: str                                          # text shown while fetching
    fetch: Callable[[Update, Ctx], Awaitable[list]]       # returns the items
    caption: Callable[[dict], str]                        # HTML caption for one item
    extras: Callable[[dict], list]                        # extra button rows for one item
    empty: str                                            # shown when there are no items
    retry_on_empty: bool = True


VIEWS: dict[str, View] = {}


def register(view: View) -> None:
    VIEWS[view.key] = view


async def open_view(update: Update, context: Ctx, key: str) -> None:
    """Entry point for menu buttons: registered users only."""
    if not storage.is_registered(update.effective_user.id):
        await cleanup.send(update, context, "Please register first.", reply_markup=kb.main_menu(False))
        return
    await show(update, context, key)


async def show(update: Update, context: Ctx, key: str, page: int = 0) -> None:
    view = VIEWS[key]
    await cleanup.clear(update, context)
    await cleanup.menu_header(update, context, view.header, registered=True)  # keeps the menu visible
    try:
        async with Loading(update, context, view.loading):
            items = await view.fetch(update, context)
    except api.ApiError as e:
        await cleanup.add(update, context, f"⚠️ {e}\nPlease try again.", reply_markup=kb.retry_inline(key))
        return
    except Exception:
        log.exception("Unexpected error while loading view %s", key)
        await cleanup.add(update, context, "⚠️ Something went wrong on our side. Please try again.",
                          reply_markup=kb.retry_inline(key))
        return

    if not items:
        await cleanup.add(update, context, view.empty,
                          reply_markup=kb.retry_inline(key) if view.retry_on_empty else None)
        return
    catalog.store(context, key, items)
    await _send_card(update, context, view, min(page, len(items) - 1))


def _card(context: Ctx, view: View, page: int):
    items = catalog.get(context, view.key)
    item = items[page]
    return item, view.caption(item), kb.pager(view.key, page, len(items), view.extras(item))


async def _send_card(update: Update, context: Ctx, view: View, page: int) -> None:
    item, text, markup = _card(context, view, page)
    chat = update.effective_chat
    for key, source in catalog.photo_sources(context, item):
        try:
            msg = await chat.send_photo(photo=source, caption=text, parse_mode=ParseMode.HTML, reply_markup=markup)
        except TelegramError as e:
            log.warning("Photo %s failed (%s), trying next option", key, e)
            continue
        catalog.remember(context, key, msg)
        cleanup.track(context, msg.message_id)
        return
    msg = await chat.send_message(text, parse_mode=ParseMode.HTML, reply_markup=markup)  # no picture worked
    cleanup.track(context, msg.message_id)


async def change_page(update: Update, context: Ctx) -> None:
    query = update.callback_query
    try:
        _, key, raw = query.data.split(":", 2)
        view, page = VIEWS[key], int(raw)
    except (ValueError, KeyError):
        await query.answer("⚠️ That page isn't valid.", show_alert=True)
        return

    items = catalog.get(context, key)
    if not items:  # bot restarted or list expired
        await query.answer("This list has expired. Reloading…")
        try:
            await query.message.delete()
        except TelegramError:
            pass
        await show(update, context, key)
        return

    total = len(items)
    if page < 0:
        await query.answer("⛔ You're already on the first item.")
        return
    if page >= total:
        await query.answer(f"⛔ That's the last item. There are only {total}.")
        return

    item, text, markup = _card(context, view, page)
    for pkey, source in catalog.photo_sources(context, item):
        try:
            edited = await query.edit_message_media(
                InputMediaPhoto(media=source, caption=text, parse_mode=ParseMode.HTML), reply_markup=markup)
        except BadRequest as e:
            if "not modified" in str(e).lower():
                await query.answer()
                return
            log.warning("Photo %s failed (%s), trying next option", pkey, e)
            continue
        except TelegramError as e:
            log.warning("Edit failed (%s)", e)
            continue
        catalog.remember(context, pkey, edited)
        await query.answer()
        return

    # The card couldn't be edited (e.g. it was a text card): replace it.
    await query.answer()
    try:
        await query.message.delete()
    except TelegramError:
        pass
    await _send_card(update, context, view, page)


async def noop(update: Update, context: Ctx) -> None:
    await update.callback_query.answer()  # the page counter button does nothing


async def refresh(update: Update, context: Ctx) -> None:
    query = update.callback_query
    key = query.data[len(kb.CB_RF):]
    if key not in VIEWS:
        await query.answer("⚠️ Unknown list.", show_alert=True)
        return
    await query.answer("Loading…")
    await show(update, context, key)

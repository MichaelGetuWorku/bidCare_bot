"""Generic paginated photo-card browser.

New Bids, My Bids, Past draws and Upcoming draws are all "views": each one says
how to fetch its items and how to draw a card. This module does the rest:
loading screen, cards, Prev/Next paging, refresh and error handling.
Headers, loading text and empty text are translation KEYS (see i18n.py).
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
from i18n import lang_of, t
from loading import Loading

log = logging.getLogger("bidcare.browse")
Ctx = ContextTypes.DEFAULT_TYPE


@dataclass
class View:
    key: str                                              # short id used in callback data
    header: str                                           # i18n key: small title message (carries the menu)
    loading: str                                          # i18n key: text shown while fetching
    fetch: Callable[[Update, Ctx], Awaitable[list]]       # returns the items
    caption: Callable[[dict, str], str]                   # (item, lang) -> HTML caption
    extras: Callable[[dict, str], list]                   # (item, lang) -> extra button rows
    empty: str                                            # i18n key: shown when there are no items
    retry_on_empty: bool = True
    empty_args: Callable[[str], dict] | None = None       # lang -> values for the empty text


VIEWS: dict[str, View] = {}


def register(view: View) -> None:
    VIEWS[view.key] = view


def _api_message(e: api.ApiError, lang: str) -> str:
    return t(f"api_{e.code}", lang, status=e.status or "")


async def open_view(update: Update, context: Ctx, key: str) -> None:
    """Entry point for menu buttons: registered users only."""
    if not storage.is_registered(update.effective_user.id):
        await cleanup.send(update, context, t("need_register", lang_of(update)))
        return
    await show(update, context, key)


async def show(update: Update, context: Ctx, key: str, page: int = 0) -> None:
    view, lang = VIEWS[key], lang_of(update)
    await cleanup.clear(update, context)
    await cleanup.menu_header(update, context, t(view.header, lang), registered=True)  # keeps the menu visible
    try:
        async with Loading(update, context, t(view.loading, lang)):
            items = await view.fetch(update, context)
    except api.ApiError as e:
        await cleanup.add(update, context, t("err_wrap", lang, error=_api_message(e, lang)),
                          reply_markup=kb.retry_inline(key, lang))
        return
    except Exception:
        log.exception("Unexpected error while loading view %s", key)
        await cleanup.add(update, context, t("err_generic", lang), reply_markup=kb.retry_inline(key, lang))
        return

    if not items:
        args = view.empty_args(lang) if view.empty_args else {}
        await cleanup.add(update, context, t(view.empty, lang, **args),
                          reply_markup=kb.retry_inline(key, lang) if view.retry_on_empty else None)
        return
    catalog.store(context, key, items)
    await _send_card(update, context, view, min(page, len(items) - 1))


def _card(context: Ctx, view: View, page: int, lang: str):
    items = catalog.get(context, view.key)
    item = items[page]
    return item, view.caption(item, lang), kb.pager(view.key, page, len(items), view.extras(item, lang), lang)


async def _send_card(update: Update, context: Ctx, view: View, page: int) -> None:
    item, text, markup = _card(context, view, page, lang_of(update))
    chat = update.effective_chat
    for key, source in catalog.photo_sources(context, item):
        try:
            photo = await catalog.resolve(source)
            msg = await chat.send_photo(photo=photo, caption=text, parse_mode=ParseMode.HTML, reply_markup=markup)
        except Exception as e:  # download or Telegram problem: try the next picture option
            log.warning("Photo %s failed (%s: %s), trying next option", key, type(e).__name__, e)
            continue
        catalog.remember(context, key, msg)
        cleanup.track(context, msg.message_id)
        return
    msg = await chat.send_message(text, parse_mode=ParseMode.HTML, reply_markup=markup)  # no picture worked
    cleanup.track(context, msg.message_id)


async def change_page(update: Update, context: Ctx) -> None:
    query, lang = update.callback_query, lang_of(update)
    try:
        _, key, raw = query.data.split(":", 2)
        view, page = VIEWS[key], int(raw)
    except (ValueError, KeyError):
        await query.answer(t("tst_invalid", lang), show_alert=True)
        return

    items = catalog.get(context, key)
    if not items:  # bot restarted or list expired
        await query.answer(t("tst_expired", lang))
        try:
            await query.message.delete()
        except TelegramError:
            pass
        await show(update, context, key)
        return

    total = len(items)
    if page < 0:
        await query.answer(t("tst_first", lang))
        return
    if page >= total:
        await query.answer(t("tst_last", lang, total=total))
        return

    item, text, markup = _card(context, view, page, lang)
    for pkey, source in catalog.photo_sources(context, item):
        try:
            media = await catalog.resolve(source)
            edited = await query.edit_message_media(
                InputMediaPhoto(media=media, caption=text, parse_mode=ParseMode.HTML), reply_markup=markup)
        except BadRequest as e:
            if "not modified" in str(e).lower():
                await query.answer()
                return
            log.warning("Photo %s failed (%s), trying next option", pkey, e)
            continue
        except Exception as e:  # download or Telegram problem
            log.warning("Edit/photo %s failed (%s: %s)", pkey, type(e).__name__, e)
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
    query, lang = update.callback_query, lang_of(update)
    key = query.data[len(kb.CB_RF):]
    if key not in VIEWS:
        await query.answer(t("tst_unknown", lang), show_alert=True)
        return
    await query.answer(t("tst_loading", lang))
    await show(update, context, key)

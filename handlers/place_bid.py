"""Bid flow: tap “Place a bid” under an item, then type an amount.

Money and bids live in the backend (see data_source.py): the fee check, the charge and the
one-bid-per-item rule are enforced there, in one database transaction.
"""
import html
import re
import warnings
from decimal import Decimal

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import (
    CallbackQueryHandler, CommandHandler, ContextTypes, ConversationHandler,
    MessageHandler, filters,
)
from telegram.warnings import PTBUserWarning

import browse
import catalog
import cleanup
import data_source
import i18n
import keyboards as kb
import storage  # local registration mirror
from data_source import ServiceUnavailable
from handlers.draws import draws_menu
from handlers.how_it_works import how_it_works
from handlers.language import language_menu
from handlers.my_bids import my_bids
from handlers.new_bids import new_bids
from handlers.profile import profile
from handlers.start import start
from i18n import lang_of, t
from validation import MIN_BID, parse_bid

# Button-based conversations trigger a harmless library notice; hide it.
warnings.filterwarnings("ignore", message="If 'per_message=False'", category=PTBUserWarning)

AMOUNT = 0
HTML = ParseMode.HTML


def _money(value) -> str:
    return f"{Decimal(str(value)):,.2f}"


async def _ask(update, context, draw: dict, error: str | None = None, balance: Decimal | None = None) -> int:
    lang = lang_of(update)
    if error:
        text = t("bid_try", lang, error=error)
    else:
        if balance is None:
            balance = await data_source.get_balance(update.effective_user.id)
        text = t("bid_prompt", lang, title=html.escape(draw["title"]), id=draw["id"], min=MIN_BID,
                 max=_money(draw["max_bid"]), fee=f"{draw['fee']:g}", balance=_money(balance))
    await cleanup.send(update, context, text, title=t("hdr_bid", lang), parse_mode=HTML,
                       reply_markup=kb.cancel_inline(lang))
    return AMOUNT


async def _low_balance(update, context, draw: dict, balance: Decimal, view: str) -> None:
    lang, fee = lang_of(update), Decimal(str(draw["fee"]))
    await cleanup.send(
        update, context,
        t("bid_low", lang, title=html.escape(draw["title"]), fee=f"{draw['fee']:g}",
          balance=_money(balance), need=_money(fee - balance)),
        title=t("hdr_bid", lang), parse_mode=HTML, reply_markup=kb.low_balance_inline(view, lang),
    )


async def _already_bid(update, context, draw: dict, bid: dict | None, view: str) -> None:
    lang, title = lang_of(update), html.escape(draw["title"])
    text = t("bid_already", lang, title=title, amount=bid["amount"]) if bid else t("bid_already_na", lang, title=title)
    await cleanup.send(update, context, text, title=t("hdr_bid", lang), parse_mode=HTML,
                       reply_markup=kb.already_bid_inline(view, lang))


async def _unavailable(update, context, view: str) -> None:
    lang = lang_of(update)
    await cleanup.send(update, context, t("err_service", lang), title=t("hdr_bid", lang),
                       reply_markup=kb.retry_inline(view, lang))


def _forget(context) -> None:
    context.user_data.pop("bid_draw", None)
    context.user_data.pop("bid_view", None)


async def begin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query, lang, uid = update.callback_query, lang_of(update), update.effective_user.id
    if not storage.is_registered(uid):
        await query.answer(t("need_register", lang), show_alert=True)
        return ConversationHandler.END

    parts = query.data.split(":")  # bid:<id>[:<view>]
    draw = catalog.find(context, int(parts[1]))
    view = parts[2] if len(parts) > 2 and parts[2] in browse.VIEWS else "new"
    if not draw:
        await query.answer(t("al_expired", lang), show_alert=True)
        return ConversationHandler.END
    if not catalog.is_open(draw):
        await query.answer(t("al_closed", lang), show_alert=True)
        return ConversationHandler.END
    await query.answer()

    try:
        existing = await data_source.get_user_bid(uid, draw["id"], lang)
        if existing:  # one bid per item
            await _already_bid(update, context, draw, existing, view)
            return ConversationHandler.END
        balance = await data_source.get_balance(uid)
    except ServiceUnavailable:
        await _unavailable(update, context, view)
        return ConversationHandler.END

    if balance < Decimal(str(draw["fee"])):
        await _low_balance(update, context, draw, balance, view)
        return ConversationHandler.END

    context.user_data["bid_draw"] = draw["id"]
    context.user_data["bid_view"] = view
    return await _ask(update, context, draw, balance=balance)


async def got_amount(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    uid, lang = update.effective_user.id, lang_of(update)
    draw = catalog.find(context, context.user_data.get("bid_draw", -1))
    if not draw:
        _forget(context)
        await cleanup.send(update, context, t("al_expired", lang))
        return ConversationHandler.END

    amount, error = parse_bid(update.message.text, draw["max_bid"])
    if error:
        code, params = error
        return await _ask(update, context, draw, t(f"err_{code}", lang, **params))

    view = context.user_data.get("bid_view", "new")
    try:
        result, info = await data_source.place_bid(uid, draw, amount)
        if result == "already_bid":  # e.g. a double tap or a second device
            _forget(context)
            await _already_bid(update, context, draw, await data_source.get_user_bid(uid, draw["id"], lang), view)
            return ConversationHandler.END
        if result == "low_balance":
            _forget(context)
            balance = Decimal(info["balance"]) if info.get("balance") is not None else await data_source.get_balance(uid)
            await _low_balance(update, context, draw, balance, view)
            return ConversationHandler.END
    except ServiceUnavailable:
        _forget(context)
        await _unavailable(update, context, view)
        return ConversationHandler.END

    _forget(context)
    if result == "closed":
        await cleanup.send(update, context, t("al_closed", lang), title=t("hdr_bid", lang),
                           reply_markup=kb.retry_inline(view, lang))
        return ConversationHandler.END
    if result == "blocked":
        await cleanup.send(update, context, t("reg_blocked", lang))
        return ConversationHandler.END
    if result != "ok":
        await cleanup.send(update, context, t("bid_wrong", lang))
        return ConversationHandler.END

    await cleanup.send(update, context, t("bid_ok", lang, amount=amount, title=draw["title"], id=draw["id"],
                                           fee=f"{draw['fee']:g}", balance=_money(info["balance"])))
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancel the bid and go back to the list the user came from, on the same item."""
    view = context.user_data.get("bid_view", "new")
    draw_id = context.user_data.get("bid_draw")
    _forget(context)
    if update.callback_query:
        await update.callback_query.answer()
    items = catalog.get(context, view)
    page = next((i for i, d in enumerate(items) if d["id"] == draw_id), 0)
    await browse.show(update, context, view, page)
    return ConversationHandler.END


async def menu_switch(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """User tapped a menu button mid-bid: leave the bid and open that page."""
    _forget(context)
    pages = {"btn_profile": profile, "btn_my_bids": my_bids, "btn_new_bids": new_bids,
             "btn_draws": draws_menu, "btn_how": how_it_works, "btn_language": language_menu}
    await pages[i18n.key_for(update.message.text)](update, context)
    return ConversationHandler.END


async def restart(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    _forget(context)
    await start(update, context)
    return ConversationHandler.END


def get_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[CallbackQueryHandler(begin, pattern=rf"^{re.escape(kb.CB_BID_PREFIX)}\d+(:[a-z]+)?$")],
        states={
            AMOUNT: [
                MessageHandler(filters.Regex(i18n.menu_pattern()), menu_switch),
                MessageHandler(filters.TEXT & ~filters.COMMAND, got_amount),
            ],
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            CommandHandler("start", restart),
            CallbackQueryHandler(cancel, pattern=f"^{kb.CB_BID_CANCEL}$"),
        ],
        allow_reentry=True,  # tapping another item's button restarts the flow
    )

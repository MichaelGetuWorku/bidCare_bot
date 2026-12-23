"""Bid flow: tap “Place a bid” under an item, type amounts, review the list, then pay.

Up to 5 bids per item, each a different amount and each charged the bid fee. Typed amounts are only a list in
memory until the person taps Pay; then the backend charges and saves all of them in one database transaction
(see data_source.py), which also enforces the limit.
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
from handlers.offers import offers
from handlers.profile import profile
from handlers.start import start
from i18n import lang_of, t
from validation import MIN_BID, parse_bid

# Button-based conversations trigger a harmless library notice; hide it.
warnings.filterwarnings("ignore", message="If 'per_message=False'", category=PTBUserWarning)

AMOUNT, CART = 0, 1
HTML = ParseMode.HTML
_KEYS = ("bid_draw", "bid_view", "bid_cart", "bid_paid", "bid_max", "bid_balance")


def _money(value) -> str:
    return f"{Decimal(str(value)):,.2f}"


def _forget(context) -> None:
    for key in _KEYS:
        context.user_data.pop(key, None)


def _left(context) -> int:
    """How many more bids fit: the limit minus those paid for and those in the list."""
    data = context.user_data
    return max(0, data["bid_max"] - len(data["bid_paid"]) - len(data["bid_cart"]))


def _mine(context, lang: str) -> str:
    paid = context.user_data["bid_paid"]
    return t("bid_mine", lang, amounts=", ".join(paid)) if paid else ""


def _draw(context) -> dict | None:
    if "bid_cart" not in context.user_data:
        return None
    return catalog.find(context, context.user_data.get("bid_draw", -1))


async def _ask(update, context, draw: dict, error: str | None = None) -> int:
    lang = lang_of(update)
    if error:
        text = t("bid_try", lang, error=error)
    else:
        text = t("bid_prompt", lang, title=html.escape(draw["title"]), id=draw["id"], min=MIN_BID,
                 max=_money(draw["max_bid"]), fee=f"{draw['fee']:g}", left=_left(context),
                 balance=_money(context.user_data["bid_balance"]), mine=_mine(context, lang))
    await cleanup.send(update, context, text, title=t("hdr_bid", lang), parse_mode=HTML,
                       reply_markup=kb.cart_back_inline(lang) if context.user_data["bid_cart"] else kb.cancel_inline(lang))
    return AMOUNT


async def _show_cart(update, context, draw: dict, note: str = "") -> int:
    """The unpaid list with its total, and the Add / Remove / Cancel all / Pay buttons."""
    lang, cart = lang_of(update), context.user_data["bid_cart"]
    fee = Decimal(str(draw["fee"]))
    total = _money(fee * len(cart))
    text = t("cart_text", lang, title=html.escape(draw["title"]), id=draw["id"],
             rows="\n".join(t("cart_row", lang, n=n, amount=a) for n, a in enumerate(cart, 1)),
             mine=_mine(context, lang), count=len(cart), fee=f"{draw['fee']:g}", total=total,
             balance=_money(context.user_data["bid_balance"]), note=f"\n\n⚠️ {note}" if note else "")
    await cleanup.send(update, context, text, title=t("hdr_bid", lang), parse_mode=HTML,
                       reply_markup=kb.cart_inline(cart, total, _left(context), lang))
    return CART


async def _low_balance(update, context, draw: dict, balance: Decimal, view: str, count: int = 1) -> None:
    lang, fee = lang_of(update), Decimal(str(draw["fee"])) * count
    await cleanup.send(
        update, context,
        t("bid_low", lang, title=html.escape(draw["title"]), fee=_money(fee),
          balance=_money(balance), need=_money(fee - balance)),
        title=t("hdr_bid", lang), parse_mode=HTML, reply_markup=kb.low_balance_inline(view, lang),
    )


async def _all_used(update, context, draw: dict, slots: dict, view: str) -> None:
    lang = lang_of(update)
    text = t("bid_max", lang, max=slots["max"], title=html.escape(draw["title"]), amounts=", ".join(slots["amounts"]))
    await cleanup.send(update, context, text, title=t("hdr_bid", lang), parse_mode=HTML,
                       reply_markup=kb.already_bid_inline(view, lang))


async def _unavailable(update, context, view: str) -> None:
    lang = lang_of(update)
    await cleanup.send(update, context, t("err_service", lang), title=t("hdr_bid", lang),
                       reply_markup=kb.retry_inline(view, lang))


async def begin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query, lang, uid = update.callback_query, lang_of(update), update.effective_user.id
    _forget(context)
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
        slots = await data_source.get_bid_slots(uid, draw["id"])
        if slots["remaining"] <= 0:
            await _all_used(update, context, draw, slots, view)
            return ConversationHandler.END
        balance = await data_source.get_balance(uid)
    except ServiceUnavailable:
        await _unavailable(update, context, view)
        return ConversationHandler.END

    if balance < Decimal(str(draw["fee"])):
        await _low_balance(update, context, draw, balance, view)
        return ConversationHandler.END

    context.user_data.update(bid_draw=draw["id"], bid_view=view, bid_cart=[], bid_paid=list(slots["amounts"]),
                             bid_max=slots["max"], bid_balance=balance)
    return await _ask(update, context, draw)


async def _expired(update, context) -> int:
    _forget(context)
    lang = lang_of(update)
    if update.callback_query:
        await update.callback_query.answer(t("al_expired", lang), show_alert=True)
    else:
        await cleanup.send(update, context, t("al_expired", lang))
    return ConversationHandler.END


async def got_amount(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """A typed amount goes into the list (nothing is charged yet)."""
    lang = lang_of(update)
    draw = _draw(context)
    if not draw:
        return await _expired(update, context)
    cart = context.user_data["bid_cart"]
    again = _show_cart if cart else None

    amount, error = parse_bid(update.message.text, draw["max_bid"])
    problem = None
    if error:
        code, params = error
        problem = t(f"err_{code}", lang, **params)
    elif amount in cart or amount in context.user_data["bid_paid"]:
        problem = t("cart_dup", lang, amount=amount)
    elif _left(context) <= 0:
        problem = t("cart_full", lang, max=context.user_data["bid_max"])
    elif context.user_data["bid_balance"] < Decimal(str(draw["fee"])) * (len(cart) + 1):
        problem = t("cart_nofunds", lang)
    if problem:
        return await again(update, context, draw, problem) if again else await _ask(update, context, draw, problem)

    cart.append(amount)
    cart.sort(key=Decimal)
    return await _show_cart(update, context, draw)


async def back_to_cart(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    draw = _draw(context)
    if not draw or not context.user_data.get("bid_cart"):
        return await _expired(update, context)
    await update.callback_query.answer()
    return await _show_cart(update, context, draw)


async def add_more(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    lang = lang_of(update)
    draw = _draw(context)
    if not draw:
        return await _expired(update, context)
    cart = context.user_data["bid_cart"]
    if context.user_data["bid_balance"] < Decimal(str(draw["fee"])) * (len(cart) + 1):
        await update.callback_query.answer(t("cart_nofunds", lang), show_alert=True)
        return CART
    await update.callback_query.answer()
    return await _ask(update, context, draw)


async def remove(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Take one amount off the list."""
    draw = _draw(context)
    if not draw:
        return await _expired(update, context)
    await update.callback_query.answer()
    amount = update.callback_query.data[len(kb.CB_CART_REMOVE):]
    cart = context.user_data["bid_cart"]
    if amount in cart:
        cart.remove(amount)
    return await _show_cart(update, context, draw) if cart else await _ask(update, context, draw)


async def clear_all(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.callback_query.answer(t("cart_cancelled", lang_of(update)), show_alert=True)
    return await _back_to_list(update, context)


async def pay(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    uid, lang = update.effective_user.id, lang_of(update)
    draw = _draw(context)
    if not draw or not context.user_data.get("bid_cart"):
        return await _expired(update, context)
    await update.callback_query.answer()
    view = context.user_data["bid_view"]
    cart = list(context.user_data["bid_cart"])
    left = _left(context)
    _forget(context)  # a second tap finds no list, so it can never pay twice

    try:
        result, info = await data_source.place_bids(uid, draw, cart)
        if result == "low_balance":
            balance = Decimal(info["balance"]) if info.get("balance") is not None else await data_source.get_balance(uid)
            await _low_balance(update, context, draw, balance, view, len(cart))
            return ConversationHandler.END
        if result == "too_many":
            await _all_used(update, context, draw, await data_source.get_bid_slots(uid, draw["id"]), view)
            return ConversationHandler.END
    except ServiceUnavailable:
        await _unavailable(update, context, view)
        return ConversationHandler.END

    if result == "closed":
        await cleanup.send(update, context, t("al_closed", lang), title=t("hdr_bid", lang),
                           reply_markup=kb.retry_inline(view, lang))
    elif result == "blocked":
        await cleanup.send(update, context, t("reg_blocked", lang))
    elif result == "duplicate":
        await cleanup.send(update, context, t("cart_dup", lang, amount=info.get("amount", "")), title=t("hdr_bid", lang),
                           reply_markup=kb.bid_done_inline(draw["id"], view, 1, lang))
    elif result != "ok":
        await cleanup.send(update, context, t("bid_wrong", lang))
    else:
        total = Decimal(str(draw["fee"])) * len(cart)
        text = t("bid_ok", lang, count=len(cart), amounts=", ".join(cart), title=html.escape(draw["title"]),
                 id=draw["id"], total=_money(total), balance=_money(info["balance"]))
        await cleanup.send(update, context, text, title=t("hdr_bid", lang), parse_mode=HTML,
                           reply_markup=kb.bid_done_inline(draw["id"], view, left, lang))
    return ConversationHandler.END


async def _back_to_list(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    view = context.user_data.get("bid_view", "new")
    draw_id = context.user_data.get("bid_draw")
    _forget(context)
    items = catalog.get(context, view)
    page = next((i for i, d in enumerate(items) if d["id"] == draw_id), 0)
    await browse.show(update, context, view, page)
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Drop the unpaid list and go back to the list the user came from, on the same item."""
    if update.callback_query:
        await update.callback_query.answer()
    return await _back_to_list(update, context)


async def menu_switch(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """User tapped a menu button mid-bid: leave the bid and open that page."""
    _forget(context)
    pages = {"btn_profile": profile, "btn_my_bids": my_bids, "btn_new_bids": new_bids,
             "btn_draws": draws_menu, "btn_how": how_it_works, "btn_language": language_menu,
             "btn_offers": offers}
    await pages[i18n.key_for(update.message.text)](update, context)
    return ConversationHandler.END


async def restart(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    _forget(context)
    await start(update, context)
    return ConversationHandler.END


def get_handler() -> ConversationHandler:
    typed = [
        MessageHandler(filters.Regex(i18n.menu_pattern()), menu_switch),
        MessageHandler(filters.TEXT & ~filters.COMMAND, got_amount),
    ]
    return ConversationHandler(
        entry_points=[CallbackQueryHandler(begin, pattern=rf"^{re.escape(kb.CB_BID_PREFIX)}\d+(:[a-z]+)?$")],
        states={
            AMOUNT: typed + [CallbackQueryHandler(back_to_cart, pattern=f"^{kb.CB_CART_BACK}$")],
            CART: typed + [
                CallbackQueryHandler(add_more, pattern=f"^{kb.CB_CART_ADD}$"),
                CallbackQueryHandler(remove, pattern=f"^{kb.CB_CART_REMOVE}"),
                CallbackQueryHandler(clear_all, pattern=f"^{kb.CB_CART_CLEAR}$"),
                CallbackQueryHandler(pay, pattern=f"^{kb.CB_CART_PAY}$"),
            ],
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            CommandHandler("start", restart),
            CallbackQueryHandler(cancel, pattern=f"^{kb.CB_BID_CANCEL}$"),
        ],
        allow_reentry=True,  # tapping another item's button restarts the flow
    )


async def stale_cart_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """A list button pressed after the flow ended (or the bot restarted)."""
    await update.callback_query.answer(t("al_expired", lang_of(update)), show_alert=True)

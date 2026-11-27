"""Bid flow: tap “Place a bid” under an item, then type an amount."""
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
import keyboards as kb
import storage
from handlers.draws import draws_menu
from handlers.how_it_works import how_it_works
from handlers.my_bids import my_bids
from handlers.new_bids import new_bids
from handlers.profile import profile
from handlers.start import start
from validation import MIN_BID, parse_bid

# Button-based conversations trigger a harmless library notice; hide it.
warnings.filterwarnings("ignore", message="If 'per_message=False'", category=PTBUserWarning)

AMOUNT = 0
HTML = ParseMode.HTML
TITLE = "🎯 Place a bid"


def _money(value) -> str:
    return f"{Decimal(str(value)):,.2f}"


def _prompt(draw: dict, balance: Decimal) -> str:
    return (
        f"🎯 <b>{html.escape(draw['title'])}</b> (ID #{draw['id']})\n\n"
        "How much would you like to bid?\n"
        "Type an amount in ETB, like 5, 12.5 or 0.33.\n\n"
        f"• Between {MIN_BID} and {_money(draw['max_bid'])} ETB\n"
        "• Up to 2 decimal places\n\n"
        f"💰 Bid fee: {draw['fee']:g} ETB (non-refundable)\n"
        f"Your balance: {balance:,.2f} ETB"
    )


async def _ask(update, context, draw: dict, error: str | None = None) -> int:
    if error:
        text = f"❌ {error}\n\nPlease try again, for example 5, 12.5 or 0.33."
    else:
        text = _prompt(draw, storage.get_balance(update.effective_user.id))
    await cleanup.send(update, context, text, title=TITLE, parse_mode=HTML, reply_markup=kb.cancel_inline())
    return AMOUNT


async def _low_balance(update, context, draw: dict, balance: Decimal, view: str) -> None:
    fee = Decimal(str(draw["fee"]))
    await cleanup.send(
        update, context,
        "💰 <b>Not enough balance</b>\n\n"
        f"The bid fee for <b>{html.escape(draw['title'])}</b> is {fee:g} ETB, "
        f"but your balance is {balance:,.2f} ETB.\n"
        f"Please deposit at least {fee - balance:,.2f} ETB to place this bid.",
        title=TITLE, parse_mode=HTML, reply_markup=kb.low_balance_inline(view),
    )


async def _already_bid(update, context, draw: dict, bid: dict | None, view: str) -> None:
    amount = f" of <b>{bid['amount']} ETB</b>" if bid else ""
    await cleanup.send(
        update, context,
        "⚠️ <b>You've already bid on this item</b>\n\n"
        f"You placed a bid{amount} on <b>{html.escape(draw['title'])}</b>. "
        "Only one bid per item is allowed, so you can't bid on it again.\n\n"
        "You can check your bid in 🎯 My Bids, or choose another item.",
        title=TITLE, parse_mode=HTML, reply_markup=kb.already_bid_inline(view),
    )


def _forget(context) -> None:
    context.user_data.pop("bid_draw", None)
    context.user_data.pop("bid_view", None)


async def begin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    uid = update.effective_user.id
    if not storage.is_registered(uid):
        await query.answer("Please register first.", show_alert=True)
        return ConversationHandler.END

    parts = query.data.split(":")  # bid:<id>[:<view>]
    draw = catalog.find(context, int(parts[1]))
    view = parts[2] if len(parts) > 2 and parts[2] in browse.VIEWS else "new"
    if not draw:
        await query.answer("This list has expired. Please open the bid items again.", show_alert=True)
        return ConversationHandler.END
    if not catalog.is_open(draw):
        await query.answer("Bidding on this item has closed.", show_alert=True)
        return ConversationHandler.END
    await query.answer()

    existing = storage.get_user_bid(uid, draw["id"])
    if existing:  # one bid per item
        await _already_bid(update, context, draw, existing, view)
        return ConversationHandler.END

    balance = storage.get_balance(uid)
    if balance < Decimal(str(draw["fee"])):
        await _low_balance(update, context, draw, balance, view)
        return ConversationHandler.END

    context.user_data["bid_draw"] = draw["id"]
    context.user_data["bid_view"] = view
    return await _ask(update, context, draw)


async def got_amount(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    uid = update.effective_user.id
    draw = catalog.find(context, context.user_data.get("bid_draw", -1))
    if not draw:
        _forget(context)
        await cleanup.send(update, context, "This list has expired. Please open the bid items again.")
        return ConversationHandler.END

    amount, error = parse_bid(update.message.text, draw["max_bid"])
    if error:
        return await _ask(update, context, draw, error)

    view = context.user_data.get("bid_view", "new")
    result = storage.place_bid(uid, draw["id"], draw["title"], amount, draw["fee"])
    if result == "already_bid":  # e.g. a double tap or a second device
        _forget(context)
        await _already_bid(update, context, draw, storage.get_user_bid(uid, draw["id"]), view)
        return ConversationHandler.END
    if result == "low_balance":
        _forget(context)
        await _low_balance(update, context, draw, storage.get_balance(uid), view)
        return ConversationHandler.END
    if result != "ok":
        _forget(context)
        await cleanup.send(update, context, "Something went wrong. Please try again.")
        return ConversationHandler.END

    _forget(context)
    await cleanup.send(
        update, context,
        f"✅ Your bid of {amount} ETB on {draw['title']} (#{draw['id']}) has been placed.\n\n"
        f"💰 Bid fee charged: {draw['fee']:g} ETB · New balance: {storage.get_balance(uid):,.2f} ETB\n"
        "You can see it anytime in 🎯 My Bids.",
    )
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
    pages = {kb.PROFILE: profile, kb.MY_BIDS: my_bids, kb.NEW_BIDS: new_bids, kb.DRAWS: draws_menu,
             kb.HOW_IT_WORKS: how_it_works}
    await pages[update.message.text](update, context)
    return ConversationHandler.END


async def restart(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    _forget(context)
    await start(update, context)
    return ConversationHandler.END


def get_handler() -> ConversationHandler:
    menu = "|".join(re.escape(t) for t in kb.MENU_BUTTONS)
    return ConversationHandler(
        entry_points=[CallbackQueryHandler(begin, pattern=rf"^{re.escape(kb.CB_BID_PREFIX)}\d+(:[a-z]+)?$")],
        states={
            AMOUNT: [
                MessageHandler(filters.Regex(f"^({menu})$"), menu_switch),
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

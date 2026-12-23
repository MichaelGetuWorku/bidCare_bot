"""Deposit by Telebirr: the customer sends money to our account, then sends the amount and a photo of
the receipt. Staff approve it in the backend admin; only then does the money reach the wallet.

The Telebirr number is read from the backend every time, so staff can change it without touching the bot.
"""
import html
import os
import re
import warnings
from decimal import Decimal

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import (
    CallbackQueryHandler, CommandHandler, ContextTypes, ConversationHandler, MessageHandler, filters,
)
from telegram.warnings import PTBUserWarning

import backend_client as bc
import cleanup
import data_source
import i18n
import keyboards as kb
from i18n import lang_of, t

warnings.filterwarnings("ignore", message="If 'per_message=False'", category=PTBUserWarning)

AMOUNT, PHOTO = range(2)
HTML = ParseMode.HTML
_NUMBER = re.compile(r"\d{1,6}(\.\d{1,2})?")


def _demo() -> bool:
    return os.environ.get("DEV_MODE") == "1"


def _money(value) -> str:
    return f"{Decimal(str(value)):,.2f}"


async def _screen(update: Update) -> None:
    """Balance, the Telebirr number and the deposits still waiting for approval."""
    lang, uid = lang_of(update), update.effective_user.id
    try:
        balance = await data_source.get_balance(uid)
        if bc.enabled():
            info = await bc.payment_info(lang)
            waiting = [d for d in await bc.my_deposits(uid) if d["status"] == "pending"]
        else:  # local demo mode (no backend): there is nothing to send money to
            info, waiting = {"telebirr_number": ""}, []
    except (data_source.ServiceUnavailable, bc.BackendError):
        await update.callback_query.answer(t("err_service", lang), show_alert=True)
        return
    demo = _demo()
    if not info.get("telebirr_number"):
        text = t("dep_nonum", lang) + (t("dep_demo", lang) if demo else "")
        await cleanup.edit(update, text, kb.deposit_inline(demo, lang, can_send=False))
        return
    pending = t("dep_pending", lang, count=len(waiting), total=_money(sum(Decimal(d["amount"]) for d in waiting))) if waiting else ""
    note = t("dep_note", lang, note=html.escape(info["note"])) if info.get("note") else ""
    text = t("dep_text2", lang, balance=_money(balance), number=html.escape(info["telebirr_number"]),
             holder=html.escape(info.get("account_name") or ""), note=note, pending=pending)
    await cleanup.edit(update, text + (t("dep_demo", lang) if demo else ""), kb.deposit_inline(demo, lang), parse_mode=HTML)


async def deposit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _screen(update)


async def deposit_demo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Test funds, only when DEV_MODE=1 (and the backend allows it)."""
    lang = lang_of(update)
    if not _demo():
        await update.callback_query.answer(t("dep_off", lang), show_alert=True)
        return
    try:
        added = await data_source.add_demo_funds(update.effective_user.id)
    except data_source.ServiceUnavailable:
        await update.callback_query.answer(t("err_service", lang), show_alert=True)
        return
    if not added:
        await update.callback_query.answer(t("dep_off", lang), show_alert=True)
        return
    await _screen(update)


# ---------------------------------------------------------------- "I sent the money" conversation
def _forget(context) -> None:
    context.user_data.pop("dep_amount", None)


async def begin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    lang = lang_of(update)
    await update.callback_query.answer()
    _forget(context)
    await cleanup.send(update, context, t("dep_ask_amount", lang), title=t("b_deposit", lang),
                       reply_markup=kb.deposit_cancel_inline(lang))
    return AMOUNT


async def got_amount(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    lang, text = lang_of(update), (update.message.text or "").strip().replace(",", "")
    if not _NUMBER.fullmatch(text) or not (Decimal("1") <= Decimal(text) <= Decimal("100000")):
        await cleanup.send(update, context, t("dep_bad_amount", lang), title=t("b_deposit", lang),
                           reply_markup=kb.deposit_cancel_inline(lang))
        return AMOUNT
    context.user_data["dep_amount"] = f"{Decimal(text):.2f}"
    await cleanup.send(update, context, t("dep_ask_photo", lang, amount=_money(text)), title=t("b_deposit", lang),
                       parse_mode=HTML, reply_markup=kb.deposit_cancel_inline(lang))
    return PHOTO


async def got_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    lang, uid = lang_of(update), update.effective_user.id
    amount = context.user_data.get("dep_amount")
    if not amount:
        return await begin_again(update, context)
    message = update.message
    if message.photo:
        file = await message.photo[-1].get_file()
    elif message.document and (message.document.mime_type or "").startswith("image/"):
        file = await message.document.get_file()  # a screenshot sent "as a file" is fine too
    else:
        await cleanup.send(update, context, t("dep_need_photo", lang), title=t("b_deposit", lang),
                           reply_markup=kb.deposit_cancel_inline(lang))
        return PHOTO
    data = bytes(await file.download_as_bytearray())
    try:
        await bc.create_deposit(uid, amount, data)
    except bc.BackendError as e:
        _forget(context)
        if e.code == "TOO_MANY_PENDING":
            text = t("dep_many", lang)
        elif e.code == "CUSTOMER_BLOCKED":
            text = t("reg_blocked", lang)
        elif e.code == "PAYMENT_NOT_CONFIGURED":
            text = t("dep_nonum", lang)
        elif e.code in ("INVALID_RECEIPT", "INVALID_AMOUNT"):
            text = t("dep_need_photo", lang)
        else:
            text = t("err_service", lang)
        await cleanup.send(update, context, text)
        return ConversationHandler.END
    _forget(context)
    await cleanup.send(update, context, t("dep_sent", lang, amount=_money(amount)), parse_mode=HTML)
    return ConversationHandler.END


async def begin_again(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    lang = lang_of(update)
    await cleanup.send(update, context, t("dep_ask_amount", lang), title=t("b_deposit", lang),
                       reply_markup=kb.deposit_cancel_inline(lang))
    return AMOUNT


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    _forget(context)
    lang = lang_of(update)
    if update.callback_query:
        await update.callback_query.answer()
    await cleanup.send(update, context, t("dep_cancelled", lang))
    return ConversationHandler.END


async def menu_switch(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """A menu button was tapped mid-deposit: leave the deposit and open that page."""
    from handlers.draws import draws_menu
    from handlers.how_it_works import how_it_works
    from handlers.language import language_menu
    from handlers.my_bids import my_bids
    from handlers.offers import offers
    from handlers.new_bids import new_bids
    from handlers.profile import profile
    _forget(context)
    pages = {"btn_profile": profile, "btn_my_bids": my_bids, "btn_new_bids": new_bids,
             "btn_draws": draws_menu, "btn_how": how_it_works, "btn_language": language_menu,
             "btn_offers": offers}
    await pages[i18n.key_for(update.message.text)](update, context)
    return ConversationHandler.END


async def restart(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    from handlers.start import start
    _forget(context)
    await start(update, context)
    return ConversationHandler.END


def get_handler() -> ConversationHandler:
    menu = MessageHandler(filters.Regex(i18n.menu_pattern()), menu_switch)
    return ConversationHandler(
        entry_points=[CallbackQueryHandler(begin, pattern=f"^{kb.CB_DEP_SEND}$")],
        states={
            AMOUNT: [menu, MessageHandler(filters.TEXT & ~filters.COMMAND, got_amount)],
            PHOTO: [menu, MessageHandler(filters.PHOTO | filters.Document.IMAGE, got_photo),
                    MessageHandler(filters.ALL & ~filters.COMMAND, got_photo)],
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            CommandHandler("start", restart),
            CallbackQueryHandler(cancel, pattern=f"^{kb.CB_DEP_CANCEL}$"),
        ],
        allow_reentry=True,
    )

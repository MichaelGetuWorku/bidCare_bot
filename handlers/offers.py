""""Buy it for less": customers who bid and did not win can buy the item from us at a discount.

The price is taken from the wallet by the backend in one step; if the wallet is short, the customer is
sent to the deposit screen. Offers also arrive as a button under the "you did not win" message."""
import html
from datetime import datetime
from decimal import Decimal

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

import backend_client as bc
import catalog
import cleanup
import data_source
import keyboards as kb
from i18n import lang_of, t

HTML = ParseMode.HTML


def _date(value: str, lang: str) -> str:
    return catalog.fmt_dt(datetime.fromisoformat(value.replace("Z", "+00:00")), lang)


def _line(o: dict, lang: str) -> str:
    args = dict(title=html.escape(o["title"]), price=o["price"], list_price=o["list_price"],
                discount=o["discount_percent"])
    if o["state"] == "open":
        return t("off_line_open", lang, date=_date(o["expires_at"], lang), **args)
    return t("off_line_bought" if o["state"] == "purchased" else "off_line_delivered", lang, **args)


async def offers(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """The "Buy it for less" screen: opened by the bottom-menu button or by an inline button."""
    lang = lang_of(update)
    try:
        rows = await bc.my_offers(update.effective_user.id, lang)
    except bc.BackendError:
        if update.callback_query:
            await update.callback_query.answer(t("err_service", lang), show_alert=True)
        else:
            await cleanup.send(update, context, t("err_service", lang))
        return
    if rows:
        text = t("off_head", lang, discount=rows[0]["discount_percent"]) + "\n\n" + "\n\n".join(_line(o, lang) for o in rows)
    else:
        text = t("off_empty", lang)
    if update.callback_query:
        await cleanup.edit(update, text, kb.offers_inline(rows, lang), parse_mode=HTML)
    else:
        await cleanup.send(update, context, text, title=t("btn_offers", lang), parse_mode=HTML,
                           reply_markup=kb.offers_inline(rows, lang))


async def _find(uid: int, offer_id: int, lang: str) -> dict | None:
    return next((o for o in await bc.my_offers(uid, lang) if o["id"] == offer_id and o["state"] == "open"), None)


async def ask_buy(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Tapped "Buy for X ETB": show the price and ask to confirm."""
    lang, uid = lang_of(update), update.effective_user.id
    offer_id = int(update.callback_query.data.split(":")[1])
    try:
        offer = await _find(uid, offer_id, lang)
        balance = await data_source.get_balance(uid)
    except (bc.BackendError, data_source.ServiceUnavailable):
        await update.callback_query.answer(t("err_service", lang), show_alert=True)
        return
    if not offer:
        await update.callback_query.answer(t("off_gone", lang), show_alert=True)
        return
    text = t("off_confirm", lang, title=html.escape(offer["title"]), price=offer["price"],
             list_price=offer["list_price"], discount=offer["discount_percent"], balance=f"{balance:,.2f}")
    await cleanup.edit(update, text, kb.offer_confirm_inline(offer_id, lang), parse_mode=HTML)


async def confirm_buy(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang, uid = lang_of(update), update.effective_user.id
    offer_id = int(update.callback_query.data.split(":")[1])
    try:
        done = await bc.buy_offer(uid, offer_id, lang)
    except bc.BackendError as e:
        if e.code == "INSUFFICIENT_FUNDS":
            need = Decimal(e.data["required"]) - Decimal(e.data["balance"])
            await cleanup.edit(update, t("off_low", lang, required=e.data["required"], balance=e.data["balance"],
                                         need=f"{need:.2f}"), kb.offer_low_inline(lang), parse_mode=HTML)
        elif e.code in ("OFFER_ALREADY_BOUGHT", "OFFER_EXPIRED", "OFFER_NOT_FOUND"):
            await cleanup.edit(update, t("off_gone", lang), kb.offers_inline([], lang))
        elif e.code == "CUSTOMER_BLOCKED":
            await update.callback_query.answer(t("reg_blocked", lang), show_alert=True)
        else:
            await update.callback_query.answer(t("err_service", lang), show_alert=True)
        return
    o = done["offer"]
    await cleanup.edit(update, t("off_bought", lang, title=html.escape(o["title"]), price=o["price"],
                                 balance=done["balance"]), kb.offers_inline([], lang), parse_mode=HTML)

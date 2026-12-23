from telegram import Update
from telegram.ext import ContextTypes

import cleanup
import data_source
import keyboards as kb
from i18n import lang_of, t

_LINE = {"pending": "ord_pending", "paid": "ord_paid", "cancelled": "ord_cancelled"}


async def view_orders(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang = lang_of(update)
    try:
        orders = await data_source.get_orders(update.effective_user.id, lang)
    except data_source.ServiceUnavailable:
        await update.callback_query.answer(t("err_service", lang), show_alert=True)
        return
    body = "\n".join(t(_LINE.get(o["status"], "ord_line"), lang, item=o["item"], amount=o["amount"], status=o["status"])
                     for o in orders) if orders else t("ord_empty", lang)
    await cleanup.edit(update, t("ord_head", lang) + "\n\n" + body, kb.back_inline(lang))

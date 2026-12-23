from telegram import Update
from telegram.ext import ContextTypes

import cleanup
import data_source
import keyboards as kb
from i18n import lang_of, t


async def view_history(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang = lang_of(update)
    try:
        bids = await data_source.get_bid_history(update.effective_user.id)
    except data_source.ServiceUnavailable:
        await update.callback_query.answer(t("err_service", lang), show_alert=True)
        return
    body = "\n".join(t("his_line", lang, draw=b["draw"], amount=b["amount"]) for b in bids) \
        if bids else t("his_empty", lang)
    await cleanup.edit(update, t("his_head", lang) + "\n\n" + body, kb.back_inline(lang))

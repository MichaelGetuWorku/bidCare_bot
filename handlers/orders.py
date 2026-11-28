from telegram import Update
from telegram.ext import ContextTypes

import cleanup
import keyboards as kb
import storage
from i18n import lang_of, t


async def view_orders(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang = lang_of(update)
    orders = storage.get_orders(update.effective_user.id)
    body = "\n".join(t("ord_line", lang, item=o["item"], status=o["status"]) for o in orders) \
        if orders else t("ord_empty", lang)
    await cleanup.edit(update, t("ord_head", lang) + "\n\n" + body, kb.back_inline(lang))

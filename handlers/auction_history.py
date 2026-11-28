from telegram import Update
from telegram.ext import ContextTypes

import cleanup
import keyboards as kb
import storage
from i18n import lang_of, t


async def view_history(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang = lang_of(update)
    bids = storage.get_bids(update.effective_user.id)
    body = "\n".join(t("his_line", lang, draw=b["draw"], amount=b["amount"]) for b in bids) \
        if bids else t("his_empty", lang)
    await cleanup.edit(update, t("his_head", lang) + "\n\n" + body, kb.back_inline(lang))

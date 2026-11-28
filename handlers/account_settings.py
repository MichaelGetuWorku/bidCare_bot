from telegram import Update
from telegram.ext import ContextTypes

import cleanup
import i18n
import keyboards as kb
import storage
from i18n import lang_of, t


async def account_settings(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang = lang_of(update)
    user = storage.get_user(update.effective_user.id)
    if not user:
        await update.callback_query.answer(t("need_register", lang), show_alert=True)
        return
    await cleanup.edit(
        update,
        t("set_text", lang, name=user["name"], phone=user["phone"], language=i18n.LANG_LABELS[lang]),
        kb.settings_inline(lang),
    )

from telegram import Update
from telegram.ext import ContextTypes

import cleanup
import i18n
import storage
from handlers.language import ask_first
from i18n import t


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not storage.has_lang(user.id):
        await ask_first(update, context)  # new visitors choose a language first
        return
    lang = i18n.lang_of(update)
    registered = storage.is_registered(user.id)
    text = t("greet_name", lang, name=user.first_name) + t("greet_reg" if registered else "greet_unreg", lang)
    await cleanup.send(update, context, text)


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await cleanup.send(update, context, t("help", i18n.lang_of(update)))


async def unknown(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await cleanup.send(update, context, t("unknown", i18n.lang_of(update)))

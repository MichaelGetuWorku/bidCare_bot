"""Language choice: first visit (before registration), the Language button, and Settings."""
from telegram import Update
from telegram.ext import ContextTypes

import backend_client
import cleanup
import i18n
import keyboards as kb
import storage
from i18n import t


async def ask_first(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """First visit: bilingual picker, shown before any menu."""
    await cleanup.clear(update, context)
    msg = await update.effective_chat.send_message(t("lang_pick"), reply_markup=kb.language_inline())
    cleanup.track(context, msg.message_id)


async def language_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """The 🌐 Language menu button (shown before registration)."""
    lang = i18n.lang_of(update)
    registered = storage.is_registered(update.effective_user.id)
    await cleanup.send(update, context, t("lang_pick", lang), title=t("btn_language", lang),
                       reply_markup=kb.language_inline(lang, back=registered))


async def language_from_settings(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """🌐 Language button inside Account settings: swap the page for the picker."""
    lang = i18n.lang_of(update)
    await cleanup.edit(update, t("lang_pick", lang), kb.language_inline(lang, back=True))


async def set_language(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    lang = query.data[len(kb.CB_LANG_PREFIX):]
    if lang not in i18n.LANGS:
        await query.answer("⚠️", show_alert=True)
        return
    await query.answer()
    uid = update.effective_user.id
    storage.set_lang(uid, lang)
    if storage.is_registered(uid):
        if backend_client.enabled():  # best effort: the local choice already works
            try:
                await backend_client.set_language(uid, lang)
            except backend_client.BackendError as e:
                import logging
                logging.getLogger("bidcare").warning("Could not sync language to backend: %s", e)
        # New message so the bottom menu is re-sent in the new language.
        await cleanup.send(update, context, t("lang_set", lang))
    else:
        from handlers.start import start  # greeting in the new language + menu
        await start(update, context)

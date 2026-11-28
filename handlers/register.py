from telegram import Update
from telegram.ext import (
    CommandHandler, ContextTypes, ConversationHandler, MessageHandler, filters,
)

import cleanup
import i18n
import keyboards as kb
import storage
from handlers.how_it_works import how_it_works
from i18n import lang_of, t

PHONE = 0


async def begin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    lang = lang_of(update)
    if storage.is_registered(update.effective_user.id):
        await cleanup.send(update, context, t("reg_already", lang))
        return ConversationHandler.END
    await cleanup.send(update, context, t("reg_prompt", lang), reply_markup=kb.contact_keyboard(lang))
    return PHONE


async def got_contact(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    contact, user, lang = update.message.contact, update.effective_user, lang_of(update)

    # Only accept the user's own contact, not someone else's.
    if contact.user_id and contact.user_id != user.id:
        await cleanup.send(update, context, t("reg_own", lang), reply_markup=kb.contact_keyboard(lang))
        return PHONE

    name = " ".join(p for p in (contact.first_name, contact.last_name) if p).strip() or user.full_name
    storage.register_user(user.id, name, contact.phone_number, user.username)
    await cleanup.send(update, context, t("reg_welcome", lang, name=name))
    return ConversationHandler.END


async def not_contact(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    lang = lang_of(update)
    await cleanup.send(update, context, t("reg_not_contact", lang, button=t("btn_share", lang)),
                       reply_markup=kb.contact_keyboard(lang))
    return PHONE


async def show_how(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await how_it_works(update, context)
    return ConversationHandler.END  # user can tap Register again afterwards


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await cleanup.send(update, context, t("reg_cancelled", lang_of(update)))
    return ConversationHandler.END


def get_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex(i18n.pattern("btn_register")), begin),
            CommandHandler("register", begin),
        ],
        states={
            PHONE: [
                MessageHandler(filters.Regex(i18n.pattern("btn_how")), show_how),
                MessageHandler(filters.CONTACT, got_contact),
                MessageHandler(filters.TEXT & ~filters.COMMAND, not_contact),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

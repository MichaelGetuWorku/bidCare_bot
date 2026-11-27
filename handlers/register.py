from telegram import Update
from telegram.ext import (
    CommandHandler, ContextTypes, ConversationHandler, MessageHandler, filters,
)

import cleanup
import storage
from handlers.how_it_works import how_it_works
from keyboards import HOW_IT_WORKS, REGISTER, contact_keyboard, main_menu

PHONE = 0


async def begin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if storage.is_registered(update.effective_user.id):
        await cleanup.send(update, context, "You're already registered ✅", reply_markup=main_menu(True))
        return ConversationHandler.END
    await cleanup.send(
        update, context,
        "To register, tap the button below to share your contact.\n(Send /cancel to stop.)",
        reply_markup=contact_keyboard(),
    )
    return PHONE


async def got_contact(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    contact = update.message.contact
    user = update.effective_user

    # Only accept the user's own contact, not someone else's.
    if contact.user_id and contact.user_id != user.id:
        await cleanup.send(update, context, "Please share your own contact using the button.",
                           reply_markup=contact_keyboard())
        return PHONE

    name = " ".join(p for p in (contact.first_name, contact.last_name) if p).strip()
    name = name or user.full_name
    storage.register_user(user.id, name, contact.phone_number, user.username)
    await cleanup.send(update, context, f"Welcome, {name}! 🎉 You're registered.",
                       reply_markup=main_menu(True))
    return ConversationHandler.END


async def not_contact(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await cleanup.send(update, context, "Please tap the “📱 Share my contact” button to register.",
                       reply_markup=contact_keyboard())
    return PHONE


async def show_how(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await how_it_works(update, context)
    return ConversationHandler.END  # user can tap Register again afterwards


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    registered = storage.is_registered(update.effective_user.id)
    await cleanup.send(update, context, "Registration cancelled.", reply_markup=main_menu(registered))
    return ConversationHandler.END


def get_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex(f"^{REGISTER}$"), begin),
            CommandHandler("register", begin),
        ],
        states={
            PHONE: [
                MessageHandler(filters.Regex(f"^{HOW_IT_WORKS}$"), show_how),
                MessageHandler(filters.CONTACT, got_contact),
                MessageHandler(filters.TEXT & ~filters.COMMAND, not_contact),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

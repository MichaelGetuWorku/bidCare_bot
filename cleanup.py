"""Keeps the chat tidy: each new screen replaces the previous messages."""
from telegram import InlineKeyboardMarkup, Update
from telegram.error import BadRequest, TelegramError
from telegram.ext import ContextTypes

import i18n
import storage
from keyboards import main_menu

_KEY = "tracked_ids"


def track(context: ContextTypes.DEFAULT_TYPE, message_id: int) -> None:
    context.chat_data.setdefault(_KEY, []).append(message_id)


async def clear(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Delete tracked bot messages plus the user's current message."""
    ids = context.chat_data.pop(_KEY, [])
    if update.message:
        ids.append(update.message.message_id)
    ids = sorted(set(ids))
    for i in range(0, len(ids), 100):  # Telegram allows 100 per call
        try:
            await context.bot.delete_messages(update.effective_chat.id, ids[i:i + 100])
        except TelegramError:
            pass  # too old (>48h) or already deleted: ignore


async def send(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str,
               title: str | None = None, **kwargs):
    """Clear the previous screen, send a new message and remember it.

    The main menu (in the user's language) is attached automatically. A message
    can carry only one kind of keyboard, so when `text` has inline buttons, a
    small header message (`title`) is sent first to carry the menu. Telegram
    hides the menu when the message that carried it is deleted.
    """
    await clear(update, context)
    uid, lang = update.effective_user.id, i18n.lang_of(update)
    registered = storage.is_registered(uid)
    if isinstance(kwargs.get("reply_markup"), InlineKeyboardMarkup):
        await menu_header(update, context, title or i18n.t("menu_title", lang), registered)
    elif "reply_markup" not in kwargs:
        kwargs["reply_markup"] = main_menu(registered, lang)
    msg = await update.effective_chat.send_message(text, **kwargs)
    track(context, msg.message_id)
    return msg


async def menu_header(update: Update, context: ContextTypes.DEFAULT_TYPE, title: str,
                      registered: bool | None = None):
    """Send a short title message that carries the persistent main menu."""
    if registered is None:
        registered = storage.is_registered(update.effective_user.id)
    msg = await update.effective_chat.send_message(
        title, reply_markup=main_menu(registered, i18n.lang_of(update)))
    track(context, msg.message_id)
    return msg


async def edit(update: Update, text: str, markup=None, **kwargs) -> None:
    """Edit the message a button was pressed on (used by inline buttons)."""
    query = update.callback_query
    await query.answer()
    try:
        await query.edit_message_text(text, reply_markup=markup, **kwargs)
    except BadRequest as e:
        reason = str(e).lower()
        if "not modified" in reason:
            return
        if "no text in the message" in reason:
            # The button was on a photo message (e.g. an announcement). A photo can't become a text
            # screen, so leave it in the chat and show the screen as a new message below it.
            await query.message.chat.send_message(text, reply_markup=markup, **kwargs)
            return
        raise


async def add(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str, **kwargs):
    """Send an extra message WITHOUT clearing the chat (for multi-message screens)."""
    msg = await update.effective_chat.send_message(text, **kwargs)
    track(context, msg.message_id)
    return msg

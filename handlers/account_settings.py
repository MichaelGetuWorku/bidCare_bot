from telegram import Update
from telegram.ext import ContextTypes

import cleanup
import storage
from keyboards import back_inline


async def account_settings(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = storage.get_user(update.effective_user.id)
    if not user:
        await update.callback_query.answer("Please register first.", show_alert=True)
        return
    await cleanup.edit(
        update,
        "⚙️ Account settings\n\n"
        f"Name: {user['name']}\n"
        f"Phone: {user['phone']}\n\n"
        "Options such as language and notifications are coming soon.",
        back_inline(),
    )

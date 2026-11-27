from telegram import Update
from telegram.ext import ContextTypes

import cleanup
import storage
from keyboards import main_menu, profile_inline


def profile_text(user: dict, telegram_id: int) -> str:
    username = f"@{user['username']}" if user.get("username") else "not set"
    return (
        "👤 Your profile\n\n"
        f"Name: {user['name']}\n"
        f"Phone: {user['phone']}\n"
        f"Telegram: {username}\n"
        f"Member since: {user['registered_at']}\n"
        f"Balance: {storage.get_balance(telegram_id):,.2f} ETB\n"
        f"Total bids: {len(user.get('bids', []))}"
    )


async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    uid = update.effective_user.id
    user = storage.get_user(uid)
    if not user:
        await cleanup.send(update, context, "Please register first.", reply_markup=main_menu(False))
        return
    await cleanup.send(update, context, profile_text(user, uid), title="👤 Profile",
                       reply_markup=profile_inline())


async def profile_back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    uid = update.effective_user.id
    user = storage.get_user(uid)
    if user:
        await cleanup.edit(update, profile_text(user, uid), profile_inline())

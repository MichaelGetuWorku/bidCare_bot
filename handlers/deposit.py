import os

from telegram import Update
from telegram.ext import ContextTypes

import cleanup
import keyboards as kb
import storage


def _demo() -> bool:
    return os.environ.get("DEV_MODE") == "1"


async def _show(update: Update) -> None:
    balance = storage.get_balance(update.effective_user.id)
    text = (
        "💰 Deposit\n\n"
        f"Current balance: {balance:,.2f} ETB\n\n"
        "Payment methods will be available here soon."
    )
    if _demo():
        text += "\n\n🧪 Demo mode: you can add test funds below."
    await cleanup.edit(update, text, kb.deposit_inline(_demo()))


async def deposit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _show(update)


async def deposit_demo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Test funds, only when DEV_MODE=1. Remove once real payments exist."""
    if not _demo():
        await update.callback_query.answer("Demo funds are turned off.", show_alert=True)
        return
    storage.add_balance(update.effective_user.id, 500)
    await _show(update)

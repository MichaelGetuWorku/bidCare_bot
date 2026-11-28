import os

from telegram import Update
from telegram.ext import ContextTypes

import cleanup
import keyboards as kb
import storage
from i18n import lang_of, t


def _demo() -> bool:
    return os.environ.get("DEV_MODE") == "1"


async def _show(update: Update) -> None:
    lang = lang_of(update)
    balance = storage.get_balance(update.effective_user.id)
    text = t("dep_text", lang, balance=f"{balance:,.2f}") + (t("dep_demo", lang) if _demo() else "")
    await cleanup.edit(update, text, kb.deposit_inline(_demo(), lang))


async def deposit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _show(update)


async def deposit_demo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Test funds, only when DEV_MODE=1. Remove once real payments exist."""
    if not _demo():
        await update.callback_query.answer(t("dep_off", lang_of(update)), show_alert=True)
        return
    storage.add_balance(update.effective_user.id, 500)
    await _show(update)

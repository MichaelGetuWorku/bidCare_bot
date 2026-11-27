"""Developer helper: with DEV_MODE=1, send a sticker to get its file_id."""
import os

from telegram import Update
from telegram.ext import ContextTypes


async def sticker_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if os.environ.get("DEV_MODE") != "1":
        return
    await update.message.reply_text(
        f"Sticker file_id:\n{update.message.sticker.file_id}\n\n"
        "Set it as the LOADING_STICKER environment variable.")

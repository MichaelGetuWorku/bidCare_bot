from telegram import Update
from telegram.ext import ContextTypes

import cleanup
import storage
from keyboards import back_inline


async def view_history(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    bids = storage.get_bids(update.effective_user.id)
    if bids:
        body = "\n".join(f"• {b['draw']}: {b['amount']} ETB" for b in bids)
    else:
        body = "No auction history yet. Your past bids will be listed here."
    await cleanup.edit(update, "📜 Auction history\n\n" + body, back_inline())

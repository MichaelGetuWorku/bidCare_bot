from telegram import Update
from telegram.ext import ContextTypes

import cleanup
import storage
from keyboards import back_inline


async def view_orders(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    orders = storage.get_orders(update.effective_user.id)
    if orders:
        body = "\n".join(f"• {o['item']}: {o['status']}" for o in orders)
    else:
        body = "You have no orders yet. Prizes you win will appear here."
    await cleanup.edit(update, "📦 Your orders\n\n" + body, back_inline())

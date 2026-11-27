from telegram import Update
from telegram.ext import ContextTypes

import cleanup
import storage
from keyboards import main_menu


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    registered = storage.is_registered(user.id)
    text = f"Hello {user.first_name}, welcome to BIDCare! 👋\n\n"
    text += (
        "Choose an option from the menu below."
        if registered
        else "To get started, please register using the button below."
    )
    await cleanup.send(update, context, text, reply_markup=main_menu(registered))


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await cleanup.send(update, context, "Use the menu buttons, or /start to show the menu again.")


async def unknown(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    registered = storage.is_registered(update.effective_user.id)
    await cleanup.send(update, context, "Please use the menu buttons below. 👇",
                       reply_markup=main_menu(registered))

"""ℹ️ How it works: explains the lowest-unique-bid rules. Open to everyone.
The text itself (English + Amharic) lives in i18n.py under "how_text"."""
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

import cleanup
import keyboards as kb
import storage
from i18n import lang_of, t
import browse

# Edit these to match your legal pages.
TERMS_URL = "https://onebid.et/terms"
PRIVACY_URL = "https://onebid.et/privacy"


async def how_it_works(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang = lang_of(update)
    registered = storage.is_registered(update.effective_user.id)
    await cleanup.send(
        update, context, t("how_text", lang), title=t("btn_how", lang), parse_mode=ParseMode.HTML,
        reply_markup=kb.how_inline(registered, TERMS_URL, PRIVACY_URL, lang),
    )

async def go_new(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """“Start bidding” button: jump to New Bids."""
    await update.callback_query.answer()
    await browse.show(update, context, "new")
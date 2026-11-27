"""ℹ️ How it works: explains the lowest-unique-bid rules. Open to everyone."""
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

import browse
import cleanup
import keyboards as kb
import storage

# Edit these to match your brand and legal pages.
TERMS_URL = "https://onebid.et/terms"
PRIVACY_URL = "https://onebid.et/privacy"
FOOTER = (
    "18+ only. Bid fees are non-refundable. Please bid responsibly.\n"
    "© 2026 one bid · Lowest unique bid wins"
)

TEXT = (
    "<b>HOW BIDDING WORKS</b>\n\n"
    "1️⃣ <b>Choose your bid amount</b>\n"
    "Enter the amount you want to bid. Nobody can see what others entered.\n\n"
    "2️⃣ <b>Pay the bid fee</b>\n"
    "Each bid costs a small flat fee. Paying the fee confirms your entry.\n\n"
    "3️⃣ <b>Lowest unique wins</b>\n"
    "After settlement, the lowest amount entered by only one bidder wins. "
    "The winner then pays that exact amount.\n\n"
    "💡 <b>Example</b>\n"
    "Bid amounts of 2, 2, 4, 5, 5 → <b>4 wins</b>. "
    "It is the lowest amount entered by only one bidder.\n\n"
    "<pre>2  ✖ entered twice\n"
    "4  ✔ lowest unique → WINS\n"
    "5  ✖ entered twice</pre>\n"
    f"<i>{FOOTER}</i>"
)


async def how_it_works(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    registered = storage.is_registered(update.effective_user.id)
    await cleanup.send(
        update, context, TEXT, title="ℹ️ How it works", parse_mode=ParseMode.HTML,
        reply_markup=kb.how_inline(registered, TERMS_URL, PRIVACY_URL),
    )


async def go_new(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """“Start bidding” button: jump to New Bids."""
    await update.callback_query.answer()
    await browse.show(update, context, "new")

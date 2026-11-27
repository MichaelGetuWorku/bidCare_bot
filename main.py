"""BIDCare bot entry point. Run: python bidcare_bot.py (BOT_TOKEN must be set)."""
import logging
import os

from telegram.ext import Application, CallbackQueryHandler, CommandHandler, MessageHandler, filters

import browse
import keyboards as kb

from concurrency import PerUserProcessor
from handlers import place_bid, register
from handlers.account_settings import account_settings
from handlers.auction_history import view_history
from handlers.deposit import deposit, deposit_demo
from handlers.dev_tools import sticker_id
from handlers.draws import draws_back, draws_menu, show_past, show_upcoming
from handlers.how_it_works import go_new, how_it_works
from handlers.my_bids import my_bids
from handlers.new_bids import new_bids
from handlers.orders import view_orders
from handlers.profile import profile, profile_back
from handlers.start import help_cmd, start, unknown

from dotenv import load_dotenv

load_dotenv()


logging.basicConfig(format="%(asctime)s %(name)s %(levelname)s: %(message)s", level=logging.INFO)


def main() -> None:
    token = os.environ.get("BOT_TOKEN")
    if not token:
        raise SystemExit("Set the BOT_TOKEN environment variable first.")

    # Many users at once; each user's own taps stay in order.
    app = Application.builder().token(token).concurrent_updates(PerUserProcessor(256)).build()

    app.add_handler(register.get_handler())    # first, so it owns the Register button
    app.add_handler(place_bid.get_handler())   # bidding flow
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))

    # Main menu buttons
    app.add_handler(MessageHandler(filters.Regex(f"^{kb.PROFILE}$"), profile))
    app.add_handler(MessageHandler(filters.Regex(f"^{kb.MY_BIDS}$"), my_bids))
    app.add_handler(MessageHandler(filters.Regex(f"^{kb.NEW_BIDS}$"), new_bids))
    app.add_handler(MessageHandler(filters.Regex(f"^{kb.DRAWS}$"), draws_menu))
    app.add_handler(MessageHandler(filters.Regex(f"^{kb.HOW_IT_WORKS}$"), how_it_works))
    app.add_handler(CallbackQueryHandler(go_new, pattern=f"^{kb.CB_GO_NEW}$"))

    # Buttons under the profile page
    app.add_handler(CallbackQueryHandler(view_orders, pattern=f"^{kb.CB_ORDERS}$"))
    app.add_handler(CallbackQueryHandler(view_history, pattern=f"^{kb.CB_HISTORY}$"))
    app.add_handler(CallbackQueryHandler(account_settings, pattern=f"^{kb.CB_SETTINGS}$"))
    app.add_handler(CallbackQueryHandler(deposit, pattern=f"^{kb.CB_DEPOSIT}$"))
    app.add_handler(CallbackQueryHandler(deposit_demo, pattern=f"^{kb.CB_DEPOSIT_DEMO}$"))
    app.add_handler(CallbackQueryHandler(profile_back, pattern=f"^{kb.CB_BACK}$"))

    # Draws menu
    app.add_handler(CallbackQueryHandler(show_past, pattern=f"^{kb.CB_DRAWS_PAST}$"))
    app.add_handler(CallbackQueryHandler(show_upcoming, pattern=f"^{kb.CB_DRAWS_UP}$"))
    app.add_handler(CallbackQueryHandler(draws_back, pattern=f"^{kb.CB_DRAWS_BACK}$"))

    # Paginated card views (New Bids, My Bids, Past draws, Upcoming draws)
    app.add_handler(CallbackQueryHandler(browse.change_page, pattern=f"^{kb.CB_PG}"))
    app.add_handler(CallbackQueryHandler(browse.refresh, pattern=f"^{kb.CB_RF}"))
    app.add_handler(CallbackQueryHandler(browse.noop, pattern=f"^{kb.CB_NOOP}$"))

    app.add_handler(MessageHandler(filters.Sticker.ALL, sticker_id))  # dev helper (DEV_MODE=1)

    # Catch-all (must be last): tidies up anything that isn't a menu button.
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, unknown))

    logging.info("BIDCare is running. Press Ctrl+C to stop.")
    app.run_polling()


if __name__ == "__main__":
    main()

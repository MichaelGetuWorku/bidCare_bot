"""AdisBeauty bot entry point. Run: python bidcare_bot.py (BOT_TOKEN must be set)."""
import logging
import os

from telegram.ext import Application, CallbackQueryHandler, CommandHandler, MessageHandler, filters

import backend_client
import browse
import i18n
import notifier
import keyboards as kb
from concurrency import PerUserProcessor
from handlers import place_bid, register
from handlers.account_settings import account_settings
from handlers.auction_history import view_history
from handlers import deposit as deposit_flow
from handlers.deposit import deposit, deposit_demo
from handlers.offers import ask_buy, confirm_buy, offers
from handlers.dev_tools import sticker_id
from handlers.draws import draws_back, draws_menu, show_past, show_upcoming
from handlers.how_it_works import how_it_works
from handlers.language import language_from_settings, language_menu, set_language
from handlers.my_bids import my_bids
from handlers.new_bids import new_bids
from handlers.orders import view_orders
from handlers.profile import profile, profile_back
from handlers.start import help_cmd, start, unknown
from dotenv import load_dotenv

load_dotenv()


logging.basicConfig(format="%(asctime)s %(name)s %(levelname)s: %(message)s", level=logging.INFO)

# Bottom-menu buttons. Labels are matched in every language (see i18n.py).
MENU_HANDLERS = {
    "btn_profile": profile, "btn_my_bids": my_bids, "btn_new_bids": new_bids,
    "btn_draws": draws_menu, "btn_how": how_it_works, "btn_language": language_menu,
    "btn_offers": offers,
}


async def on_startup(app: Application) -> None:
    await backend_client.log_status()  # tells you if registrations will reach the backend
    notifier.start(app)                # delivers "you won" / "result" / "extended" messages


async def on_shutdown(app: Application) -> None:
    await notifier.stop(app)


def main() -> None:
    token = os.environ.get("BOT_TOKEN")
    if not token:
        raise SystemExit("Set the BOT_TOKEN environment variable first.")

    # Many users at once; each user's own taps stay in order.
    builder = Application.builder().token(token).concurrent_updates(PerUserProcessor(256)).post_init(on_startup).post_shutdown(on_shutdown)
    # Optional: if Telegram is blocked on your network, route the bot through a proxy.
    # .env:  BOT_PROXY=http://127.0.0.1:8080   or   socks5://127.0.0.1:1080  (needs: pip install "httpx[socks]")
    proxy = os.environ.get("BOT_PROXY", "").strip()
    if proxy:
        builder = builder.proxy(proxy).get_updates_proxy(proxy)
        logging.info("Telegram requests go through the proxy from BOT_PROXY.")
    app = builder.connect_timeout(20).get_updates_connect_timeout(20).build()

    app.add_handler(register.get_handler())    # first, so it owns the Register button
    app.add_handler(deposit_flow.get_handler())  # "I sent the money": amount + receipt photo
    app.add_handler(place_bid.get_handler())   # bidding flow
    app.add_handler(CallbackQueryHandler(place_bid.stale_cart_button, pattern=r"^cart:"))
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))

    for key, handler in MENU_HANDLERS.items():
        app.add_handler(MessageHandler(filters.Regex(i18n.pattern(key)), handler))

    # Language
    app.add_handler(CallbackQueryHandler(set_language, pattern=f"^{kb.CB_LANG_PREFIX}"))
    app.add_handler(CallbackQueryHandler(language_from_settings, pattern=f"^{kb.CB_LANG_MENU}$"))

    # Buttons under the profile page
    app.add_handler(CallbackQueryHandler(view_orders, pattern=f"^{kb.CB_ORDERS}$"))
    app.add_handler(CallbackQueryHandler(view_history, pattern=f"^{kb.CB_HISTORY}$"))
    app.add_handler(CallbackQueryHandler(account_settings, pattern=f"^{kb.CB_SETTINGS}$"))
    app.add_handler(CallbackQueryHandler(deposit, pattern=f"^{kb.CB_DEPOSIT}$"))
    app.add_handler(CallbackQueryHandler(deposit_demo, pattern=f"^{kb.CB_DEPOSIT_DEMO}$"))
    app.add_handler(CallbackQueryHandler(offers, pattern=f"^{kb.CB_OFFERS}$"))
    app.add_handler(CallbackQueryHandler(ask_buy, pattern=rf"^{kb.CB_BUY}\d+$"))
    app.add_handler(CallbackQueryHandler(confirm_buy, pattern=rf"^{kb.CB_BUY_YES}\d+$"))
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

    logging.info("AdisBeauty is running. Press Ctrl+C to stop.")
    app.run_polling()


if __name__ == "__main__":
    main()

from telegram import (
    InlineKeyboardButton as Btn, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup,
)

# Main menu (bottom keyboard)
REGISTER = "📝 Register"
PROFILE = "👤 Profile"
MY_BIDS = "🎯 My Bids"
NEW_BIDS = "🆕 New Bids Available"
DRAWS = "🏆 Draws"
HOW_IT_WORKS = "ℹ️ How it works"
MENU_BUTTONS = (PROFILE, MY_BIDS, NEW_BIDS, DRAWS, HOW_IT_WORKS)

# Profile page buttons
CB_ORDERS = "orders"
CB_HISTORY = "history"
CB_SETTINGS = "settings"
CB_DEPOSIT = "deposit"
CB_BACK = "back_profile"

# Bidding
CB_BID_PREFIX = "bid:"
CB_BID_CANCEL = "bid_cancel"
CB_DEPOSIT_DEMO = "deposit_demo"

# Paginated card views (see browse.py)
CB_PG = "pg:"        # pg:<view>:<page>
CB_RF = "rf:"        # rf:<view>
CB_NOOP = "noop"

# Draws menu
CB_DRAWS_PAST = "draws:past"
CB_DRAWS_UP = "draws:upcoming"
CB_DRAWS_BACK = "draws:menu"

# How it works
CB_GO_NEW = "go:new"


def main_menu(registered: bool) -> ReplyKeyboardMarkup:
    if registered:
        rows = [[KeyboardButton(PROFILE), KeyboardButton(MY_BIDS)],
                [KeyboardButton(NEW_BIDS), KeyboardButton(DRAWS)],
                [KeyboardButton(HOW_IT_WORKS)]]
    else:
        rows = [[KeyboardButton(REGISTER)], [KeyboardButton(HOW_IT_WORKS)]]
    return ReplyKeyboardMarkup(rows, resize_keyboard=True, is_persistent=True)


def contact_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [[KeyboardButton("📱 Share my contact", request_contact=True)]],
        resize_keyboard=True, is_persistent=True,
    )


def profile_inline() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [Btn("📦 View orders", callback_data=CB_ORDERS)],
        [Btn("📜 View auction history", callback_data=CB_HISTORY)],
        [Btn("⚙️ Manage account settings", callback_data=CB_SETTINGS)],
        [Btn("💰 Deposit", callback_data=CB_DEPOSIT)],
    ])


def back_inline() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[Btn("⬅️ Back to profile", callback_data=CB_BACK)]])


def cancel_inline() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[Btn("✖️ Cancel · back to bid items", callback_data=CB_BID_CANCEL)]])


def draws_inline() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        Btn("📜 Past draws", callback_data=CB_DRAWS_PAST),
        Btn("⏳ Upcoming draws", callback_data=CB_DRAWS_UP),
    ]])


def bid_row(draw_id: int, view: str = "new") -> list:
    """`view` remembers which list the user came from, so Cancel can go back to it."""
    return [Btn("🎯 Place a bid", callback_data=f"{CB_BID_PREFIX}{draw_id}:{view}")]


def back_to_draws_row() -> list:
    return [Btn("🏆 Back to draws", callback_data=CB_DRAWS_BACK)]


def pager(key: str, page: int, total: int, extra_rows=()) -> InlineKeyboardMarkup:
    """Prev / counter / Next, then any extra button rows, then Refresh."""
    rows = [[
        Btn("⬅️ Prev", callback_data=f"{CB_PG}{key}:{page - 1}"),
        Btn(f"{page + 1} / {total}", callback_data=CB_NOOP),
        Btn("Next ➡️", callback_data=f"{CB_PG}{key}:{page + 1}"),
    ]]
    rows += list(extra_rows)
    rows.append([Btn("🔄 Refresh", callback_data=f"{CB_RF}{key}")])
    return InlineKeyboardMarkup(rows)


def retry_inline(key: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[Btn("🔄 Try again", callback_data=f"{CB_RF}{key}")]])


def how_inline(registered: bool, terms_url: str, privacy_url: str) -> InlineKeyboardMarkup:
    rows = [[Btn("📄 Terms & Conditions", url=terms_url), Btn("🔒 Privacy Policy", url=privacy_url)]]
    if registered:
        # Uses the same callback as the list "Refresh" button (rf:new), which every
        # install already handles, so no extra handler is needed.
        rows.insert(0, [Btn("🆕 Start bidding", callback_data=f"{CB_RF}new")])
    return InlineKeyboardMarkup(rows)


def low_balance_inline(view: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [Btn("💰 Deposit", callback_data=CB_DEPOSIT)],
        [Btn("⬅️ Back to bid items", callback_data=f"{CB_RF}{view}")],
    ])


def deposit_inline(demo: bool = False) -> InlineKeyboardMarkup:
    rows = [[Btn("⬅️ Back to profile", callback_data=CB_BACK)]]
    if demo:
        rows.insert(0, [Btn("🧪 Add 500 ETB test funds", callback_data=CB_DEPOSIT_DEMO)])
    return InlineKeyboardMarkup(rows)


def already_bid_inline(view: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [Btn("🎯 View my bids", callback_data=f"{CB_RF}mine")],
        [Btn("⬅️ Back to bid items", callback_data=f"{CB_RF}{view}")],
    ])

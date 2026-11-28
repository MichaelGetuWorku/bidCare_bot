from telegram import (
    InlineKeyboardButton as Btn, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup,
)

from i18n import LANG_LABELS, t

# Callback data (language independent)
CB_ORDERS = "orders"
CB_HISTORY = "history"
CB_SETTINGS = "settings"
CB_DEPOSIT = "deposit"
CB_DEPOSIT_DEMO = "deposit_demo"
CB_BACK = "back_profile"
CB_BID_PREFIX = "bid:"
CB_BID_CANCEL = "bid_cancel"
CB_PG = "pg:"        # pg:<view>:<page>
CB_RF = "rf:"        # rf:<view>
CB_NOOP = "noop"
CB_DRAWS_PAST = "draws:past"
CB_DRAWS_UP = "draws:upcoming"
CB_DRAWS_BACK = "draws:menu"
CB_LANG_MENU = "lang_menu"
CB_LANG_PREFIX = "lang:"   # lang:en / lang:am


def main_menu(registered: bool, lang: str = "en") -> ReplyKeyboardMarkup:
    if registered:
        rows = [[t("btn_profile", lang), t("btn_my_bids", lang)],
                [t("btn_new_bids", lang), t("btn_draws", lang)],
                [t("btn_how", lang)]]
    else:
        rows = [[t("btn_register", lang)], [t("btn_how", lang), t("btn_language", lang)]]
    return ReplyKeyboardMarkup([[KeyboardButton(x) for x in r] for r in rows],
                               resize_keyboard=True, is_persistent=True)


def contact_keyboard(lang: str = "en") -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [[KeyboardButton(t("btn_share", lang), request_contact=True)]],
        resize_keyboard=True, is_persistent=True,
    )


def language_inline(lang: str = "en", back: bool = False) -> InlineKeyboardMarkup:
    rows = [[Btn(LANG_LABELS["en"], callback_data=f"{CB_LANG_PREFIX}en"),
             Btn(LANG_LABELS["am"], callback_data=f"{CB_LANG_PREFIX}am")]]
    if back:
        rows.append([Btn(t("b_back_profile", lang), callback_data=CB_BACK)])
    return InlineKeyboardMarkup(rows)


def profile_inline(lang: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [Btn(t("b_orders", lang), callback_data=CB_ORDERS)],
        [Btn(t("b_history", lang), callback_data=CB_HISTORY)],
        [Btn(t("b_settings", lang), callback_data=CB_SETTINGS)],
        [Btn(t("b_deposit", lang), callback_data=CB_DEPOSIT)],
    ])


def settings_inline(lang: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [Btn(t("btn_language", lang), callback_data=CB_LANG_MENU)],
        [Btn(t("b_back_profile", lang), callback_data=CB_BACK)],
    ])


def back_inline(lang: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[Btn(t("b_back_profile", lang), callback_data=CB_BACK)]])


def cancel_inline(lang: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[Btn(t("b_cancel_bid", lang), callback_data=CB_BID_CANCEL)]])


def draws_inline(lang: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        Btn(t("b_past", lang), callback_data=CB_DRAWS_PAST),
        Btn(t("b_upcoming", lang), callback_data=CB_DRAWS_UP),
    ]])


def bid_row(draw_id: int, view: str = "new", lang: str = "en") -> list:
    """`view` remembers which list the user came from, so Cancel can go back to it."""
    return [Btn(t("b_place_bid", lang), callback_data=f"{CB_BID_PREFIX}{draw_id}:{view}")]


def back_to_draws_row(lang: str = "en") -> list:
    return [Btn(t("b_back_draws", lang), callback_data=CB_DRAWS_BACK)]


def pager(key: str, page: int, total: int, extra_rows=(), lang: str = "en") -> InlineKeyboardMarkup:
    """Prev / counter / Next, then any extra button rows, then Refresh."""
    rows = [[
        Btn(t("b_prev", lang), callback_data=f"{CB_PG}{key}:{page - 1}"),
        Btn(f"{page + 1} / {total}", callback_data=CB_NOOP),
        Btn(t("b_next", lang), callback_data=f"{CB_PG}{key}:{page + 1}"),
    ]]
    rows += list(extra_rows)
    rows.append([Btn(t("b_refresh", lang), callback_data=f"{CB_RF}{key}")])
    return InlineKeyboardMarkup(rows)


def retry_inline(key: str, lang: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[Btn(t("b_retry", lang), callback_data=f"{CB_RF}{key}")]])


def how_inline(registered: bool, terms_url: str, privacy_url: str, lang: str = "en") -> InlineKeyboardMarkup:
    rows = [[Btn(t("b_terms", lang), url=terms_url), Btn(t("b_privacy", lang), url=privacy_url)]]
    if registered:
        # Same callback as the list "Refresh" button (rf:new), already handled everywhere.
        rows.insert(0, [Btn(t("b_start_bidding", lang), callback_data=f"{CB_RF}new")])
    return InlineKeyboardMarkup(rows)


def low_balance_inline(view: str, lang: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [Btn(t("b_deposit", lang), callback_data=CB_DEPOSIT)],
        [Btn(t("b_back_items", lang), callback_data=f"{CB_RF}{view}")],
    ])


def already_bid_inline(view: str, lang: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [Btn(t("b_view_my_bids", lang), callback_data=f"{CB_RF}mine")],
        [Btn(t("b_back_items", lang), callback_data=f"{CB_RF}{view}")],
    ])


def deposit_inline(demo: bool = False, lang: str = "en") -> InlineKeyboardMarkup:
    rows = [[Btn(t("b_back_profile", lang), callback_data=CB_BACK)]]
    if demo:
        rows.insert(0, [Btn(t("b_demo_funds", lang), callback_data=CB_DEPOSIT_DEMO)])
    return InlineKeyboardMarkup(rows)

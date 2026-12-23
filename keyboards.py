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
CB_DEP_SEND = "dep_send"
CB_DEP_CANCEL = "dep_cancel"
CB_OFFERS = "offers"
CB_BUY = "buy:"          # buy:<offer id>          -> asks to confirm
CB_BUY_YES = "buyok:"    # buyok:<offer id>        -> buys
CB_BACK = "back_profile"
CB_BID_PREFIX = "bid:"
CB_BID_CANCEL = "bid_cancel"
CB_CART_ADD = "cart:add"
CB_CART_REMOVE = "cart:rm:"   # cart:rm:<amount>
CB_CART_CLEAR = "cart:clear"
CB_CART_PAY = "cart:pay"
CB_CART_BACK = "cart:back"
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
                [t("btn_offers", lang), t("btn_how", lang)]]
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
        [Btn(t("b_offers", lang), callback_data=CB_OFFERS)],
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


def cart_inline(amounts: list, total: str, left: int, lang: str = "en") -> InlineKeyboardMarkup:
    """The unpaid bids: add one, remove one, cancel all, or pay."""
    rows = []
    if left > 0:
        rows.append([Btn(t("b_cart_add", lang, left=left), callback_data=CB_CART_ADD)])
    removes = [Btn(t("b_cart_rm", lang, amount=a), callback_data=f"{CB_CART_REMOVE}{a}") for a in amounts]
    rows += [removes[i:i + 2] for i in range(0, len(removes), 2)]
    rows.append([Btn(t("b_cart_clear", lang), callback_data=CB_CART_CLEAR),
                 Btn(t("b_cart_pay", lang, total=total), callback_data=CB_CART_PAY)])
    return InlineKeyboardMarkup(rows)


def bid_done_inline(draw_id: int, view: str, left: int, lang: str = "en") -> InlineKeyboardMarkup:
    rows = []
    if left > 0:
        rows.append([Btn(t("b_bid_more", lang, left=left), callback_data=f"{CB_BID_PREFIX}{draw_id}:{view}")])
    rows.append([Btn(t("b_view_my_bids", lang), callback_data=f"{CB_RF}mine")])
    rows.append([Btn(t("b_back_items", lang), callback_data=f"{CB_RF}{view}")])
    return InlineKeyboardMarkup(rows)


def cart_back_inline(lang: str = "en") -> InlineKeyboardMarkup:
    """Under "type another amount": return to the unpaid list without losing it."""
    return InlineKeyboardMarkup([[Btn(t("b_cart_back", lang), callback_data=CB_CART_BACK)]])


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


def deposit_inline(demo: bool = False, lang: str = "en", can_send: bool = True) -> InlineKeyboardMarkup:
    rows = [[Btn(t("b_back_profile", lang), callback_data=CB_BACK)]]
    if can_send:
        rows.insert(0, [Btn(t("b_dep_sent", lang), callback_data=CB_DEP_SEND)])
    if demo:
        rows.insert(0, [Btn(t("b_demo_funds", lang), callback_data=CB_DEPOSIT_DEMO)])
    return InlineKeyboardMarkup(rows)


def orders_inline(lang: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[Btn(t("b_orders", lang), callback_data=CB_ORDERS)]])


# What the backend's announcement button "action" opens. They reuse buttons that already exist elsewhere.
ANNOUNCEMENT_ACTIONS = {
    "open_draws": f"{CB_RF}new",    # same as "Start bidding"
    "open_bids": f"{CB_RF}mine",    # the customer's own bids
    "open_wallet": CB_DEPOSIT,      # balance / deposit screen
    "open_orders": CB_ORDERS,       # what the customer won and owes
}


def announcement_inline(button: dict | None, lang: str = "en") -> InlineKeyboardMarkup | None:
    """The optional button under an announcement, or None when it has none (or is not usable)."""
    if not button:
        return None
    label = (button.get("label_am") if lang == "am" else None) or button.get("label_en")
    if not label:
        return None
    if button.get("action") == "url":
        url = button.get("url") or ""
        return InlineKeyboardMarkup([[Btn(label, url=url)]]) if url.startswith("https://") else None
    data = ANNOUNCEMENT_ACTIONS.get(button.get("action"))
    return InlineKeyboardMarkup([[Btn(label, callback_data=data)]]) if data else None


def start_bidding_inline(lang: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[Btn(t("b_start_bidding", lang), callback_data=f"{CB_RF}new")]])


def deposit_cancel_inline(lang: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[Btn(t("b_dep_cancel", lang), callback_data=CB_DEP_CANCEL)]])


def offer_buy_inline(offer_id: int, price: str, lang: str = "en") -> InlineKeyboardMarkup:
    """Under a "you did not win" message: buy the item from us at the discount."""
    return InlineKeyboardMarkup([[Btn(t("b_buy", lang, price=price), callback_data=f"{CB_BUY}{offer_id}")],
                                 [Btn(t("b_start_bidding", lang), callback_data=f"{CB_RF}new")]])


def offers_inline(offers: list[dict], lang: str = "en") -> InlineKeyboardMarkup:
    rows = [[Btn(t("b_buy", lang, price=o["price"]) + f" · {o['title'][:20]}", callback_data=f"{CB_BUY}{o['id']}")]
            for o in offers if o["state"] == "open"]
    rows.append([Btn(t("b_back_profile", lang), callback_data=CB_BACK)])
    return InlineKeyboardMarkup(rows)


def offer_confirm_inline(offer_id: int, lang: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[Btn(t("b_buy_yes", lang), callback_data=f"{CB_BUY_YES}{offer_id}")],
                                 [Btn(t("b_back_offers", lang), callback_data=CB_OFFERS)]])


def offer_low_inline(lang: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[Btn(t("b_deposit", lang), callback_data=CB_DEPOSIT)],
                                 [Btn(t("b_back_offers", lang), callback_data=CB_OFFERS)]])


def deposit_only_inline(lang: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[Btn(t("b_deposit", lang), callback_data=CB_DEPOSIT)]])

"""Delivers the backend's notifications to Telegram: "you won", "result announced", "draw extended",
and announcements from staff (text, optional photo, optional button).

How it works: the backend keeps an outbox. While the bot runs, this task asks the backend every few
seconds for messages waiting to be sent, sends them, and reports the outcome back. If the bot is
offline when a draw is settled, nothing is lost: the messages wait and go out when it starts.

Set NOTIFY_INTERVAL (seconds, default 10) to change how often the outbox is checked.
"""
import asyncio
import html
import io
import logging
import os
import re
from datetime import datetime

from telegram.constants import ParseMode
from telegram.error import BadRequest, Forbidden, RetryAfter, TelegramError

import backend_client
import catalog
import keyboards as kb
from i18n import LANGS, t

log = logging.getLogger("bidcare.notifier")


CAPTION_MAX = 1024            # Telegram's limit for a photo caption (visible characters)
_file_ids: dict[str, str] = {}  # photo link -> Telegram file_id, so each picture is downloaded and uploaded once


def _pick(p: dict, field: str, lang: str) -> str:
    """`<field>_am` for Amharic customers, falling back to English."""
    return (p.get(f"{field}_am") if lang == "am" else None) or p.get(f"{field}_en") or ""


def _announcement_text(p: dict, lang: str) -> str:
    title, body = _pick(p, "title", lang), _pick(p, "text", lang)
    parts = ([f"<b>{html.escape(title)}</b>"] if title else []) + [html.escape(body)]
    return "\n\n".join(parts)


def _visible_len(text: str) -> int:
    return len(html.unescape(re.sub(r"<[^>]+>", "", text)))


def _title(payload: dict, lang: str) -> str:
    name = payload.get("title_am") if lang == "am" and payload.get("title_am") else payload.get("title_en", "")
    return html.escape(name)


def render(n: dict):
    """(text, inline keyboard or None) for one notification, in the customer's language."""
    lang = n.get("language") if n.get("language") in LANGS else "en"
    p, kind = n["payload"], n["kind"]
    if kind == "won":
        return t("n_won", lang, title=_title(p, lang), amount=p["amount"]), kb.orders_inline(lang)
    if kind == "lost":
        text = t("n_lost", lang, title=_title(p, lang), winning=p["winning_bid"], yours=p["your_bid"])
        if p.get("offer_id"):  # second chance: buy it from us at a discount
            text += t("n_lost_offer", lang, price=p["offer_price"], list_price=p["list_price"],
                      discount=p["discount"], date=catalog.fmt_dt(datetime.fromisoformat(p["offer_expires"]), lang))
            return text, kb.offer_buy_inline(p["offer_id"], p["offer_price"], lang)
        return text, kb.start_bidding_inline(lang)
    if kind == "bids_closed":
        return t("n_closed", lang, title=_title(p, lang), count=p.get("bidders", ""),
                 date=catalog.fmt_dt(datetime.fromisoformat(p["draw_date"]), lang)), None
    if kind == "deposit_approved":
        return t("n_dep_ok", lang, amount=p["amount"], balance=p["balance"]), kb.start_bidding_inline(lang)
    if kind == "deposit_rejected":
        reason = t("n_dep_reason", lang, reason=html.escape(p["reason"])) if p.get("reason") else ""
        return t("n_dep_no", lang, amount=p["amount"], reason=reason), kb.deposit_only_inline(lang)
    if kind == "extended":
        date = catalog.fmt_dt(datetime.fromisoformat(p["new_date"]), lang)
        return t("n_extended", lang, title=_title(p, lang), yours=p["your_bid"], date=date), None
    if kind == "announcement":
        return _announcement_text(p, lang), kb.announcement_inline(p.get("button"), lang)
    raise ValueError(f"unknown notification kind {kind!r}")


async def _photo(n: dict):
    """The announcement's picture as something Telegram accepts (file_id or bytes), or None.

    Telegram's servers cannot open a link to your own computer, so the picture is downloaded here and
    uploaded. A picture that cannot be fetched must not stop the message: it is sent without it."""
    url = n["payload"].get("image") if n["kind"] == "announcement" else None
    if not url:
        return None
    if url in _file_ids:
        return _file_ids[url]
    try:
        return await catalog.resolve(url)
    except Exception as e:
        log.warning("Notification %s: photo %s could not be downloaded (%s: %s); sending the text only",
                    n.get("id"), url, type(e).__name__, e)
        return None


async def _send(bot, n: dict, text: str, markup) -> None:
    photo = await _photo(n)
    chat_id = n["telegram_id"]
    if photo is None:
        await bot.send_message(chat_id=chat_id, text=text, parse_mode=ParseMode.HTML, reply_markup=markup)
        return
    url = n["payload"]["image"]
    fits = _visible_len(text) <= CAPTION_MAX
    msg = await bot.send_photo(chat_id=chat_id, photo=photo, parse_mode=ParseMode.HTML,
                               **({"caption": text, "reply_markup": markup} if fits else {}))
    if getattr(msg, "photo", None):
        _file_ids[url] = msg.photo[-1].file_id
    if not fits:  # too long for a caption: the text (and button) follow as a normal message
        await bot.send_message(chat_id=chat_id, text=text, parse_mode=ParseMode.HTML, reply_markup=markup)


async def _send_pdf(bot, n: dict) -> None:
    """The bidders PDF that goes with a "bidding closed", "won" or "lost" message. Best effort: the text was already
    delivered, so a failure here is logged and never makes the notification repeat."""
    p = n["payload"]
    if p.get("pdf") not in ("locked", "result") or not p.get("draw_id"):
        return
    lang = n.get("language") if n.get("language") in LANGS else "en"
    try:
        data = await backend_client.draw_pdf(p["draw_id"], p["pdf"], lang)
        name = f"AdisBeauty-draw-{p['draw_id']}-{'bidders' if p['pdf'] == 'locked' else 'ranking'}.pdf"
        await bot.send_document(chat_id=n["telegram_id"], document=io.BytesIO(data), filename=name,
                                caption=t("n_pdf_" + p["pdf"], lang, title=_title(p, lang)), parse_mode=ParseMode.HTML)
    except (backend_client.BackendError, TelegramError) as e:
        log.warning("Could not send the %s PDF of draw %s to %s: %s", p["pdf"], p["draw_id"], n["telegram_id"], e)


async def _report(notification_id: int, outcome: str, error: str = "") -> None:
    try:
        await backend_client.notification_result(notification_id, outcome, error)
    except backend_client.BackendError as e:  # it will be offered again after a few minutes
        log.warning("Could not report notification %s as %s: %s", notification_id, outcome, e)


def _seconds(value) -> float:
    return value.total_seconds() if hasattr(value, "total_seconds") else float(value)


async def deliver(bot, n: dict) -> str:
    """Send one notification and report the outcome. Returns delivered | failed | retry."""
    try:
        text, markup = render(n)
    except Exception as e:  # a malformed message must never be retried forever
        log.error("Notification %s cannot be rendered: %s", n.get("id"), e)
        await _report(n["id"], "failed", f"render: {e}")
        return "failed"
    try:
        await _send(bot, n, text, markup)
    except Forbidden as e:  # the user blocked the bot (or deleted their account): nothing to retry
        outcome, error = "failed", f"Forbidden: {e}"
    except BadRequest as e:  # e.g. chat not found
        outcome, error = "failed", f"BadRequest: {e}"
    except RetryAfter as e:  # Telegram asks us to slow down
        await asyncio.sleep(min(_seconds(e.retry_after), 30))
        outcome, error = "retry", "rate limited"
    except TelegramError as e:  # network trouble etc.
        outcome, error = "retry", f"{type(e).__name__}: {e}"
    else:
        outcome, error = "delivered", ""
        await _send_pdf(bot, n)
    if outcome != "delivered":
        log.warning("Notification %s for user %s: %s (%s)", n["id"], n["telegram_id"], outcome, error)
    await _report(n["id"], outcome, error)
    return outcome


async def run(bot, interval: float = 10.0) -> None:
    log.info("Notifier running: checking the outbox every %ss", interval)
    while True:
        busy = False
        try:
            items = await backend_client.pending_notifications(50)
            busy = bool(items)
            for n in items:
                await deliver(bot, n)
                await asyncio.sleep(0.05)  # stay well under Telegram's sending limits
        except asyncio.CancelledError:
            raise
        except backend_client.BackendError as e:
            log.warning("Notifier: backend unavailable (%s); will try again", e)
        except Exception:
            log.exception("Notifier: unexpected error; will try again")
        await asyncio.sleep(1 if busy else interval)


def start(app) -> None:
    if not backend_client.enabled():
        log.warning("Notifier OFF: BACKEND_URL is not set, so winners cannot be notified.")
        return
    interval = float(os.environ.get("NOTIFY_INTERVAL", "10"))
    app.bot_data["notifier_task"] = asyncio.create_task(run(app.bot, interval))


async def stop(app) -> None:
    task = app.bot_data.pop("notifier_task", None)
    if task:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

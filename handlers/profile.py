from telegram import Update
from telegram.ext import ContextTypes

import cleanup
import keyboards as kb
import storage
from i18n import lang_of, t


def profile_text(user: dict, telegram_id: int, lang: str) -> str:
    username = f"@{user['username']}" if user.get("username") else t("prof_not_set", lang)
    return t("prof_text", lang, name=user["name"], phone=user["phone"], username=username,
             since=user["registered_at"], balance=f"{storage.get_balance(telegram_id):,.2f}",
             bids=len(user.get("bids", [])))


async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    uid, lang = update.effective_user.id, lang_of(update)
    user = storage.get_user(uid)
    if not user:
        await cleanup.send(update, context, t("need_register", lang))
        return
    await cleanup.send(update, context, profile_text(user, uid, lang), title=t("btn_profile", lang),
                       reply_markup=kb.profile_inline(lang))


async def profile_back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    uid, lang = update.effective_user.id, lang_of(update)
    user = storage.get_user(uid)
    if user:
        await cleanup.edit(update, profile_text(user, uid, lang), kb.profile_inline(lang))

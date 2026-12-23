from telegram import Update
from telegram.ext import ContextTypes

import cleanup
import data_source
import keyboards as kb
from i18n import lang_of, t


def profile_text(p: dict, lang: str) -> str:
    username = f"@{p['username']}" if p.get("username") else t("prof_not_set", lang)
    return t("prof_text", lang, name=p["name"], phone=p["phone"], username=username,
             since=p["registered_at"], balance=f"{p['balance']:,.2f}", bids=p["bids_count"])


async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang = lang_of(update)
    try:
        p = await data_source.get_profile(update.effective_user.id)
    except data_source.ServiceUnavailable:
        await cleanup.send(update, context, t("err_service", lang))
        return
    if not p:
        await cleanup.send(update, context, t("need_register", lang))
        return
    await cleanup.send(update, context, profile_text(p, lang), title=t("btn_profile", lang),
                       reply_markup=kb.profile_inline(lang))


async def profile_back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang = lang_of(update)
    try:
        p = await data_source.get_profile(update.effective_user.id)
    except data_source.ServiceUnavailable:
        await update.callback_query.answer(t("err_service", lang), show_alert=True)
        return
    if p:
        await cleanup.edit(update, profile_text(p, lang), kb.profile_inline(lang))

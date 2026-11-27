"""Reusable loading indicator for any slow task.

    async with Loading(update, context, "Fetching available bids"):
        data = await slow_call()

Shows an animated progress message (and an optional sticker), then removes
both when the block ends, even if it raised an error.

To use a Telegram sticker, set the LOADING_STICKER environment variable to a
sticker file_id (send a sticker to the bot with DEV_MODE=1 to get its id).
"""
import asyncio
import logging
import os
import time

from telegram import Update
from telegram.constants import ChatAction
from telegram.error import TelegramError
from telegram.ext import ContextTypes

log = logging.getLogger("bidcare.loading")
DEFAULT_STICKER = os.environ.get("LOADING_STICKER")
_BAR = 6


class Loading:
    def __init__(self, update: Update, context: ContextTypes.DEFAULT_TYPE, text: str = "Loading",
                 sticker_id: str | None = DEFAULT_STICKER, action: str = ChatAction.UPLOAD_PHOTO,
                 min_seconds: float = 0.8):
        self.update, self.context, self.text = update, context, text
        self.sticker_id, self.action, self.min_seconds = sticker_id, action, min_seconds
        self._sticker = self._msg = self._task = None
        self._started = 0.0

    def _frame(self, i: int) -> str:
        filled = i % (_BAR + 1)
        return f"⏳ {self.text}\n{'▰' * filled}{'▱' * (_BAR - filled)}"

    async def __aenter__(self) -> "Loading":
        chat = self.update.effective_chat
        self._started = time.monotonic()
        try:
            await chat.send_action(self.action)
        except TelegramError:
            pass
        if self.sticker_id:
            try:
                self._sticker = await chat.send_sticker(self.sticker_id)
            except TelegramError as e:
                log.warning("Loading sticker failed, using text only: %s", e)
        self._msg = await chat.send_message(self._frame(0))
        self._task = asyncio.create_task(self._animate())
        return self

    async def _animate(self) -> None:
        i = 0
        while True:
            await asyncio.sleep(1.0)
            i += 1
            try:
                await self._msg.edit_text(self._frame(i))
            except TelegramError:
                pass

    async def __aexit__(self, exc_type, exc, tb) -> bool:
        self._task.cancel()
        try:
            await self._task
        except asyncio.CancelledError:
            pass
        wait = self.min_seconds - (time.monotonic() - self._started)
        if wait > 0:
            await asyncio.sleep(wait)  # avoid a flash when the task is instant
        for m in (self._sticker, self._msg):
            if m:
                try:
                    await m.delete()
                except TelegramError:
                    pass
        return False  # never swallow errors

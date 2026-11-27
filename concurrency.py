"""Handle many users at the same time, but each user's updates in order.

By default python-telegram-bot handles ONE update at a time for the whole bot,
so a slow action from one user (e.g. loading items) makes everyone wait.
This processor runs different users in parallel, while a single user's taps
are still handled one after another (so double-taps can't race each other).
"""
import asyncio
import weakref

from telegram.ext import BaseUpdateProcessor


class PerUserProcessor(BaseUpdateProcessor):
    def __init__(self, max_concurrent_updates: int = 256):
        super().__init__(max_concurrent_updates)
        self._locks: "weakref.WeakValueDictionary[int, asyncio.Lock]" = weakref.WeakValueDictionary()

    async def initialize(self) -> None:
        pass

    async def shutdown(self) -> None:
        pass

    async def do_process_update(self, update, coroutine) -> None:
        user = update.effective_user
        key = user.id if user else 0
        lock = self._locks.get(key)
        if lock is None:
            lock = self._locks[key] = asyncio.Lock()
        async with lock:  # same user: in order. different users: in parallel.
            await coroutine

import asyncio
import logging

logger = logging.getLogger(__name__)


class DownloadControl:
    def __init__(self) -> None:
        self._tasks: dict[int, asyncio.Task] = {}

    async def run_exclusive(self, user_id: int, coro_factory) -> None:
        await self.cancel(user_id)
        task = asyncio.create_task(coro_factory())
        self._tasks[user_id] = task
        try:
            await task
        finally:
            if self._tasks.get(user_id) is task:
                del self._tasks[user_id]

    async def cancel(self, user_id: int) -> None:
        task = self._tasks.pop(user_id, None)
        if not task or task.done():
            return
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        except Exception:
            logger.debug("Download task ended with error during cancel", exc_info=True)


download_control = DownloadControl()

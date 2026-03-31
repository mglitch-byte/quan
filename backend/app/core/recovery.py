from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable


async def supervise_forever(
    name: str,
    runner: Callable[[], Awaitable[None]],
    logger: logging.Logger,
    base_delay: float = 1.0,
    max_delay: float = 20.0,
) -> None:
    delay = base_delay
    while True:
        try:
            await runner()
            delay = base_delay
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Recovered from task failure in %s; retrying in %.1fs", name, delay)
            await asyncio.sleep(delay)
            delay = min(delay * 2, max_delay)


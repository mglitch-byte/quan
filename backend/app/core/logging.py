from __future__ import annotations

import logging


def configure_logging(environment: str) -> None:
    level = logging.DEBUG if environment.lower() == "development" else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    for logger_name in ("aiohttp.access", "uvicorn.access"):
        logging.getLogger(logger_name).setLevel(logging.WARNING)


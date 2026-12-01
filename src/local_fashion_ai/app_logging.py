"""Console logging for application lifecycle events."""

import logging
from enum import StrEnum
from typing import TextIO


class AppEvent(StrEnum):
    CONFIGURATION_VALIDATED = "configuration validated"
    INVALID_CONFIGURATION = "configuration invalid"


def configure_logging(level: str, *, stream: TextIO | None = None) -> logging.Logger:
    """Configure the application console handler without touching the root logger."""
    logger = logging.getLogger("local_fashion_ai")
    logger.setLevel(level)
    logger.propagate = False
    for handler in logger.handlers[:]:
        if handler.name == "local_fashion_ai.console":
            logger.removeHandler(handler)
            handler.close()

    console = logging.StreamHandler(stream)
    console.set_name("local_fashion_ai.console")
    console.setFormatter(logging.Formatter("%(levelname)s %(name)s %(message)s"))
    logger.addHandler(console)
    return logger


def log_event(logger: logging.Logger, level: int, event: AppEvent) -> None:
    """Write a fixed event without job, image or configuration data."""
    if not isinstance(event, AppEvent):
        raise TypeError("Expected an application event.")
    logger.log(level, event.value)

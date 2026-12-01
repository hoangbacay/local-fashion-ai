"""Validate the foundation configuration from a source checkout."""

import logging

from local_fashion_ai.app_logging import AppEvent, configure_logging, log_event
from local_fashion_ai.settings import ConfigurationError, Settings


def main() -> int:
    try:
        settings = Settings.from_environment()
    except ConfigurationError:
        logger = configure_logging("ERROR")
        log_event(logger, logging.ERROR, AppEvent.INVALID_CONFIGURATION)
        return 2

    logger = configure_logging(settings.log_level)
    log_event(logger, logging.INFO, AppEvent.CONFIGURATION_VALIDATED)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

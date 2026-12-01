import io
import logging
import os
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

from local_fashion_ai.__main__ import main
from local_fashion_ai.app_logging import AppEvent, configure_logging, log_event


class AppLoggingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.logger = logging.getLogger("local_fashion_ai")
        self.addCleanup(self.restore_logger, self.logger.level, self.logger.propagate)

    def restore_logger(self, level: int, propagate: bool) -> None:
        for handler in self.logger.handlers[:]:
            if handler.name == "local_fashion_ai.console":
                self.logger.removeHandler(handler)
                handler.close()
        self.logger.setLevel(level)
        self.logger.propagate = propagate

    def test_reconfiguration_writes_one_record_and_leaves_root_untouched(self) -> None:
        root = logging.getLogger()
        original_root = (root.level, tuple(root.handlers))
        old_stream = io.StringIO()
        stream = io.StringIO()
        configure_logging("DEBUG", stream=old_stream)
        logger = configure_logging("INFO", stream=stream)

        log_event(logger, logging.INFO, AppEvent.CONFIGURATION_VALIDATED)

        self.assertEqual(old_stream.getvalue(), "")
        self.assertEqual(stream.getvalue(), "INFO local_fashion_ai configuration validated\n")
        self.assertEqual((root.level, tuple(root.handlers)), original_root)
        self.assertFalse(logger.propagate)

    def test_log_level_filters_events(self) -> None:
        stream = io.StringIO()
        logger = configure_logging("WARNING", stream=stream)
        log_event(logger, logging.INFO, AppEvent.CONFIGURATION_VALIDATED)
        self.assertEqual(stream.getvalue(), "")

    def test_log_event_rejects_arbitrary_strings(self) -> None:
        stream = io.StringIO()
        logger = configure_logging("INFO", stream=stream)
        with self.assertRaisesRegex(TypeError, "^Expected an application event"):
            log_event(logger, logging.INFO, "private payload")
        self.assertEqual(stream.getvalue(), "")

    def test_main_reports_valid_configuration(self) -> None:
        stream = io.StringIO()
        with patch.dict(os.environ, {"LFA_ENGINE_PORT": "8188", "LFA_LOG_LEVEL": "INFO"}):
            with redirect_stderr(stream):
                self.assertEqual(main(), 0)
        self.assertEqual(stream.getvalue(), "INFO local_fashion_ai configuration validated\n")

    def test_main_returns_nonzero_without_logging_invalid_value(self) -> None:
        stream = io.StringIO()
        with patch.dict(os.environ, {"LFA_ENGINE_PORT": "secret-looking-value"}):
            with redirect_stderr(stream):
                self.assertEqual(main(), 2)
        self.assertEqual(stream.getvalue(), "ERROR local_fashion_ai configuration invalid\n")

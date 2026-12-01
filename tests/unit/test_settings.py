import os
import unittest
from unittest.mock import patch

from local_fashion_ai.settings import ConfigurationError, Settings


class SettingsTests(unittest.TestCase):
    def test_defaults_are_local(self) -> None:
        settings = Settings.from_environment({})
        self.assertEqual(settings.engine_url, "http://127.0.0.1:8188")
        self.assertEqual(settings.log_level, "INFO")

    def test_supported_overrides_keep_the_host_fixed(self) -> None:
        settings = Settings.from_environment(
            {
                "LFA_ENGINE_PORT": "65535",
                "LFA_LOG_LEVEL": "WARNING",
                "LFA_ENGINE_URL": "http://example.invalid:8188",
            }
        )
        self.assertEqual(settings.engine_url, "http://127.0.0.1:65535")
        self.assertEqual(settings.log_level, "WARNING")

    def test_invalid_environment_ports_are_rejected_without_values(self) -> None:
        for port in ("", "0", "65536", "-1", "1.5", " 8188", "１２３", "9" * 5000, "private"):
            with self.subTest(port=port[:10]):
                with self.assertRaisesRegex(ConfigurationError, "^LFA_ENGINE_PORT") as error:
                    Settings.from_environment({"LFA_ENGINE_PORT": port})
                self.assertNotIn("private", str(error.exception))

    def test_direct_instantiation_validates_types_and_bounds(self) -> None:
        class DerivedInt(int):
            pass

        for port in (True, 8188.5, 0, 65536, DerivedInt(8188)):
            with self.subTest(port=port):
                with self.assertRaises(ConfigurationError):
                    Settings(engine_port=port)
        self.assertEqual(Settings(engine_port=1).engine_url, "http://127.0.0.1:1")

    def test_invalid_log_level_is_rejected_without_value(self) -> None:
        with self.assertRaisesRegex(ConfigurationError, "^LFA_LOG_LEVEL") as error:
            Settings.from_environment({"LFA_LOG_LEVEL": "private"})
        self.assertNotIn("private", str(error.exception))

    def test_default_environment_read_and_explicit_empty_mapping(self) -> None:
        with patch.dict(os.environ, {"LFA_ENGINE_PORT": "9000", "LFA_LOG_LEVEL": "DEBUG"}):
            self.assertEqual(Settings.from_environment().engine_port, 9000)
            self.assertEqual(Settings.from_environment({}).engine_port, 8188)

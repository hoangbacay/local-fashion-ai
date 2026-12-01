import unittest

from local_fashion_ai.backend import BackendError, Color, Preset
from local_fashion_ai.engines.base import JobStatus
from local_fashion_ai.ui_state import Language, controls_for, parse_options, status_text


class UIStateTests(unittest.TestCase):
    def test_uses_stable_choices_and_exact_seed(self) -> None:
        maximum = 2**64 - 1
        options = parse_options("CASUAL", "WHITE", str(maximum))
        self.assertIs(options.preset, Preset.CASUAL)
        self.assertIs(options.color, Color.WHITE)
        self.assertEqual(options.seed, maximum)

    def test_invalid_choices_and_non_decimal_seeds_are_rejected(self) -> None:
        for args in (
            ("arbitrary prompt", "WHITE", "0"),
            ("CASUAL", "unknown", "0"),
            ("CASUAL", "WHITE", "-1"),
            ("CASUAL", "WHITE", "１"),
            ("CASUAL", "WHITE", str(2**64)),
            ("CASUAL", "WHITE", "1e3"),
            ("CASUAL", "WHITE", "9" * 300),
        ):
            with self.subTest(args=args), self.assertRaises(BackendError):
                parse_options(*args)

    def test_actions_fail_closed_without_readiness(self) -> None:
        for status in (None, *JobStatus):
            with self.subTest(status=status):
                controls = controls_for(status, has_valid_inputs=True, has_valid_result=True)
                self.assertFalse(controls.generate or controls.cancel or controls.download)

    def test_active_job_and_download_state(self) -> None:
        self.assertTrue(controls_for(None, verified=True, has_valid_inputs=True).generate)
        running = controls_for(JobStatus.RUNNING, verified=True, has_valid_inputs=True)
        self.assertTrue(running.cancel)
        self.assertFalse(running.generate or running.download)
        self.assertFalse(controls_for(JobStatus.SUCCEEDED, verified=True).download)
        self.assertTrue(
            controls_for(JobStatus.SUCCEEDED, verified=True, has_valid_result=True).download
        )

    def test_status_output_supports_vietnamese_and_english(self) -> None:
        self.assertEqual(status_text(Language.VI, None, verified=True), "Sẵn sàng")
        self.assertIn("Chưa xác minh", status_text(Language.VI, None, verified=False))
        self.assertIn("pending", status_text(Language.EN, JobStatus.SUCCEEDED, verified=False))
        self.assertEqual(status_text(Language.EN, JobStatus.PENDING, verified=True), "Queued")

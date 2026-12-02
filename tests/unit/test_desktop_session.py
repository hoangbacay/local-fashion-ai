import time
import unittest
from collections.abc import Callable
from pathlib import Path
from threading import Event, get_ident
from unittest.mock import Mock, patch

from local_fashion_ai.backend import Color, FashionController, FashionOptions, Preset
from local_fashion_ai.desktop_session import DesktopSession, Preview, Stroke
from local_fashion_ai.engines.base import EngineTimeoutError, JobStatus

SOURCE_PATH = Path("synthetic-source.png")
EXPORT_PATH = Path("synthetic-result.png")
OPTIONS = FashionOptions(Preset.OFFICE, Color.BLUE, 13)
STROKES = (Stroke(((18, 20), (19, 21)), 3),)
SOURCE_DATA = b"synthetic source"
MASK_DATA = b"synthetic mask"
RESULT_DATA = b"synthetic result"
SOURCE_SIZE = (128, 96)
SOURCE_PREVIEW = Preview(b"synthetic source preview", 64, 48)
RESULT_PREVIEW = Preview(b"synthetic result preview", 64, 48)
JOB_ID = "owned-test-job"


class DesktopSessionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.backend = Mock(spec=FashionController)
        self.backend.start.return_value = JOB_ID
        self.backend.status.return_value = JobStatus.SUCCEEDED
        self.backend.result.return_value = RESULT_DATA
        self.backend.cancel.return_value = False
        self.load_source = self.stub(
            "_load_source", (SOURCE_DATA, SOURCE_SIZE, SOURCE_PREVIEW)
        )
        self.encode_mask = self.stub("_encode_mask", MASK_DATA)
        self.render_preview = self.stub("_render_preview", RESULT_PREVIEW)
        self.write_export = self.stub("_write_export", None)

    def stub(self, name: str, result: object) -> Mock:
        stub = patch(f"local_fashion_ai.desktop_session.{name}", return_value=result)
        self.addCleanup(stub.stop)
        return stub.start()

    def wait_for(self, session: DesktopSession, condition: Callable[[], bool]) -> None:
        deadline = time.monotonic() + 3
        rest = Event()
        while time.monotonic() < deadline:
            session.poll()
            if condition():
                return
            rest.wait(0.005)
        self.fail("Desktop worker did not complete within the test deadline.")

    def open_source(self, session: DesktopSession) -> None:
        self.assertTrue(session.open_source(SOURCE_PATH))
        self.wait_for(session, lambda: not session.busy and session.source == SOURCE_PREVIEW)

    def test_default_session_allows_source_view_but_no_unverified_job(self) -> None:
        session = DesktopSession(self.backend)
        self.assertFalse(session.verified)
        self.open_source(session)
        self.assertFalse(session.generate(STROKES, OPTIONS, permission_confirmed=True))
        self.assertFalse(session.cancel())
        self.assertFalse(session.export_result(EXPORT_PATH))
        self.assertIsNone(session.status)
        self.backend.start.assert_not_called()
        self.encode_mask.assert_not_called()
        self.write_export.assert_not_called()

    def test_worker_keeps_ui_responsive_and_serializes_submission(self) -> None:
        session = DesktopSession(self.backend, verified=True)
        self.open_source(session)
        started = Event()
        release = Event()

        def controlled_start(*_args, **_options) -> str:
            self.assertNotEqual(get_ident(), ui_thread)
            started.set()
            if not release.wait(3):
                raise AssertionError("Test did not release the worker.")
            return JOB_ID

        ui_thread = get_ident()
        self.backend.start.side_effect = controlled_start
        try:
            self.assertTrue(session.generate(STROKES, OPTIONS, permission_confirmed=True))
            self.assertTrue(started.wait(3))
            session.poll()
            self.assertTrue(session.busy)
            self.assertFalse(session.generate(STROKES, OPTIONS, permission_confirmed=True))
            self.assertFalse(session.open_source(SOURCE_PATH))
            self.assertFalse(session.export_result(EXPORT_PATH))
            self.backend.status.assert_not_called()
            self.backend.result.assert_not_called()
            self.assertIsNone(session.result_preview)
        finally:
            release.set()

        self.wait_for(
            session, lambda: not session.busy and session.result_preview == RESULT_PREVIEW
        )
        self.assertIs(session.status, JobStatus.SUCCEEDED)
        self.encode_mask.assert_called_once_with(SOURCE_SIZE, SOURCE_PREVIEW, STROKES)
        self.backend.start.assert_called_once_with(
            SOURCE_DATA, MASK_DATA, OPTIONS, permission_confirmed=True
        )
        self.backend.result.assert_called_once_with(JOB_ID)
        self.render_preview.assert_called_once_with(RESULT_DATA)
        self.assertTrue(session.export_result(EXPORT_PATH))
        self.wait_for(session, lambda: not session.busy and self.write_export.called)
        self.write_export.assert_called_once_with(EXPORT_PATH, RESULT_DATA)

    def test_uncertain_submit_reconciles_owned_id_without_resubmitting(self) -> None:
        session = DesktopSession(self.backend, verified=True)
        self.open_source(session)
        error = EngineTimeoutError("synthetic transport timeout")
        error.job_id = JOB_ID
        self.backend.start.side_effect = error

        self.assertTrue(session.generate(STROKES, OPTIONS, permission_confirmed=True))
        self.wait_for(
            session, lambda: not session.busy and session.result_preview == RESULT_PREVIEW
        )
        self.backend.start.assert_called_once()
        self.backend.result.assert_called_once_with(JOB_ID)
        self.assertTrue(self.backend.status.called)
        for call in self.backend.status.call_args_list:
            self.assertEqual(call.args, (JOB_ID,))

    def test_running_cancel_requires_authoritative_backend_status(self) -> None:
        session = DesktopSession(self.backend, verified=True)
        self.open_source(session)
        cancellation_confirmed = Event()
        self.backend.status.side_effect = lambda _job: (
            JobStatus.CANCELLED if cancellation_confirmed.is_set() else JobStatus.RUNNING
        )

        self.assertTrue(session.generate(STROKES, OPTIONS, permission_confirmed=True))
        self.wait_for(session, lambda: not session.busy and session.status is JobStatus.RUNNING)
        self.assertTrue(session.cancel())
        self.wait_for(session, lambda: not session.busy and self.backend.cancel.called)
        self.assertIs(session.status, JobStatus.RUNNING)
        self.backend.cancel.assert_called_once_with(JOB_ID)
        self.assertFalse(session.generate(STROKES, OPTIONS, permission_confirmed=True))
        self.assertFalse(session.export_result(EXPORT_PATH))

        cancellation_confirmed.set()
        self.wait_for(session, lambda: not session.busy and session.status is JobStatus.CANCELLED)
        self.backend.result.assert_not_called()
        self.assertIsNone(session.result_preview)

    def test_replacing_source_removes_previous_result_and_its_export(self) -> None:
        session = DesktopSession(self.backend, verified=True)
        self.open_source(session)
        self.assertTrue(session.generate(STROKES, OPTIONS, permission_confirmed=True))
        self.wait_for(
            session, lambda: not session.busy and session.result_preview == RESULT_PREVIEW
        )

        replacement = Preview(b"replacement preview", 64, 48)
        self.load_source.return_value = (b"replacement source", SOURCE_SIZE, replacement)
        self.assertTrue(session.open_source(Path("replacement.png")))
        self.wait_for(session, lambda: not session.busy and session.source == replacement)
        self.assertIsNone(session.status)
        self.assertIsNone(session.result_preview)
        self.assertFalse(session.export_result(EXPORT_PATH))
        self.write_export.assert_not_called()

    def test_worker_file_error_does_not_expose_os_path_or_leave_preview(self) -> None:
        session = DesktopSession(self.backend, verified=True)
        self.load_source.side_effect = OSError("synthetic-private-file-detail")
        self.assertTrue(session.open_source(SOURCE_PATH))
        self.wait_for(session, lambda: not session.busy and session.error is not None)
        self.assertNotIn("synthetic-private-file-detail", str(session.error))
        self.assertIsNone(session.source)
        self.assertFalse(session.generate(STROKES, OPTIONS, permission_confirmed=True))

    def test_close_while_starting_reconciles_and_cleans_only_the_late_owned_job(self) -> None:
        session = DesktopSession(self.backend, verified=True)
        self.open_source(session)
        started = Event()
        release = Event()
        cancelled = Event()

        def controlled_start(*_args, **_options) -> str:
            started.set()
            if not release.wait(3):
                raise AssertionError("Test did not release the worker.")
            return JOB_ID

        def controlled_cancel(_job: str) -> bool:
            cancelled.set()
            return True

        self.backend.start.side_effect = controlled_start
        self.backend.cancel.side_effect = controlled_cancel
        self.backend.status.side_effect = lambda _job: (
            JobStatus.CANCELLED if cancelled.is_set() else JobStatus.RUNNING
        )
        try:
            self.assertTrue(session.generate(STROKES, OPTIONS, permission_confirmed=True))
            self.assertTrue(started.wait(3))
            session.close()
            self.assertFalse(session.generate(STROKES, OPTIONS, permission_confirmed=True))
            self.assertFalse(session.open_source(SOURCE_PATH))
            self.assertFalse(session.export_result(EXPORT_PATH))
        finally:
            release.set()

        self.wait_for(session, lambda: session.closed and self.backend.cleanup.called)
        self.backend.start.assert_called_once()
        self.backend.cancel.assert_called_once_with(JOB_ID)
        self.backend.cleanup.assert_called_once_with(JOB_ID)
        self.backend.result.assert_not_called()
        self.assertIsNone(session.result_preview)

    def test_failed_result_retrieval_preserves_terminal_state_for_cleanup(self) -> None:
        session = DesktopSession(self.backend, verified=True)
        self.open_source(session)
        self.backend.result.side_effect = OSError("private result detail")
        self.assertTrue(session.generate(STROKES, OPTIONS, permission_confirmed=True))
        self.wait_for(session, lambda: session.error is not None and not session.busy)
        self.assertIs(session.status, JobStatus.SUCCEEDED)
        self.assertIsNone(session.result_preview)
        self.assertFalse(session.export_result(EXPORT_PATH))
        self.assertTrue(session.clear_result())
        self.wait_for(session, lambda: session.status is None and not session.busy)
        self.backend.cleanup.assert_called_once_with(JOB_ID)

    def test_unconfirmed_close_keeps_the_job_owned(self) -> None:
        session = DesktopSession(self.backend, verified=True)
        self.open_source(session)
        self.backend.status.return_value = JobStatus.RUNNING
        self.assertTrue(session.generate(STROKES, OPTIONS, permission_confirmed=True))
        self.wait_for(session, lambda: session.status is JobStatus.RUNNING and not session.busy)
        session.close()
        self.wait_for(session, lambda: not session.busy)
        self.assertFalse(session.closed)
        self.assertEqual(session.error, "close_failed")
        self.backend.cleanup.assert_not_called()
        self.assertTrue(session.cancel())
        self.backend.cancel.assert_called_with(JOB_ID)

    def test_expired_job_stops_polling_without_losing_cancel_ownership(self) -> None:
        now = [0.0]
        session = DesktopSession(self.backend, verified=True, job_timeout=1, clock=lambda: now[0])
        self.open_source(session)
        self.backend.status.return_value = JobStatus.RUNNING
        self.assertTrue(session.generate(STROKES, OPTIONS, permission_confirmed=True))
        self.wait_for(session, lambda: session.status is JobStatus.RUNNING and not session.busy)
        calls = self.backend.status.call_count
        now[0] = 2.0
        for _ in range(5):
            session.poll()
        self.assertEqual(session.error, "job_timeout")
        self.assertIs(session.status, JobStatus.RUNNING)
        self.assertEqual(self.backend.status.call_count, calls)
        self.assertFalse(session.generate(STROKES, OPTIONS, permission_confirmed=True))
        self.backend.cancel.return_value = True
        self.assertTrue(session.cancel())
        self.wait_for(session, lambda: session.status is JobStatus.CANCELLED and not session.busy)
        self.backend.cancel.assert_called_once_with(JOB_ID)

    def test_verified_session_requires_new_permission_for_each_job(self) -> None:
        session = DesktopSession(self.backend, verified=True)
        self.open_source(session)
        self.assertFalse(session.generate(STROKES, OPTIONS))
        self.assertEqual(session.error, "permission_required")
        self.assertFalse(session.busy)
        self.backend.start.assert_not_called()
        self.encode_mask.assert_not_called()

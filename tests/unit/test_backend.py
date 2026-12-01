import unittest
from unittest.mock import Mock

from local_fashion_ai.backend import (
    BackendError,
    BackendSettings,
    Color,
    FashionController,
    FashionOptions,
    ImageProcessor,
    PreparedImages,
    Preset,
)
from local_fashion_ai.engines.base import EngineTimeoutError, FashionEngine, JobStatus

# Opaque boundary fixtures. The imaging contract is mocked and no decoder is exercised.
PNG = b"\x89PNG\r\n\x1a\n"
MODEL = "approved.safetensors"


class FashionControllerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = Mock(spec=FashionEngine)
        self.engine.health_check.return_value = True
        self.engine.is_model_available.return_value = True
        self.engine.submit.return_value = "job-one"
        self.imaging = Mock(spec=ImageProcessor)
        self.prepared = PreparedImages(PNG + b"image", PNG + b"mask")
        self.imaging.prepare.return_value = self.prepared
        self.controller = FashionController(BackendSettings(MODEL, 1), self.engine, self.imaging)
        self.options = FashionOptions(Preset.OFFICE, Color.BLUE, 7)

    def start(self) -> str:
        return self.controller.start(b"source image", b"source mask", self.options)

    def test_configuration_and_preset_reject_unsupported_values(self) -> None:
        for name in ("", "../model.safetensors", "model.ckpt"):
            with self.subTest(name=name), self.assertRaises(BackendError):
                BackendSettings(name)
        for seed in (True, -1, 2**64):
            with self.subTest(seed=seed), self.assertRaises(BackendError):
                FashionOptions(Preset.OFFICE, Color.BLUE, seed)

    def test_invalid_input_and_unavailable_engine_fail_before_processing(self) -> None:
        with self.assertRaises(BackendError):
            self.controller.start(b"", b"mask", self.options)
        self.assertFalse(self.engine.health_check.called)
        self.engine.health_check.return_value = False
        with self.assertRaises(BackendError):
            self.start()
        self.imaging.prepare.assert_not_called()
        self.engine.submit.assert_not_called()

    def test_submission_only_passes_prepared_payload_and_curated_prompt(self) -> None:
        self.assertEqual(self.start(), "job-one")
        self.imaging.prepare.assert_called_once_with(b"source image", b"source mask")
        request = self.engine.submit.call_args.args[0]
        self.assertEqual(
            (request.model, request.prompt, request.seed), (MODEL, "blue office blazer", 7)
        )
        self.assertEqual((request.image, request.mask), (self.prepared.image, self.prepared.mask))
        with self.assertRaises(BackendError):
            self.start()
        self.engine.submit.assert_called_once()

    def test_only_owned_completed_job_can_produce_a_validated_result(self) -> None:
        job_id = self.start()
        with self.assertRaises(BackendError):
            self.controller.result("../job")
        self.engine.get_status.assert_not_called()
        self.engine.get_status.return_value = JobStatus.PENDING
        with self.assertRaises(BackendError):
            self.controller.result(job_id)
        self.engine.get_output.assert_not_called()
        self.engine.get_status.return_value = JobStatus.SUCCEEDED
        self.engine.get_output.return_value = PNG + b"generated"
        self.imaging.finalize.return_value = PNG + b"validated"
        self.assertEqual(self.controller.result(job_id), PNG + b"validated")
        self.imaging.finalize.assert_called_once_with(self.prepared, PNG + b"generated")

    def test_invalid_engine_and_imaging_outputs_are_rejected(self) -> None:
        job_id = self.start()
        self.engine.get_status.return_value = JobStatus.SUCCEEDED
        self.engine.get_output.return_value = b"not PNG"
        with self.assertRaises(BackendError):
            self.controller.result(job_id)
        self.imaging.finalize.assert_not_called()
        self.engine.get_output.return_value = PNG + b"generated"
        self.imaging.finalize.return_value = b"not PNG"
        with self.assertRaises(BackendError):
            self.controller.result(job_id)

    def test_uncertain_send_can_be_reconciled_without_resubmitting(self) -> None:
        error = EngineTimeoutError("Request timed out.")
        error.job_id = "job-one"
        self.engine.submit.side_effect = error
        with self.assertRaises(EngineTimeoutError):
            self.start()
        self.engine.get_status.return_value = JobStatus.PENDING
        self.assertEqual(self.controller.status("job-one"), JobStatus.PENDING)
        self.engine.submit.assert_called_once()

    def test_cleanup_is_idempotent_and_frees_capacity(self) -> None:
        job_id = self.start()
        self.engine.cancel.return_value = True
        self.assertTrue(self.controller.cancel(job_id))
        self.engine.cancel.assert_called_once_with(job_id)
        self.controller.cleanup(job_id)
        self.controller.cleanup(job_id)
        self.engine.cleanup.assert_called_once_with(job_id)
        self.engine.submit.return_value = "job-two"
        self.assertEqual(self.start(), "job-two")

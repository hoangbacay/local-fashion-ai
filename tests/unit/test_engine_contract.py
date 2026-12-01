import unittest
from dataclasses import FrozenInstanceError

from local_fashion_ai.engines.base import (
    EngineError,
    EngineTimeoutError,
    FashionEngine,
    InpaintingRequest,
    JobStatus,
)


class MockEngine:
    """Exercise the application-side contract with synthetic bytes and no I/O."""

    def __init__(self, *, reachable: bool = True) -> None:
        self.reachable = reachable
        self.jobs: dict[str, JobStatus] = {}
        self.sequence = 0

    def health_check(self) -> bool:
        return self.reachable

    def is_model_available(self, model: str) -> bool:
        return self.reachable and model == "synthetic-model"

    def submit(self, request: InpaintingRequest) -> str:
        if not self.reachable:
            raise EngineTimeoutError("Engine request timed out.")
        if not self.is_model_available(request.model):
            raise EngineError("Model unavailable.")
        self.sequence += 1
        job_id = f"mock-{self.sequence}"
        self.jobs[job_id] = JobStatus.PENDING
        return job_id

    def get_status(self, job_id: str) -> JobStatus:
        try:
            return self.jobs[job_id]
        except KeyError:
            raise EngineError("Job unavailable.") from None

    def get_output(self, job_id: str) -> bytes:
        if self.get_status(job_id) is not JobStatus.SUCCEEDED:
            raise EngineError("Job output unavailable.")
        return b"synthetic-result"

    def cancel(self, job_id: str) -> bool:
        if self.jobs.get(job_id) not in (JobStatus.PENDING, JobStatus.RUNNING):
            return False
        self.jobs[job_id] = JobStatus.CANCELLED
        return True

    def cleanup(self, job_id: str) -> None:
        self.jobs.pop(job_id, None)


class EngineContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.request = InpaintingRequest(
            image=b"synthetic-image",
            mask=b"synthetic-mask",
            prompt="synthetic-prompt",
            model="synthetic-model",
            seed=42,
        )

    def test_request_is_frozen_and_omits_fields_from_repr(self) -> None:
        self.assertEqual(repr(self.request), "InpaintingRequest()")
        with self.assertRaises(FrozenInstanceError):
            self.request.seed = 0

    def test_mock_success_and_repeated_cleanup(self) -> None:
        mock = MockEngine()
        engine: FashionEngine = mock
        self.assertIsInstance(mock, FashionEngine)
        self.assertTrue(engine.health_check())
        self.assertTrue(engine.is_model_available(self.request.model))
        self.assertFalse(engine.is_model_available("unknown"))
        job_id = engine.submit(self.request)
        self.assertIs(engine.get_status(job_id), JobStatus.PENDING)
        with self.assertRaisesRegex(EngineError, "^Job output unavailable"):
            engine.get_output(job_id)
        mock.jobs[job_id] = JobStatus.SUCCEEDED
        self.assertEqual(engine.get_output(job_id), b"synthetic-result")
        self.assertFalse(engine.cancel(job_id))
        engine.cleanup(job_id)
        engine.cleanup(job_id)
        with self.assertRaisesRegex(EngineError, "^Job unavailable"):
            engine.get_status(job_id)

    def test_mock_confirms_pending_cancellation_once(self) -> None:
        engine: FashionEngine = MockEngine()
        job_id = engine.submit(self.request)
        self.assertTrue(engine.cancel(job_id))
        self.assertIs(engine.get_status(job_id), JobStatus.CANCELLED)
        self.assertFalse(engine.cancel(job_id))

    def test_mock_timeout_is_an_engine_error(self) -> None:
        engine: FashionEngine = MockEngine(reachable=False)
        self.assertFalse(engine.health_check())
        with self.assertRaisesRegex(EngineError, "^Engine request timed out") as error:
            engine.submit(self.request)
        self.assertIsInstance(error.exception, EngineTimeoutError)

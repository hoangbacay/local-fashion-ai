"""Transport-independent contract for the future local inference adapter."""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol, runtime_checkable


class EngineError(RuntimeError):
    """A sanitized engine failure safe to present to the caller."""

    job_id: str | None = None


class EngineTimeoutError(EngineError):
    """The client deadline elapsed. Work may still be running in the engine."""


class JobStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class InpaintingRequest:
    """An inpainting request already validated by the caller."""

    image: bytes = field(repr=False)
    mask: bytes = field(repr=False)
    prompt: str = field(repr=False)
    model: str = field(repr=False)
    seed: int = field(repr=False)


@runtime_checkable
class FashionEngine(Protocol):
    """Operations required by the application, with engine-owned opaque job IDs."""

    def health_check(self) -> bool:
        """Return whether the engine is reachable and ready."""
        ...

    def is_model_available(self, model: str) -> bool:
        """Check whether the configured model is available to the engine."""
        ...

    def submit(self, request: InpaintingRequest) -> str:
        """Start the request. A timeout may leave the submission outcome unknown."""
        ...

    def get_status(self, job_id: str) -> JobStatus:
        """Read the state of a previously submitted job."""
        ...

    def get_output(self, job_id: str) -> bytes:
        """Return encoded image bytes after a job has succeeded."""
        ...

    def cancel(self, job_id: str) -> bool:
        """Return true only when cancellation is confirmed by the engine."""
        ...

    def cleanup(self, job_id: str) -> None:
        """Release owned job resources. Repeated cleanup of the same job is safe."""
        ...

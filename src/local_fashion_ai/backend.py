"""Model-independent fashion orchestration for validated local jobs."""

from dataclasses import dataclass, field
from enum import StrEnum
from threading import Lock
from typing import Protocol

from local_fashion_ai._image_envelope import ImageEnvelopeError, inspect_image
from local_fashion_ai.engines.base import EngineError, FashionEngine, InpaintingRequest, JobStatus


class BackendError(RuntimeError):
    """A sanitized configuration, image or job error."""


class Preset(StrEnum):
    CASUAL = "casual jacket"
    OFFICE = "office blazer"
    EVENING = "evening outfit"
    SPORT = "sportswear outfit"


class Color(StrEnum):
    BLACK = "black"
    BLUE = "blue"
    GREEN = "green"
    WHITE = "white"


@dataclass(frozen=True, slots=True)
class BackendSettings:
    model: str
    max_jobs: int = 4

    def __post_init__(self) -> None:
        if (
            not isinstance(self.model, str)
            or not 1 <= len(self.model) <= 160
            or not self.model.isascii()
            or not self.model.endswith(".safetensors")
            or not all(c.isalnum() or c in "._-" for c in self.model)
            or ".." in self.model
            or not self.model[0].isalnum()
        ):
            raise BackendError("A verified checkpoint filename is required.")
        if type(self.max_jobs) is not int or not 1 <= self.max_jobs <= 8:
            raise BackendError("Job capacity must be between 1 and 8.")


@dataclass(frozen=True, slots=True)
class FashionOptions:
    preset: Preset
    color: Color
    seed: int

    def __post_init__(self) -> None:
        if not isinstance(self.preset, Preset) or not isinstance(self.color, Color):
            raise BackendError("Unsupported fashion preset or color.")
        if type(self.seed) is not int or not 0 <= self.seed < 2**64:
            raise BackendError("Invalid seed.")


@dataclass(frozen=True, slots=True)
class PreparedImages:
    image: bytes = field(repr=False)
    mask: bytes = field(repr=False)
    source_image: bytes | None = field(default=None, repr=False)
    source_mask: bytes | None = field(default=None, repr=False)
    source_dimensions: tuple[int, int] | None = None


@dataclass(frozen=True, slots=True)
class _OwnedJob:
    prepared: PreparedImages
    dimensions: tuple[int, int]


class ImageProcessor(Protocol):
    """Trusted decoder and privacy boundary. A concrete implementation requires approval."""

    def prepare(self, image: bytes, mask: bytes) -> PreparedImages:
        """Decode and normalize aligned image and mask to bounded, metadata-free PNGs."""
        ...

    def finalize(self, source: PreparedImages, generated: bytes) -> bytes:
        """Composite and return a metadata-free PNG on the oriented source canvas."""
        ...


def _image_dimensions(
    data: bytes, *, png: bool = False, metadata_free: bool = False
) -> tuple[int, int]:
    try:
        return inspect_image(data, png=png, metadata_free=metadata_free)
    except ImageEnvelopeError as error:
        raise BackendError(str(error)) from None


class FashionController:
    """Owns the jobs of one dedicated engine, with no automatic retries or polling."""

    def __init__(
        self, settings: BackendSettings, engine: FashionEngine, imaging: ImageProcessor
    ) -> None:
        self._settings = settings
        self._engine = engine
        self._imaging = imaging
        self._jobs: dict[str, _OwnedJob] = {}
        self._lock = Lock()

    def start(
        self, image: bytes, mask: bytes, options: FashionOptions, *,
        permission_confirmed: bool = False,
    ) -> str:
        if permission_confirmed is not True:
            raise BackendError("Confirm permission to use this image before submitting a job.")
        _image_dimensions(image)
        _image_dimensions(mask)
        if not isinstance(options, FashionOptions):
            raise BackendError("Invalid fashion options.")
        with self._lock:
            if len(self._jobs) >= self._settings.max_jobs:
                raise BackendError("Job capacity reached.")
            model = self._settings.model
            if not self._engine.health_check() or not self._engine.is_model_available(model):
                raise BackendError("Local engine or verified checkpoint is unavailable.")
            prepared = self._imaging.prepare(image, mask)
            if not isinstance(prepared, PreparedImages):
                raise BackendError("Invalid prepared image pair.")
            width, height = _image_dimensions(prepared.image, png=True, metadata_free=True)
            dimensions = width, height
            if (
                not (64 <= width <= 768 and 64 <= height <= 768)
                or width % 8
                or height % 8
                or width * height > 512 * 768
            ):
                raise BackendError("Prepared image exceeds the working canvas limits.")
            if _image_dimensions(prepared.mask, png=True, metadata_free=True) != dimensions:
                raise BackendError("Prepared image and mask dimensions differ.")
            owned_job = _OwnedJob(prepared, dimensions)
            request = InpaintingRequest(
                image=prepared.image,
                mask=prepared.mask,
                model=model,
                prompt=f"{options.color.value} {options.preset.value}",
                seed=options.seed,
            )
            try:
                job_id = self._engine.submit(request)
            except EngineError as error:
                # Preserve ownership for reconciliation when the send outcome is unknown.
                if self._valid_job_id(error.job_id) and error.job_id not in self._jobs:
                    self._jobs[error.job_id] = owned_job
                raise
            if not self._valid_job_id(job_id) or job_id in self._jobs:
                raise BackendError("Engine returned an invalid or duplicate job ID.")
            self._jobs[job_id] = owned_job
            return job_id

    @staticmethod
    def _valid_job_id(job_id: str | None) -> bool:
        return (
            isinstance(job_id, str)
            and 1 <= len(job_id) <= 128
            and job_id.isascii()
            and all(c.isalnum() or c in "_-" for c in job_id)
        )

    def _owned_job(self, job_id: str) -> _OwnedJob:
        if not self._valid_job_id(job_id) or job_id not in self._jobs:
            raise BackendError("Unknown job.")
        return self._jobs[job_id]

    def status(self, job_id: str) -> JobStatus:
        with self._lock:
            self._owned_job(job_id)
            return self._engine.get_status(job_id)

    def cancel(self, job_id: str) -> bool:
        with self._lock:
            self._owned_job(job_id)
            return self._engine.cancel(job_id)

    def result(self, job_id: str) -> bytes:
        with self._lock:
            owned_job = self._owned_job(job_id)
            if self._engine.get_status(job_id) is not JobStatus.SUCCEEDED:
                raise BackendError("Job has no completed output.")
            generated = self._engine.get_output(job_id)
            if _image_dimensions(generated, png=True) != owned_job.dimensions:
                raise BackendError("Generated image dimensions differ from the working canvas.")
            result = self._imaging.finalize(owned_job.prepared, generated)
            expected = owned_job.prepared.source_dimensions or owned_job.dimensions
            if _image_dimensions(result, png=True, metadata_free=True) != expected:
                raise BackendError("Final image dimensions differ from the source canvas.")
            return result

    def cleanup(self, job_id: str) -> None:
        with self._lock:
            if not self._valid_job_id(job_id) or job_id not in self._jobs:
                return
            self._engine.cleanup(job_id)
            del self._jobs[job_id]

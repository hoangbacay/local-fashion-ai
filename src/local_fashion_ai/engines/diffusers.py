"""Cloud CPU adapter for an externally verified, offline Diffusers runtime."""

import os
import signal
import stat
import subprocess
import sys
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from uuid import uuid4

from local_fashion_ai._image_envelope import _MAX_IMAGE_BYTES, ImageEnvelopeError, inspect_image
from local_fashion_ai.backend import (
    BackendError,
    BackendSettings,
    Color,
    FashionController,
    PreparedImages,
    Preset,
)
from local_fashion_ai.engines.base import EngineError, InpaintingRequest, JobStatus

_MODEL = "v1-5-pruned-emaonly.safetensors"
_WORKER = Path(__file__).with_name("_diffusers_worker.py").resolve()
_PROMPTS = frozenset(f"{color.value} {preset.value}" for color in Color for preset in Preset)
_TIMEOUT = Path("/usr/bin/timeout")


def _output(path: Path, limit: int) -> bytes:
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode) or not 1 <= info.st_size <= limit:
            raise EngineError("Invalid Diffusers worker output.")
        value = file.read(limit + 1)
        if len(value) != info.st_size:
            raise EngineError("Diffusers worker output changed while reading.")
        return value


@dataclass(frozen=True, slots=True)
class DiffusersRuntime:
    """Paths from the Cloud runtime installation and artifact verification."""

    prefix: Path
    glibc: Path
    wheel_site: Path
    artifacts: Path
    model: Path
    timeout_seconds: int = 180

    def __post_init__(self) -> None:
        for path in (self.prefix, self.glibc, self.wheel_site, self.artifacts, self.model):
            if not path.is_absolute() or ":" in str(path) or ".." in path.parts:
                raise ValueError("Diffusers requires absolute local runtime paths.")
        if type(self.timeout_seconds) is not int or not 1 <= self.timeout_seconds <= 300:
            raise ValueError("Invalid Diffusers timeout.")

    @property
    def site(self) -> Path:
        return self.prefix / "lib/python3.12/site-packages"

    def available(self) -> bool:
        return (
            sys.platform == "linux"
            and self.model.name == _MODEL
            and self.model.is_file()
            and self.site.is_dir()
            and self.wheel_site.is_dir()
            and (self.artifacts / "checker/model.safetensors").is_file()
            and (self.prefix / "bin/python3.12").is_file()
            and (self.glibc / "ld-linux-x86-64.so.2").is_file()
            and _TIMEOUT.is_file()
        )

    def launch(self, action: str, directory: Path) -> subprocess.Popen[bytes]:
        try:
            return subprocess.Popen(
                [
                    str(_TIMEOUT), "--kill-after=2", str(self.timeout_seconds),
                    str(self.glibc / "ld-linux-x86-64.so.2"),
                    "--library-path", f"{self.glibc}:{self.prefix / 'lib'}",
                    str(self.prefix / "bin/python3.12"), "-I", "-S", "-B", str(_WORKER),
                    action, str(self.site), str(self.wheel_site), str(self.artifacts),
                    str(self.model), str(directory),
                ],
                cwd=directory,
                env={
                    "HOME": str(directory),
                    "TMPDIR": str(directory),
                    "XDG_CACHE_HOME": str(directory / "cache"),
                    "HF_HOME": str(directory / "hub"),
                    "PATH": "/usr/bin:/bin",
                    "LC_ALL": "C.UTF-8",
                    "OPENSSL_CONF": "/dev/null",
                    "OPENBLAS_NUM_THREADS": "4",
                    "OMP_NUM_THREADS": "4",
                    "HF_HUB_OFFLINE": "1",
                    "HF_HUB_DISABLE_TELEMETRY": "1",
                    "HF_HUB_DISABLE_XET": "1",
                    "TRANSFORMERS_OFFLINE": "1",
                    "DIFFUSERS_OFFLINE": "1",
                    "USE_HUB_KERNELS": "NO",
                    "TOKENIZERS_PARALLELISM": "false",
                },
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                close_fds=True, start_new_session=True,
            )
        except OSError:
            raise EngineError("Unable to start the isolated Diffusers worker.") from None

    def check_final(self, png: bytes) -> None:
        with TemporaryDirectory(prefix="lfa-check-") as job:
            directory = Path(job)
            (directory / "image.png").write_bytes(png)
            process = self.launch("check", directory)
            try:
                code = process.wait(timeout=self.timeout_seconds + 3)
            except subprocess.TimeoutExpired:
                _stop_worker(process)
                raise BackendError("The final image safety check timed out.") from None
            if code != 0 or not _clear_verdict(directory, png):
                raise BackendError("The final image did not pass the content safety check.")


def _clear_verdict(directory: Path, png: bytes) -> bool:
    try:
        return _output(directory / "clear.sha256", 64) == sha256(png).hexdigest().encode("ascii")
    except (OSError, EngineError):
        return False


def _stop_worker(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is None:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        raise EngineError("Diffusers worker shutdown is pending.") from None


@dataclass(slots=True)
class _Job:
    id: str
    directory: TemporaryDirectory
    process: subprocess.Popen[bytes]
    cancelled: bool = False

    @property
    def status(self) -> JobStatus:
        if self.cancelled:
            return JobStatus.CANCELLED
        code = self.process.poll()
        if code is None:
            return JobStatus.RUNNING
        return JobStatus.SUCCEEDED if code == 0 else JobStatus.FAILED

class DiffusersEngine:
    """One isolated CPU job with bounded execution and no retained input after cleanup."""

    def __init__(self, runtime: DiffusersRuntime) -> None:
        self._runtime = runtime
        self._job: _Job | None = None
        self._lock = Lock()

    def health_check(self) -> bool:
        return self._runtime.available()

    def is_model_available(self, model: str) -> bool:
        return model == _MODEL and self.health_check()

    def submit(self, request: InpaintingRequest) -> str:
        try:
            sizes = [
                inspect_image(value, png=True, metadata_free=True)
                for value in (request.image, request.mask)
            ]
        except ImageEnvelopeError:
            raise EngineError("Diffusers requires normalized image and mask PNGs.") from None
        if (
            not self.is_model_available(request.model)
            or request.prompt not in _PROMPTS
            or type(request.seed) is not int
            or not 0 <= request.seed < 2**64
            or sizes != [(512, 512), (512, 512)]
        ):
            raise EngineError("Invalid request for the verified Diffusers CPU profile.")
        with self._lock:
            if self._job is not None:
                raise EngineError("Diffusers already owns a job.")
            directory = TemporaryDirectory(prefix="lfa-inpaint-")
            path = Path(directory.name)
            try:
                (path / "image.png").write_bytes(request.image)
                (path / "mask.png").write_bytes(request.mask)
                (path / "prompt.txt").write_text(request.prompt, encoding="ascii")
                (path / "seed.txt").write_text(str(request.seed), encoding="ascii")
                process = self._runtime.launch("inpaint", path)
            except (OSError, EngineError):
                directory.cleanup()
                raise EngineError("Unable to submit a private Diffusers job.") from None
            self._job = _Job(uuid4().hex, directory, process)
            return self._job.id

    def _owned(self, job_id: str) -> _Job:
        if self._job is None or self._job.id != job_id:
            raise EngineError("Unknown Diffusers job.")
        return self._job

    def get_status(self, job_id: str) -> JobStatus:
        with self._lock:
            return self._owned(job_id).status

    def get_output(self, job_id: str) -> bytes:
        with self._lock:
            job = self._owned(job_id)
            if job.status is not JobStatus.SUCCEEDED:
                raise EngineError("Diffusers job has no cleared image.")
            directory = Path(job.directory.name)
            try:
                png = _output(directory / "result.png", _MAX_IMAGE_BYTES)
                dimensions = inspect_image(png, png=True, metadata_free=True)
            except (OSError, ImageEnvelopeError):
                raise EngineError("Invalid Diffusers worker image.") from None
            if dimensions != (512, 512) or not _clear_verdict(directory, png):
                raise EngineError("Diffusers image did not pass the content safety check.")
            return png

    def cancel(self, job_id: str) -> bool:
        with self._lock:
            job = self._owned(job_id)
            if job.status is JobStatus.RUNNING:
                _stop_worker(job.process)
                if job.process.returncode == -signal.SIGKILL:
                    job.cancelled = True
                    job.directory.cleanup()
            return job.cancelled

    def cleanup(self, job_id: str) -> None:
        with self._lock:
            if self._job is not None and self._job.id == job_id:
                _stop_worker(self._job.process)
                self._job.directory.cleanup()
                self._job = None


class _CheckedImaging:
    def __init__(self, runtime: DiffusersRuntime) -> None:
        from local_fashion_ai.pillow_imaging import PillowImageProcessor

        self._imaging = PillowImageProcessor()
        self._runtime = runtime

    def prepare(self, image: bytes, mask: bytes) -> PreparedImages:
        return self._imaging.prepare(image, mask)

    def finalize(self, source: PreparedImages, generated: bytes) -> bytes:
        final = self._imaging.finalize(source, generated)
        self._runtime.check_final(final)
        return final


def build_cloud_controller(runtime: DiffusersRuntime) -> FashionController:
    """Use the established image preparation and certify the final composite."""
    return FashionController(
        BackendSettings(model=_MODEL, max_jobs=1),
        DiffusersEngine(runtime),
        _CheckedImaging(runtime),
    )

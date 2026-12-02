"""Bounded desktop job coordination with no dependency on a display."""

import os
import stat
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from queue import Empty, SimpleQueue
from tempfile import NamedTemporaryFile
from threading import Thread
from time import monotonic

from local_fashion_ai._image_envelope import _MAX_IMAGE_BYTES, ImageEnvelopeError, inspect_image
from local_fashion_ai.backend import BackendError, FashionController, FashionOptions
from local_fashion_ai.engines.base import EngineError, JobStatus

_ACTIVE = {JobStatus.PENDING, JobStatus.RUNNING}


@dataclass(frozen=True, slots=True)
class Preview:
    png: bytes = field(repr=False)
    width: int
    height: int


@dataclass(frozen=True, slots=True)
class Stroke:
    points: tuple[tuple[int, int], ...]
    radius: int


def _local_path(path: Path) -> Path:
    if not isinstance(path, Path) or not path.is_absolute() or ".." in path.parts:
        raise BackendError("Choose an absolute local file.")
    if os.name == "nt":
        from ctypes import windll

        # Deny UNC, device paths and mapped network drives before resolving paths.
        if ":" in path.name or path.anchor.startswith("\\\\") or (
            windll.kernel32.GetDriveTypeW(path.anchor) not in (2, 3, 6)
        ):
            raise BackendError("Select a local drive.")
        resolved_parent = path.parent.resolve(strict=True)
        if resolved_parent.anchor.startswith("\\\\") or (
            windll.kernel32.GetDriveTypeW(resolved_parent.anchor) not in (2, 3, 6)
        ):
            raise BackendError("Select a local drive.")
        return resolved_parent / path.name
    return path


def _thumbnail(image) -> Preview:
    from local_fashion_ai.pillow_imaging import _encode_png

    image.thumbnail((512, 512))
    return Preview(_encode_png(image), *image.size)


def _load_source(path: Path) -> tuple[bytes, tuple[int, int], Preview]:
    from contextlib import closing

    from local_fashion_ai.pillow_imaging import _decode

    path = _local_path(path)
    selected = path.stat(follow_symlinks=False)
    reparse_point = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    if not stat.S_ISREG(selected.st_mode) or (
        getattr(selected, "st_file_attributes", 0) & reparse_point
    ):
        raise BackendError("Choose a regular image file.")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    flags |= getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb") as file:
        info = os.fstat(file.fileno())
        if not os.path.samestat(selected, info):
            raise BackendError("The selected image changed before opening.")
        if not stat.S_ISREG(info.st_mode) or not 1 <= info.st_size <= _MAX_IMAGE_BYTES:
            raise BackendError("Invalid local image size.")
        data = file.read(_MAX_IMAGE_BYTES + 1)
    with closing(_decode(data)) as image:
        dimensions = image.size
        return data, dimensions, _thumbnail(image)


def _render_preview(data: bytes) -> Preview:
    from contextlib import closing

    from local_fashion_ai.pillow_imaging import _decode

    with closing(_decode(data, png=True)) as image:
        return _thumbnail(image)


def _encode_mask(
    dimensions: tuple[int, int], preview: Preview, strokes: tuple[Stroke, ...]
) -> bytes:
    from contextlib import closing

    from PIL import Image, ImageDraw

    from local_fashion_ai.pillow_imaging import _encode_png

    if not 1 <= len(strokes) <= 256 or sum(len(stroke.points) for stroke in strokes) > 4096:
        raise BackendError("Invalid mask size.")
    with closing(Image.new("L", (preview.width, preview.height))) as mask:
        draw = ImageDraw.Draw(mask)
        for stroke in strokes:
            if not stroke.points or not 1 <= stroke.radius <= 64:
                raise BackendError("Invalid mask stroke.")
            for x, y in stroke.points:
                if not (0 <= x < preview.width and 0 <= y < preview.height):
                    raise BackendError("Mask stroke is outside the image.")
            radius = stroke.radius
            if len(stroke.points) > 1:
                draw.line(stroke.points, fill=255, width=2 * radius, joint="curve")
            for x, y in stroke.points:
                draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=255)
        with closing(mask.resize(dimensions, Image.Resampling.NEAREST)) as source_mask:
            return _encode_png(source_mask)


def _write_export(path: Path, data: bytes) -> None:
    path = _local_path(path)
    if path.suffix.lower() != ".png":
        raise BackendError("Choose a PNG file.")
    try:
        inspect_image(data, png=True, metadata_free=True)
    except ImageEnvelopeError:
        raise BackendError("Export requires a validated PNG without metadata.") from None
    # Publish atomically without overwriting an existing file or following its symlink.
    with NamedTemporaryFile(dir=path.parent, prefix=".lfa-", delete=False) as stage:
        temp_path = Path(stage.name)
        try:
            stage.write(data)
            stage.close()
            os.link(temp_path, path)
        finally:
            temp_path.unlink(missing_ok=True)


@dataclass(frozen=True, slots=True)
class _Completion:
    action: str
    value: object = None
    error: str | None = None
    uncertain_job: str | None = None


class DesktopSession:
    """UI-thread state, with at most one worker and no automatic submit retries."""

    def __init__(
        self,
        backend: FashionController | None = None,
        *,
        verified: bool = False,
        job_timeout: float = 120,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        if not 0 < job_timeout <= 600:
            raise ValueError("Invalid job timeout.")
        self._backend = backend
        self.verified = verified and backend is not None
        self._timeout = job_timeout
        self._clock = clock
        self._mailbox: SimpleQueue[_Completion] = SimpleQueue()
        self._source_data: bytes | None = None
        self._source_dimensions: tuple[int, int] | None = None
        self._result: bytes | None = None
        self._job: str | None = None
        self._deadline = self._next_poll = 0.0
        self._suspended = self._closing = False
        self.source: Preview | None = None
        self.result_preview: Preview | None = None
        self.status: JobStatus | None = None
        self.error: str | None = None
        self.busy = self.closed = False

    def _launch(self, action: str, operation: Callable[[], object]) -> bool:
        if self.busy or self.closed:
            return False
        self.busy = True
        self.error = None

        def run() -> None:
            try:
                completion = _Completion(action, value=operation())
            except EngineError as error:
                completion = _Completion(action, error=f"{action}_failed",
                                         uncertain_job=error.job_id)
            except Exception:
                # Never pass a traceback, path or prompt to UI state.
                completion = _Completion(action, error=f"{action}_failed")
            self._mailbox.put(completion)

        Thread(target=run, name=f"lfa-{action}", daemon=True).start()
        return True

    def open_source(self, path: Path) -> bool:
        if self._closing or self.status in _ACTIVE:
            return False
        backend, job = self._backend, self._job

        def load() -> tuple[bytes, tuple[int, int], Preview]:
            source = _load_source(path)
            if backend is not None and job is not None:
                backend.cleanup(job)
            return source

        return self._launch("source", load)

    def generate(
        self, strokes: tuple[Stroke, ...], options: FashionOptions, *,
        permission_confirmed: bool = False,
    ) -> bool:
        backend, data, dimensions, preview = (
            self._backend, self._source_data, self._source_dimensions, self.source
        )
        if (
            self._closing or not self.verified or backend is None or self._job is not None
            or data is None or dimensions is None or preview is None or not strokes
        ):
            return False
        if permission_confirmed is not True:
            self.error = "permission_required"
            return False

        def submit() -> str:
            return backend.start(
                data, _encode_mask(dimensions, preview, strokes), options,
                permission_confirmed=permission_confirmed,
            )

        return self._launch("generate", submit)

    def cancel(self) -> bool:
        backend, job = self._backend, self._job
        if self._closing or backend is None or job is None or self.status not in _ACTIVE:
            return False
        def cancel_owned() -> JobStatus:
            return JobStatus.CANCELLED if backend.cancel(job) else backend.status(job)

        return self._launch("cancel", cancel_owned)

    def clear_result(self) -> bool:
        if self._closing or self.busy or self.closed or self.status in _ACTIVE:
            return False
        backend, job = self._backend, self._job
        if backend is not None and job is not None:
            return self._launch("cleanup", lambda: backend.cleanup(job))
        self._clear()
        return True

    def export_result(self, path: Path) -> bool:
        data = self._result
        if self._closing or not self.verified or data is None:
            return False
        return self._launch("export", lambda: _write_export(path, data))

    def _clear(self) -> None:
        self._job = self._result = self.result_preview = self.status = None

    def _track(self, job: str) -> None:
        self._job = job
        self.status = JobStatus.PENDING
        self._next_poll = self._clock()
        self._deadline = self._next_poll + self._timeout
        self._suspended = False

    def _consume(self, event: _Completion) -> None:
        self.busy = False
        action, value = event.action, event.value
        self.error = event.error
        if action == "close":
            if event.error:
                self._closing = False
                self._suspended = True
                return
            self._clear()
            self._source_data = self._source_dimensions = self.source = None
            self.closed = True
        elif event.error:
            if action == "generate" and event.uncertain_job:
                self._track(event.uncertain_job)
            elif action == "status":
                self._suspended = True
        elif action == "source":
            self._clear()
            self._source_data, self._source_dimensions, self.source = value
        elif action == "generate":
            if isinstance(value, str):
                self._track(value)
            else:
                self.error = "inconsistent_state"
        elif action == "status":
            self.status, self._result, self.result_preview = value
            if self.status is JobStatus.SUCCEEDED and self.result_preview is None:
                self.error = "result_failed"
        elif action == "cancel":
            # A completion race can produce SUCCEEDED here. Retrieve the result
            # using the ordinary status path while the original deadline allows it.
            if value is not JobStatus.SUCCEEDED:
                self.status = value
            self._suspended = False
        elif action == "cleanup":
            self._clear()

    def poll(self) -> None:
        try:
            self._consume(self._mailbox.get_nowait())
        except Empty:
            pass
        if self.busy or self.closed:
            return
        if self._closing:
            self._finish_close()
            return
        backend, job = self._backend, self._job
        if self._suspended or self.status not in _ACTIVE or backend is None or job is None:
            return
        now = self._clock()
        if now >= self._deadline:
            self.error = "job_timeout"
            self._suspended = True
            return
        if now < self._next_poll:
            return
        self._next_poll = now + 0.35

        def inspect() -> tuple[JobStatus, bytes | None, Preview | None]:
            status = backend.status(job)
            if status is not JobStatus.SUCCEEDED:
                return status, None, None
            try:
                result = backend.result(job)
                return status, result, _render_preview(result)
            except (BackendError, EngineError, OSError, ValueError):
                return status, None, None

        self._launch("status", inspect)

    def close(self) -> None:
        self._closing = True
        if not self.busy and not self.closed:
            self._finish_close()

    def _finish_close(self) -> None:
        backend, job = self._backend, self._job
        if backend is None or job is None:
            self._consume(_Completion("close"))
            return
        active = self.status in _ACTIVE

        def release() -> None:
            if active and not backend.cancel(job) and backend.status(job) in _ACTIVE:
                raise BackendError("Local job has not reached a terminal state.")
            backend.cleanup(job)

        self._launch("close", release)

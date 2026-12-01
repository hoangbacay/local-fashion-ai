"""Bounded loopback adapter for the ComfyUI v0.47.0 native API."""

import json
import re
from dataclasses import dataclass
from http.client import HTTPConnection, HTTPException
from struct import unpack_from
from urllib.parse import urlencode
from uuid import uuid4
from zlib import crc32

from local_fashion_ai.engines.base import (
    EngineError,
    EngineTimeoutError,
    InpaintingRequest,
    JobStatus,
)
from local_fashion_ai.settings import Settings

_VERSION = "0.47.0"
_JSON_LIMIT = 1024 * 1024
_PNG_LIMIT = 16 * 1024 * 1024
_PNG_HEADER = b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR"
_PNG_END = b"\x00\x00\x00\x00IEND\xaeB\x60\x82"
_PNG_DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
_MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,143}\.safetensors")
_OUTPUT_NAME = re.compile(r"result_[0-9]{5,12}_\.png")
_OUTPUT_NODE = "10"
_STATUSES = {
    "pending": JobStatus.PENDING,
    "in_progress": JobStatus.RUNNING,
    "completed": JobStatus.SUCCEEDED,
    "failed": JobStatus.FAILED,
    "cancelled": JobStatus.CANCELLED,
}
_TERMINAL = {JobStatus.SUCCEEDED, JobStatus.FAILED, JobStatus.CANCELLED}


def _png_dimensions(image: bytes) -> tuple[int, int]:
    # Full image decoding belongs to the imaging layer. This guards the API boundary.
    if not isinstance(image, bytes) or not 45 <= len(image) <= _PNG_LIMIT:
        raise EngineError("Invalid PNG size.")
    if not image.startswith(_PNG_HEADER) or not image.endswith(_PNG_END):
        raise EngineError("Invalid PNG boundaries.")
    width, height, depth, color, compression, filters, interlace, checksum = unpack_from(
        ">IIBBBBBI", image, 16
    )
    if (
        depth not in _PNG_DEPTHS.get(color, ())
        or compression != 0
        or filters != 0
        or interlace not in (0, 1)
        or checksum != crc32(image[12:29])
    ):
        raise EngineError("Invalid PNG header.")
    if (
        not (64 <= width <= 768 and 64 <= height <= 768)
        or width % 8
        or height % 8
        or width * height > 512 * 768
    ):
        raise EngineError("PNG dimensions exceed the supported profile.")
    chunks_end = len(image) - len(_PNG_END)
    chunk_start = 33
    found_image_data = False
    image_view = memoryview(image)
    while chunk_start < chunks_end:
        if chunks_end - chunk_start < 12:
            raise EngineError("Invalid PNG chunk boundaries.")
        length, kind = unpack_from(">I4s", image, chunk_start)
        crc_offset = chunk_start + 8 + length
        if crc_offset + 4 > chunks_end or kind in (b"IHDR", b"IEND"):
            raise EngineError("Invalid PNG chunk boundaries.")
        chunk_crc = unpack_from(">I", image, crc_offset)[0]
        if chunk_crc != crc32(image_view[chunk_start + 4:crc_offset]):
            raise EngineError("Invalid PNG chunk checksum.")
        found_image_data |= kind == b"IDAT" and length > 0
        chunk_start = crc_offset + 4
    if not found_image_data:
        raise EngineError("PNG image data is missing.")
    return width, height


@dataclass(slots=True)
class _OwnedJob:
    dimensions: tuple[int, int]
    pending_cancel_dispatched: bool = False
    history_delete_dispatched: bool = False


class ComfyUIEngine:
    """Loopback transport for the pinned engine. Inference awaits artifact verification."""

    def __init__(
        self, settings: Settings, *, approved_model: str, timeout: float = 10.0
    ) -> None:
        if (
            not isinstance(approved_model, str)
            or not _MODEL_NAME.fullmatch(approved_model)
            or ".." in approved_model
        ):
            raise EngineError("Invalid approved checkpoint filename.")
        if type(timeout) not in (int, float) or not 0 < timeout <= 60:
            raise EngineError("Invalid engine timeout.")
        self._port = settings.engine_port
        self._approved_model = approved_model
        self._timeout = timeout
        self._jobs: dict[str, _OwnedJob] = {}

    def _request(
        self,
        method: str,
        path: str,
        *,
        body: bytes | None = None,
        content_type: str | None = None,
        response_type: str | None = "application/json",
        limit: int = _JSON_LIMIT,
        allow_missing: bool = False,
    ) -> bytes | None:
        # HTTPConnection does not consult proxy settings or follow redirects.
        connection = HTTPConnection("127.0.0.1", self._port, timeout=self._timeout)
        headers = {"Content-Type": content_type} if content_type else {}
        try:
            connection.request(method, path, body=body, headers=headers)
            response = connection.getresponse()
            if allow_missing and response.status == 404:
                return None
            if response.status != 200:
                raise EngineError("Local engine rejected the request.")
            if response_type:
                media_type = response.getheader("Content-Type", "").split(";", 1)[0].strip()
                if media_type.lower() != response_type:
                    raise EngineError("Unexpected engine response type.")
            declared_size = response.getheader("Content-Length")
            if declared_size is not None and not 0 <= int(declared_size) <= limit:
                raise EngineError("Engine response exceeds its limit.")
            data = response.read(limit + 1)
            if len(data) > limit:
                raise EngineError("Engine response exceeds its limit.")
            if declared_size is not None and len(data) != int(declared_size):
                raise EngineError("Incomplete engine response.")
        except TimeoutError:
            raise EngineTimeoutError("Local engine request timed out.") from None
        except (OSError, HTTPException, ValueError):
            raise EngineError("Local engine communication failed.") from None
        finally:
            connection.close()
        return data

    def _json(
        self, method: str, path: str, payload: dict | None = None, *, allow_missing: bool = False
    ) -> dict | list | None:
        body = json.dumps(payload).encode() if payload is not None else None
        data = self._request(
            method,
            path,
            body=body,
            content_type="application/json" if body is not None else None,
            allow_missing=allow_missing,
        )
        if data is None:
            return None
        try:
            value = json.loads(data)
        except (ValueError, RecursionError):
            raise EngineError("Invalid engine JSON response.") from None
        if not isinstance(value, (dict, list)):
            raise EngineError("Invalid engine JSON response.")
        return value

    def health_check(self) -> bool:
        try:
            data = self._json("GET", "/system_stats")
        except EngineError:
            return False
        system = data.get("system") if isinstance(data, dict) else None
        return isinstance(system, dict) and system.get("comfyui_version") == _VERSION

    def is_model_available(self, model: str) -> bool:
        if model != self._approved_model:
            return False
        models = self._json("GET", "/models/checkpoints")
        if not isinstance(models, list) or not all(isinstance(name, str) for name in models):
            raise EngineError("Invalid checkpoint listing.")
        return model in models

    def _upload(self, data: bytes, filename: str, subfolder: str) -> None:
        boundary = uuid4().hex
        fields = {"type": "temp", "subfolder": subfolder}
        parts = [
            f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'
            for key, value in fields.items()
        ]
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="image"; '
            f'filename="{filename}"\r\nContent-Type: image/png\r\n\r\n'
        )
        body = "".join(parts).encode() + data + f"\r\n--{boundary}--\r\n".encode()
        response = self._request(
            "POST",
            "/upload/image",
            body=body,
            content_type=f"multipart/form-data; boundary={boundary}",
        )
        try:
            uploaded = json.loads(response or b"")
        except (ValueError, RecursionError):
            raise EngineError("Invalid upload response.") from None
        expected = {"name": filename, "subfolder": subfolder, "type": "temp"}
        if not isinstance(uploaded, dict) or any(uploaded.get(k) != v for k, v in expected.items()):
            raise EngineError("Engine returned an unexpected upload reference.")

    def _verified_workflow(self, request: InpaintingRequest, subfolder: str) -> dict:
        """Build a workflow only after the model and graph are verified."""
        raise EngineError("Inpainting is disabled until its model and workflow are verified.")

    def submit(self, request: InpaintingRequest) -> str:
        dimensions = _png_dimensions(request.image)
        if _png_dimensions(request.mask) != dimensions:
            raise EngineError("Image and mask dimensions differ.")
        if (
            not isinstance(request.prompt, str)
            or not 1 <= len(request.prompt.strip()) <= 2000
            or len(request.prompt) > 2000
            or type(request.seed) is not int
            or not 0 <= request.seed < 2**64
            or request.model != self._approved_model
        ):
            raise EngineError("Invalid inpainting request.")
        job_id = str(uuid4())
        subfolder = f"lfa/{job_id}"
        workflow = self._verified_workflow(request, subfolder)
        if not self.health_check() or not self.is_model_available(request.model):
            raise EngineError("Compatible local engine or approved checkpoint unavailable.")
        self._upload(request.image, "image.png", subfolder)
        self._upload(request.mask, "mask.png", subfolder)
        self._jobs[job_id] = _OwnedJob(dimensions)
        try:
            result = self._json("POST", "/prompt", {"prompt": workflow, "prompt_id": job_id})
            if (
                not isinstance(result, dict)
                or result.get("prompt_id") != job_id
                or result.get("node_errors") != {}
            ):
                raise EngineError("Engine returned an invalid submission response.")
        except EngineError as error:
            # The server may have queued work before a response failed. Never retry automatically.
            error.job_id = job_id
            raise
        return job_id

    def _job(self, job_id: str) -> tuple[JobStatus, dict]:
        if not isinstance(job_id, str) or job_id not in self._jobs:
            raise EngineError("Unknown local job.")
        result = self._json("GET", f"/api/jobs/{job_id}", allow_missing=True)
        if result is None and self._jobs[job_id].pending_cancel_dispatched:
            return JobStatus.CANCELLED, {}
        if not isinstance(result, dict) or result.get("id") != job_id:
            raise EngineError("Local job not found or invalid job response.")
        status = result.get("status")
        if not isinstance(status, str) or status not in _STATUSES:
            raise EngineError("Invalid engine job state.")
        return _STATUSES[status], result

    def get_status(self, job_id: str) -> JobStatus:
        return self._job(job_id)[0]

    def get_output(self, job_id: str) -> bytes:
        status, job = self._job(job_id)
        if status is not JobStatus.SUCCEEDED:
            raise EngineError("Local job has no completed output.")
        outputs = job.get("outputs")
        output = outputs.get(_OUTPUT_NODE) if isinstance(outputs, dict) else None
        images = output.get("images") if isinstance(output, dict) else None
        if not isinstance(images, list) or len(images) != 1 or not isinstance(images[0], dict):
            raise EngineError("Invalid engine output reference.")
        image = images[0]
        filename = image.get("filename")
        subfolder = f"lfa/{job_id}"
        if (
            not isinstance(filename, str)
            or not _OUTPUT_NAME.fullmatch(filename)
            or image.get("subfolder") not in (subfolder, subfolder.replace("/", "\\"))
            or image.get("type") != "output"
        ):
            raise EngineError("Engine output is outside the job scope.")
        query = urlencode({"filename": filename, "subfolder": subfolder, "type": "output"})
        result = self._request("GET", f"/view?{query}", response_type="image/png", limit=_PNG_LIMIT)
        if result is None or _png_dimensions(result) != self._jobs[job_id].dimensions:
            raise EngineError("Engine output dimensions differ.")
        return result

    def cancel(self, job_id: str) -> bool:
        status = self.get_status(job_id)
        if status in _TERMINAL:
            return False
        result = self._json("POST", f"/api/jobs/{job_id}/cancel")
        if not isinstance(result, dict) or type(result.get("cancelled")) is not bool:
            raise EngineError("Invalid cancellation response.")
        if not result["cancelled"]:
            return False
        if status is JobStatus.PENDING:
            self._jobs[job_id].pending_cancel_dispatched = True
        return self.get_status(job_id) is JobStatus.CANCELLED

    def cleanup(self, job_id: str) -> None:
        if not isinstance(job_id, str) or job_id not in self._jobs:
            return
        owned_job = self._jobs[job_id]
        if not owned_job.history_delete_dispatched:
            status, job = self._job(job_id)
            if status not in _TERMINAL:
                raise EngineError("Local job is still active.")
            if not job:
                # A cancelled pending job may never have entered history.
                del self._jobs[job_id]
                return
            owned_job.history_delete_dispatched = True
        # A retry after timeout may target a history record already deleted by the engine.
        self._request(
            "POST",
            "/history",
            body=json.dumps({"delete": [job_id]}).encode(),
            content_type="application/json",
            response_type=None,
        )
        # Native history deletion does not delete image files in engine-owned directories.
        del self._jobs[job_id]

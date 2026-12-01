import io
import json
import struct
import unittest
import zlib
from dataclasses import replace
from email import policy
from email.parser import BytesParser
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit
from uuid import UUID, uuid4

from local_fashion_ai.engines.base import (
    EngineError,
    EngineTimeoutError,
    FashionEngine,
    InpaintingRequest,
    JobStatus,
)
from local_fashion_ai.engines.comfyui import ComfyUIEngine
from local_fashion_ai.settings import Settings

APPROVED_MODEL = "approved-inpainting.safetensors"
OUTPUT_NAME = "result_00001_.png"


def png(width: int = 64, height: int = 64, red: int = 255) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data))
        )

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    pixels = (b"\x00" + bytes((red, 0, 0)) * width) * height
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(pixels))
        + chunk(b"IEND", b"")
    )


def response(data: bytes, *, content_type: str = "application/json", status: int = 200) -> Mock:
    headers = {"content-type": content_type, "content-length": str(len(data))}
    result = Mock(status=status)
    result.read.side_effect = io.BytesIO(data).read
    result.getheader.side_effect = lambda key, default=None: headers.get(key.lower(), default)
    return result


def json_response(payload: object, *, status: int = 200) -> Mock:
    return response(json.dumps(payload).encode(), status=status)


def transport_fixture(request: InpaintingRequest, subfolder: str) -> dict:
    # Deliberately lacks the node schema required to execute a ComfyUI workflow.
    return {"transport_fixture": {"subfolder": subfolder, "prompt": request.prompt}}


class ComfyUIEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.settings = Settings(engine_port=8210)
        self.engine = ComfyUIEngine(self.settings, approved_model=APPROVED_MODEL, timeout=1.5)
        self.request = InpaintingRequest(
            image=png(red=90),
            mask=png(),
            prompt="synthetic jacket",
            model=APPROVED_MODEL,
            seed=19,
        )
        self.output = png(red=12)
        self.requests: list[tuple[str, str, bytes | None, dict[str, str]]] = []
        self.uploads: list[tuple[str, str, str, bytes]] = []
        self.version = "0.47.0"
        self.models = [APPROVED_MODEL]
        self.job_id: str | None = None
        self.graph: dict = {}
        self.job_status: str | None = "pending"
        self.output_subfolder: str | None = None
        self.output_filename = OUTPUT_NAME
        self.history_deletions: list[dict] = []
        self.upload_response_type = "temp"
        self.submit_times_out = False
        self.history_delete_times_out = False

        workflow_patch = patch.object(
            self.engine, "_verified_workflow", side_effect=transport_fixture
        )
        self.workflow = workflow_patch.start()
        self.addCleanup(workflow_patch.stop)

        http_patch = patch("local_fashion_ai.engines.comfyui.HTTPConnection")
        self.http = http_patch.start()
        self.addCleanup(http_patch.stop)
        self.connection = self.http.return_value
        self.connection.request.side_effect = self._record_request
        self.connection.getresponse.side_effect = self._reply

    def _record_request(
        self,
        method: str,
        url: str,
        body: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        normalized = {key.lower(): value for key, value in (headers or {}).items()}
        self.requests.append((method, url, body, normalized))

    def _upload_response(self, body: bytes, content_type: str) -> Mock:
        mime_header = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n"
        form = BytesParser(policy=policy.default).parsebytes(mime_header.encode() + body)
        parts = {
            part.get_param("name", header="Content-Disposition"): part for part in form.iter_parts()
        }
        name = parts["image"].get_filename()
        subfolder = parts["subfolder"].get_payload(decode=True).decode()
        file_type = parts["type"].get_payload(decode=True).decode()
        data = parts["image"].get_payload(decode=True)
        self.uploads.append((name, subfolder, file_type, data))
        return json_response(
            {"name": name, "subfolder": subfolder, "type": self.upload_response_type}
        )

    def _reply(self) -> Mock:
        method, url, body, headers = self.requests[-1]
        path = urlsplit(url).path
        if (method, path) == ("GET", "/system_stats"):
            return json_response({"system": {"comfyui_version": self.version}})
        if (method, path) == ("GET", "/models/checkpoints"):
            return json_response(self.models)
        if (method, path) == ("POST", "/upload/image"):
            return self._upload_response(body, headers["content-type"])
        if (method, path) == ("POST", "/prompt"):
            payload = json.loads(body)
            self.job_id = payload["prompt_id"]
            self.graph = payload["prompt"]
            if self.submit_times_out:
                raise TimeoutError("synthetic submit timeout")
            return json_response({"prompt_id": self.job_id, "node_errors": {}})
        if (method, path) == ("GET", f"/api/jobs/{self.job_id}"):
            if self.job_status is None:
                return json_response({"error": "not found"}, status=404)
            output = {
                "filename": self.output_filename,
                "subfolder": self.output_subfolder or f"lfa/{self.job_id}",
                "type": "output",
            }
            outputs = {"10": {"images": [output]}} if self.job_status == "completed" else {}
            return json_response({"id": self.job_id, "status": self.job_status, "outputs": outputs})
        if (method, path) == ("POST", f"/api/jobs/{self.job_id}/cancel"):
            if self.job_status == "pending":
                self.job_status = None
            return json_response({"cancelled": True})
        if (method, path) == ("GET", "/view"):
            return response(self.output, content_type="image/png")
        if (method, path) == ("POST", "/history"):
            self.history_deletions.append(json.loads(body))
            self.job_status = None
            if self.history_delete_times_out:
                self.history_delete_times_out = False
                raise TimeoutError("synthetic cleanup timeout")
            return json_response({})
        self.fail(f"Unexpected mocked request: {method} {path}")

    def test_health_checks_pinned_version_on_loopback(self) -> None:
        self.assertIsInstance(self.engine, FashionEngine)
        self.assertTrue(self.engine.health_check())
        self.assertEqual(self.requests[0][:2], ("GET", "/system_stats"))
        self.http.assert_called_once_with("127.0.0.1", 8210, timeout=1.5)
        self.connection.close.assert_called_once()
        self.version = "0.47.1"
        self.assertFalse(self.engine.health_check())

    def test_checkpoints_and_permission_to_submit(self) -> None:
        self.assertTrue(self.engine.is_model_available(APPROVED_MODEL))
        self.assertEqual(self.requests[-1][:2], ("GET", "/models/checkpoints"))
        self.models = ["different.safetensors"]
        self.assertFalse(self.engine.is_model_available(APPROVED_MODEL))
        with self.assertRaises(EngineError):
            self.engine.submit(self.request)
        self.assertFalse(self.uploads)

    def test_production_submit_is_blocked_before_any_http_request(self) -> None:
        engine = ComfyUIEngine(self.settings, approved_model=APPROVED_MODEL)
        with self.assertRaisesRegex(EngineError, "model and workflow are verified"):
            engine.submit(self.request)
        self.http.assert_not_called()

    def test_submit_posts_temp_pngs_and_the_test_transport_fixture(self) -> None:
        job_id = self.engine.submit(self.request)
        self.assertEqual(str(UUID(job_id)), job_id)
        self.assertEqual(job_id, self.job_id)
        subfolder = f"lfa/{job_id}"
        self.assertEqual(
            self.uploads,
            [
                ("image.png", subfolder, "temp", self.request.image),
                ("mask.png", subfolder, "temp", self.request.mask),
            ],
        )
        self.assertEqual(
            [(method, url) for method, url, _, _ in self.requests],
            [
                ("GET", "/system_stats"),
                ("GET", "/models/checkpoints"),
                ("POST", "/upload/image"),
                ("POST", "/upload/image"),
                ("POST", "/prompt"),
            ],
        )
        self.workflow.assert_called_once_with(self.request, subfolder)
        self.assertEqual(
            self.graph,
            {"transport_fixture": {"subfolder": subfolder, "prompt": self.request.prompt}},
        )

    def test_job_lifecycle_retrieves_only_the_owned_output_and_cleans_up(self) -> None:
        job_id = self.engine.submit(self.request)
        self.assertIs(self.engine.get_status(job_id), JobStatus.PENDING)
        with self.assertRaises(EngineError):
            self.engine.get_output(job_id)
        self.job_status = "in_progress"
        self.assertIs(self.engine.get_status(job_id), JobStatus.RUNNING)
        self.job_status = "completed"
        self.assertIs(self.engine.get_status(job_id), JobStatus.SUCCEEDED)
        self.assertEqual(self.engine.get_output(job_id), self.output)
        method, url, _, _ = self.requests[-1]
        view = urlsplit(url)
        self.assertEqual((method, view.path), ("GET", "/view"))
        self.assertEqual(
            parse_qs(view.query),
            {"filename": [OUTPUT_NAME], "subfolder": [f"lfa/{job_id}"], "type": ["output"]},
        )
        self.engine.cleanup(job_id)
        self.engine.cleanup(job_id)
        self.assertEqual(self.history_deletions, [{"delete": [job_id]}])

    def test_owned_terminal_history_cleanup_can_retry_after_timeout(self) -> None:
        job_id = self.engine.submit(self.request)
        with self.assertRaisesRegex(EngineError, "still active"):
            self.engine.cleanup(job_id)
        self.assertEqual(self.history_deletions, [])
        self.job_status = "completed"
        self.history_delete_times_out = True
        with self.assertRaises(EngineTimeoutError):
            self.engine.cleanup(job_id)
        self.engine.cleanup(job_id)
        self.engine.cleanup(job_id)
        self.assertEqual(self.history_deletions, [{"delete": [job_id]}] * 2)

    def test_rejects_output_from_a_different_job(self) -> None:
        job_id = self.engine.submit(self.request)
        self.job_status = "completed"
        self.output_subfolder = f"lfa/{uuid4()}"
        with self.assertRaises(EngineError):
            self.engine.get_output(job_id)
        self.assertNotIn("/view", [urlsplit(url).path for _, url, _, _ in self.requests])

    def test_accepts_only_the_job_windows_subfolder_and_safe_filename(self) -> None:
        job_id = self.engine.submit(self.request)
        self.job_status = "completed"
        self.output_subfolder = f"lfa\\{job_id}"
        self.assertEqual(self.engine.get_output(job_id), self.output)
        self.output_filename = "../result_00001_.png"
        with self.assertRaises(EngineError):
            self.engine.get_output(job_id)
        self.assertEqual(
            [urlsplit(url).path for _, url, _, _ in self.requests].count("/view"), 1
        )

    def test_unowned_ids_do_not_send_requests(self) -> None:
        for action in (self.engine.get_status, self.engine.get_output, self.engine.cancel):
            with self.assertRaises(EngineError):
                action("../../interrupt")
        self.engine.cleanup("../../interrupt")
        self.assertEqual(self.requests, [])

    def test_failed_job_does_not_fetch_output(self) -> None:
        job_id = self.engine.submit(self.request)
        self.job_status = "failed"
        self.assertIs(self.engine.get_status(job_id), JobStatus.FAILED)
        with self.assertRaises(EngineError):
            self.engine.get_output(job_id)
        self.assertNotIn("/view", [urlsplit(url).path for _, url, _, _ in self.requests])

    def test_rejects_a_png_with_unexpected_output_dimensions(self) -> None:
        job_id = self.engine.submit(self.request)
        self.job_status = "completed"
        self.output = png(width=72)
        with self.assertRaises(EngineError):
            self.engine.get_output(job_id)

    def test_rejects_corrupted_png_chunks_on_input_and_output(self) -> None:
        corrupted = bytearray(self.request.image)
        corrupted[41] ^= 1
        with self.assertRaisesRegex(EngineError, "chunk checksum"):
            self.engine.submit(replace(self.request, image=bytes(corrupted)))
        self.http.assert_not_called()

        job_id = self.engine.submit(self.request)
        self.job_status = "completed"
        self.output = self.output[:-1]
        with self.assertRaisesRegex(EngineError, "PNG boundaries"):
            self.engine.get_output(job_id)

    def test_pending_cancel_uses_job_scoped_api_and_confirms_absence(self) -> None:
        job_id = self.engine.submit(self.request)
        self.assertTrue(self.engine.cancel(job_id))
        self.assertIs(self.engine.get_status(job_id), JobStatus.CANCELLED)
        self.assertFalse(self.engine.cancel(job_id))
        self.engine.cleanup(job_id)
        post_paths = [url for method, url, _, _ in self.requests if method == "POST"]
        self.assertEqual(
            post_paths, ["/upload/image", "/upload/image", "/prompt", f"/api/jobs/{job_id}/cancel"]
        )

    def test_running_cancel_returns_false_while_job_still_runs(self) -> None:
        job_id = self.engine.submit(self.request)
        self.job_status = "in_progress"
        self.assertFalse(self.engine.cancel(job_id))
        self.assertIs(self.engine.get_status(job_id), JobStatus.RUNNING)
        self.job_status = "cancelled"
        self.assertIs(self.engine.get_status(job_id), JobStatus.CANCELLED)

    def test_submit_rejects_invalid_input_without_upload(self) -> None:
        for request in (
            replace(self.request, image=b"not a PNG"),
            replace(self.request, mask=png(width=72)),
            replace(self.request, image=png(width=63)),
            replace(self.request, image=png(width=768, height=768)),
            replace(self.request, model="different.safetensors"),
        ):
            with self.subTest(request=request):
                with self.assertRaises(EngineError):
                    self.engine.submit(request)
        self.assertFalse(self.uploads)

    def test_submit_does_not_use_an_unexpected_upload_reference(self) -> None:
        self.upload_response_type = "input"
        with self.assertRaises(EngineError):
            self.engine.submit(self.request)
        self.assertEqual(len(self.uploads), 1)
        self.assertNotIn("/prompt", [url for _, url, _, _ in self.requests])

    def test_submit_timeout_keeps_the_job_id_for_reconciliation(self) -> None:
        self.submit_times_out = True
        with self.assertRaises(EngineTimeoutError) as raised:
            self.engine.submit(self.request)
        self.assertEqual(raised.exception.job_id, self.job_id)
        self.assertIs(self.engine.get_status(raised.exception.job_id), JobStatus.PENDING)
        self.assertEqual([url for _, url, _, _ in self.requests].count("/prompt"), 1)

    def test_timeout_and_bad_json_are_sanitized(self) -> None:
        job_id = self.engine.submit(self.request)
        self.connection.getresponse.side_effect = TimeoutError("sentinel-private-detail")
        with self.assertRaises(EngineTimeoutError) as raised:
            self.engine.get_status(job_id)
        self.assertNotIn("sentinel-private-detail", str(raised.exception))
        self.connection.getresponse.side_effect = None
        self.connection.getresponse.return_value = response(b"sentinel-private-detail")
        with self.assertRaises(EngineError) as raised:
            self.engine.get_status(job_id)
        self.assertNotIn("sentinel-private-detail", str(raised.exception))

    def test_health_rejects_invalid_mime_and_redirect(self) -> None:
        for status, mime in ((200, "text/plain"), (302, "application/json")):
            with self.subTest(status=status, mime=mime):
                self.requests.clear()
                self.connection.getresponse.side_effect = None
                self.connection.getresponse.return_value = response(
                    b'{"system":{"comfyui_version":"0.47.0"}}', content_type=mime, status=status
                )
                self.assertFalse(self.engine.health_check())
                self.assertEqual([url for _, url, _, _ in self.requests], ["/system_stats"])

    def test_response_size_guard_precedes_body_read(self) -> None:
        too_large = response(b"{}")
        headers = {"content-type": "application/json", "content-length": str(2**31)}
        too_large.getheader.side_effect = (
            lambda key, default=None: headers.get(key.lower(), default)
        )
        self.connection.getresponse.side_effect = None
        self.connection.getresponse.return_value = too_large
        self.assertFalse(self.engine.health_check())
        too_large.read.assert_not_called()

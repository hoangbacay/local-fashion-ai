import struct
import unittest
import zlib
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

MODEL = "approved.safetensors"


def png_chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def png_envelope(
    width: int, height: int, data: bytes, *, extra: tuple[bytes, ...] = ()
) -> bytes:
    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", header)
        + b"".join(extra)
        + png_chunk(b"IDAT", data)
        + png_chunk(b"IEND", b"")
    )


def png_image(
    pixel: int = 0, *, width: int = 64, height: int = 64, extra: tuple[bytes, ...] = ()
) -> bytes:
    raster = (b"\x00" + bytes([pixel]) * width) * height
    return png_envelope(width, height, zlib.compress(raster), extra=extra)


# The JPEG and WebP fixtures exercise envelope parsing, without pixel decoding.
def jpeg_segment(marker: int, payload: bytes) -> bytes:
    return bytes((0xFF, marker)) + struct.pack(">H", 2 + len(payload)) + payload


def jpeg_envelope(width: int = 64, height: int = 64, *, headers: bytes = b"") -> bytes:
    frame = struct.pack(">BHHB", 8, height, width, 1) + b"\x01\x11\x00"
    scan = jpeg_segment(0xDA, b"\x01\x01\x00\x00\x3f\x00") + b"\x12\xff\x00\x80"
    return b"\xff\xd8" + headers + jpeg_segment(0xC0, frame) + scan + b"\xff\xd9"


def webp_chunk(kind: bytes, data: bytes) -> bytes:
    return kind + struct.pack("<I", len(data)) + data + b"\x00" * (len(data) % 2)


def webp_frame(width: int, height: int) -> bytes:
    dimensions = (width - 1) | ((height - 1) << 14)
    return webp_chunk(b"VP8L", b"\x2f" + struct.pack("<I", dimensions))


def webp_envelope(*chunks: bytes) -> bytes:
    content = b"WEBP" + b"".join(chunks)
    return b"RIFF" + struct.pack("<I", len(content)) + content


def webp_extended(flags: int, width: int, height: int) -> bytes:
    header = (
        bytes([flags]) + b"\x00" * 3 + (width - 1).to_bytes(3, "little")
        + (height - 1).to_bytes(3, "little")
    )
    return webp_chunk(b"VP8X", header)


class FashionControllerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = Mock(spec=FashionEngine)
        self.engine.health_check.return_value = True
        self.engine.is_model_available.return_value = True
        self.engine.submit.return_value = "job-one"
        self.imaging = Mock(spec=ImageProcessor)
        self.source_image = png_image(1)
        self.source_mask = png_image(2)
        self.prepared = PreparedImages(png_image(3), png_image(4))
        self.generated = png_image(5)
        self.finalized = png_image(6)
        self.imaging.prepare.return_value = self.prepared
        self.controller = FashionController(BackendSettings(MODEL, 1), self.engine, self.imaging)
        self.options = FashionOptions(Preset.OFFICE, Color.BLUE, 7)

    def start(self) -> str:
        return self.controller.start(
            self.source_image, self.source_mask, self.options, permission_confirmed=True
        )

    def test_configuration_and_preset_reject_unsupported_values(self) -> None:
        for name in ("", "../model.safetensors", "model.ckpt"):
            with self.subTest(name=name), self.assertRaises(BackendError):
                BackendSettings(name)
        for seed in (True, -1, 2**64):
            with self.subTest(seed=seed), self.assertRaises(BackendError):
                FashionOptions(Preset.OFFICE, Color.BLUE, seed)

    def test_invalid_input_and_unavailable_engine_fail_before_processing(self) -> None:
        with self.assertRaises(BackendError):
            self.controller.start(b"", b"mask", self.options, permission_confirmed=True)
        self.assertFalse(self.engine.health_check.called)
        self.engine.health_check.return_value = False
        with self.assertRaises(BackendError):
            self.start()
        self.imaging.prepare.assert_not_called()
        self.engine.submit.assert_not_called()

    def test_submission_only_passes_prepared_payload_and_curated_prompt(self) -> None:
        self.assertEqual(self.start(), "job-one")
        self.imaging.prepare.assert_called_once_with(self.source_image, self.source_mask)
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
        self.engine.get_output.return_value = self.generated
        self.imaging.finalize.return_value = self.finalized
        self.assertEqual(self.controller.result(job_id), self.finalized)
        self.imaging.finalize.assert_called_once_with(self.prepared, self.generated)

    def test_invalid_engine_and_imaging_outputs_are_rejected(self) -> None:
        job_id = self.start()
        self.engine.get_status.return_value = JobStatus.SUCCEEDED
        self.engine.get_output.return_value = b"not PNG"
        with self.assertRaises(BackendError):
            self.controller.result(job_id)
        self.imaging.finalize.assert_not_called()
        self.engine.get_output.return_value = self.generated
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

    def test_jpeg_and_extended_webp_reach_the_imaging_processor(self) -> None:
        jpeg = jpeg_envelope(4032, 3024)
        webp = webp_envelope(webp_extended(0, 72, 80), webp_frame(72, 80))
        self.controller.start(jpeg, webp, self.options, permission_confirmed=True)
        self.imaging.prepare.assert_called_once_with(jpeg, webp)

    def test_lossy_webp_frame_header_is_supported(self) -> None:
        lossy = b"\x00\x00\x00\x9d\x01\x2a" + struct.pack("<HH", 80, 72)
        webp = webp_envelope(webp_chunk(b"VP8 ", lossy))
        self.controller.start(self.source_image, webp, self.options, permission_confirmed=True)
        self.imaging.prepare.assert_called_once_with(self.source_image, webp)

    def test_source_rejects_unsupported_truncated_and_oversized_envelopes(self) -> None:
        candidates = {
            "unsupported": b"GIF89a",
            "PNG truncated": self.source_image[:-1],
            "JPEG truncated": jpeg_envelope()[:-1],
            "WebP truncated": webp_envelope(webp_frame(64, 64))[:-1],
            "byte limit": b"\x00" * (16 * 1024 * 1024 + 1),
            "PNG area limit": png_envelope(8192, 8192, b"pixels"),
            "JPEG side limit": jpeg_envelope(8193, 64),
            "WebP area limit": webp_envelope(webp_frame(8192, 8192)),
            "WebP canvas mismatch": webp_envelope(webp_extended(0, 72, 64), webp_frame(64, 64)),
        }
        for kind, invalid in candidates.items():
            with self.subTest(kind=kind), self.assertRaises(BackendError):
                self.controller.start(
                    self.source_image, invalid, self.options, permission_confirmed=True
                )
        self.engine.health_check.assert_not_called()
        self.imaging.prepare.assert_not_called()

    def test_rejects_explicit_animation_and_additional_frames(self) -> None:
        candidates = {
            "APNG": png_image(extra=(png_chunk(b"acTL", struct.pack(">II", 2, 0)),)),
            "multi-picture JPEG": jpeg_envelope(headers=jpeg_segment(0xE2, b"MPF\x00")),
            "concatenated JPEG": jpeg_envelope() * 2,
            "WebP animation flag": webp_envelope(webp_extended(2, 64, 64), webp_frame(64, 64)),
            "WebP animation chunk": webp_envelope(webp_frame(64, 64), webp_chunk(b"ANMF", b"")),
            "multiple WebP frames": webp_envelope(webp_frame(64, 64), webp_frame(64, 64)),
        }
        for kind, invalid in candidates.items():
            with self.subTest(kind=kind), self.assertRaises(BackendError):
                self.controller.start(
                    invalid, self.source_mask, self.options, permission_confirmed=True
                )
        self.engine.health_check.assert_not_called()
        self.imaging.prepare.assert_not_called()

    def test_prepared_pair_requires_aligned_working_png_without_metadata(self) -> None:
        candidates = {
            "non-PNG": PreparedImages(jpeg_envelope(), self.prepared.mask),
            "non-aligned": PreparedImages(self.prepared.image, png_image(width=72)),
            "invalid working dimensions": PreparedImages(png_image(width=65), png_image(width=65)),
            "metadata": PreparedImages(
                png_image(extra=(png_chunk(b"tEXt", b"sample\x00metadata"),)),
                self.prepared.mask,
            ),
        }
        for kind, prepared in candidates.items():
            with self.subTest(kind=kind), self.assertRaises(BackendError):
                self.imaging.prepare.return_value = prepared
                self.start()
        self.engine.submit.assert_not_called()

    def test_generated_dimensions_guard_precedes_finalization(self) -> None:
        job_id = self.start()
        self.engine.get_status.return_value = JobStatus.SUCCEEDED
        self.engine.get_output.return_value = png_image(width=72)
        with self.assertRaisesRegex(BackendError, "Generated image dimensions"):
            self.controller.result(job_id)
        self.imaging.finalize.assert_not_called()

    def test_finalized_png_rejects_metadata_and_dimensions_changed_by_processor(self) -> None:
        job_id = self.start()
        self.engine.get_status.return_value = JobStatus.SUCCEEDED
        self.engine.get_output.return_value = self.generated
        self.imaging.finalize.return_value = png_image(
            extra=(png_chunk(b"eXIf", b"sample metadata"),)
        )
        with self.assertRaisesRegex(BackendError, "ancillary metadata"):
            self.controller.result(job_id)
        self.imaging.finalize.return_value = png_image(width=72)
        with self.assertRaisesRegex(BackendError, "Final image dimensions"):
            self.controller.result(job_id)

    def test_start_requires_confirmation_before_processing_or_engine_access(self) -> None:
        with self.assertRaisesRegex(BackendError, "permission"):
            self.controller.start(self.source_image, self.source_mask, self.options)
        self.engine.health_check.assert_not_called()
        self.imaging.prepare.assert_not_called()

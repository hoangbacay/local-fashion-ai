import hashlib
import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from local_fashion_ai.model_verification import ModelVerificationError, inspect_safetensors


def tensor(shape: list[int], start: int, end: int) -> dict:
    return {"dtype": "F16", "shape": shape, "data_offsets": [start, end]}


def checkpoint(header: dict | bytes, data: bytes = b"") -> bytes:
    encoded = json.dumps(header).encode() if isinstance(header, dict) else header
    return len(encoded).to_bytes(8, "little") + encoded + data


class ModelVerificationTests(unittest.TestCase):
    def setUp(self) -> None:
        storage = TemporaryDirectory()
        self.addCleanup(storage.cleanup)
        self.path = Path(storage.name) / "fixture.safetensors"

    def inspect(self, blob: bytes):
        self.path.write_bytes(blob)
        return inspect_safetensors(self.path, len(blob), hashlib.sha256(blob).hexdigest())

    def test_model_layout_and_unet_channels(self) -> None:
        header = {
            "cond_stage_model.encoder.weight": tensor([1], 18, 20),
            "model.diffusion_model.input_blocks.0.0.weight": tensor([2, 4, 1, 1], 0, 16),
            "__metadata__": {"comment": "untrusted text"},
            "first_stage_model.decoder.weight": tensor([], 16, 18),
            "empty": tensor([0], 18, 18),
        }
        blob = checkpoint(header, bytes(20))
        evidence = self.inspect(blob)
        self.assertEqual(evidence.size, len(blob))
        self.assertEqual(evidence.tensor_count, 4)
        self.assertEqual(evidence.unet_input_channels, 4)
        self.assertTrue(evidence.has_vae)
        self.assertTrue(evidence.has_text_encoder)
        self.assertNotIn("untrusted text", repr(evidence))

    def test_requires_exact_size_and_digest(self) -> None:
        blob = checkpoint({"weight": tensor([1], 0, 2)}, bytes(2))
        self.path.write_bytes(blob)
        valid_digest = hashlib.sha256(blob).hexdigest()
        for size, digest, message in (
            (len(blob) + 1, valid_digest, "size"),
            (len(blob), "0" * 64, "SHA-256"),
            (len(blob), "not a digest", "expected SHA-256"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(
                ModelVerificationError, message
            ):
                inspect_safetensors(self.path, size, digest)

    def test_unsafe_headers_and_payload_ranges_are_rejected(self) -> None:
        fixtures = {
            "duplicate key": checkpoint(b'{"weight":{},"weight":{}}'),
            "header bounds": (10_000_000).to_bytes(8, "little") + b"{}",
            "metadata": checkpoint({"__metadata__": {"unsafe": 1}}),
            "boolean dimension": checkpoint({"weight": tensor([True], 0, 2)}, bytes(2)),
            "wrong byte count": checkpoint({"weight": tensor([2], 0, 2)}, bytes(2)),
            "gap": checkpoint({"weight": tensor([1], 2, 4)}, bytes(4)),
            "overlap": checkpoint({"a": tensor([1], 0, 2), "b": tensor([1], 0, 2)}, bytes(2)),
            "out of bounds": checkpoint({"weight": tensor([2], 0, 4)}, bytes(2)),
            "trailing bytes": checkpoint({"weight": tensor([1], 0, 2)}, bytes(4)),
        }
        for name, blob in fixtures.items():
            with self.subTest(name=name), self.assertRaises(ModelVerificationError):
                self.inspect(blob)

    @unittest.skipUnless(os.name == "posix", "POSIX file checks")
    def test_nonregular_paths_are_rejected(self) -> None:
        blob = checkpoint({"weight": tensor([1], 0, 2)}, bytes(2))
        sibling = self.path.with_name("target.safetensors")
        sibling.write_bytes(blob)
        digest = hashlib.sha256(blob).hexdigest()
        self.path.symlink_to(sibling)
        with self.assertRaisesRegex(ModelVerificationError, "regular"):
            inspect_safetensors(self.path, len(blob), digest)
        self.path.unlink()
        os.mkfifo(self.path)
        with self.assertRaisesRegex(ModelVerificationError, "regular"):
            inspect_safetensors(self.path, len(blob), digest)

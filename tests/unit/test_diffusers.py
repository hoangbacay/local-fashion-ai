"""Content gate checks independent of heavyweight model loading."""

import sys
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from local_fashion_ai.engines._diffusers_worker import _require_clear
from local_fashion_ai.engines.diffusers import _clear_verdict


class DiffusersVerdictTests(unittest.TestCase):
    def test_require_one_explicit_clear_verdict(self) -> None:
        _require_clear([False])
        for value in (None, [], [None], [True], [0], (False,), [False, False]):
            with self.subTest(value=value), self.assertRaises(RuntimeError):
                _require_clear(value)

    @unittest.skipUnless(sys.platform == "linux", "Linux worker files")
    def test_bind_verdict_to_exact_image(self) -> None:
        image = b"synthetic output bytes"
        with TemporaryDirectory() as folder:
            directory = Path(folder)
            self.assertFalse(_clear_verdict(directory, image))
            verdict = directory / "clear.sha256"
            verdict.write_text("0" * 64)
            self.assertFalse(_clear_verdict(directory, image))
            verdict.write_text(sha256(image).hexdigest())
            self.assertTrue(_clear_verdict(directory, image))
            self.assertFalse(_clear_verdict(directory, image + b"x"))

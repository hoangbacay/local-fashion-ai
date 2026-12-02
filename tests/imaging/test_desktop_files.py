import os
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image
from PIL.PngImagePlugin import PngInfo

from local_fashion_ai.backend import BackendError
from local_fashion_ai.desktop_session import Stroke, _encode_mask, _load_source, _write_export


class DesktopFilesTests(unittest.TestCase):
    def test_preview_mask_scaling_and_export_never_overwrite_source(self) -> None:
        with TemporaryDirectory() as directory:
            source = Path(directory) / "source.png"
            with Image.new("RGB", (1024, 256), (90, 20, 0)) as image:
                image.save(source)
            original, size, preview = _load_source(source)
            self.assertEqual(size, (1024, 256))
            self.assertEqual((preview.width, preview.height), (512, 128))
            mask = _encode_mask(size, preview, (Stroke(((100, 50), (120, 50)), 4),))
            with Image.open(BytesIO(mask), formats=("PNG",)) as result:
                self.assertEqual(result.size, size)
                self.assertEqual(result.getpixel((220, 100)), 255)
                self.assertEqual(result.getpixel((220, 150)), 0)
            with self.assertRaises(FileExistsError):
                _write_export(source, mask)
            self.assertEqual(source.read_bytes(), original)
            output = Path(directory) / "result.png"
            _write_export(output, mask)
            self.assertEqual(output.read_bytes(), mask)
            self.assertEqual(sorted(Path(directory).iterdir()), [output, source])

    def test_export_rejects_metadata_and_non_png_before_creating_any_file(self) -> None:
        with TemporaryDirectory() as directory:
            target = Path(directory) / "result.png"
            info = PngInfo()
            info.add_text("comment", "synthetic metadata")
            with BytesIO() as buffer, Image.new("RGB", (64, 64)) as image:
                image.save(buffer, format="PNG", pnginfo=info)
                with self.assertRaises(BackendError):
                    _write_export(target, buffer.getvalue())
            with self.assertRaises(BackendError):
                _write_export(target, b"not a PNG")
            self.assertEqual(list(target.parent.iterdir()), [])

    def test_preview_rejects_file_replaced_between_selection_check_and_open(self) -> None:
        with TemporaryDirectory() as directory:
            source = Path(directory) / "original.png"
            replacement = Path(directory) / "replacement.png"
            with Image.new("RGB", (64, 64), "red") as image:
                image.save(source)
            with Image.new("RGB", (64, 64), "blue") as image:
                image.save(replacement)
            original_open = os.open

            def open_replacement(_path: Path, flags: int) -> int:
                return original_open(replacement, flags)

            with patch("local_fashion_ai.desktop_session.os.open", side_effect=open_replacement):
                with self.assertRaises(BackendError):
                    _load_source(source)

    def test_failed_export_publish_removes_staging_without_creating_target(self) -> None:
        with TemporaryDirectory() as directory:
            target = Path(directory) / "result.png"
            with BytesIO() as buffer, Image.new("RGB", (64, 64)) as image:
                image.save(buffer, format="PNG")
                data = buffer.getvalue()
            with patch("local_fashion_ai.desktop_session.os.link", side_effect=OSError):
                with self.assertRaises(OSError):
                    _write_export(target, data)
            self.assertEqual(list(target.parent.iterdir()), [])

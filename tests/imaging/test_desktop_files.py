import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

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

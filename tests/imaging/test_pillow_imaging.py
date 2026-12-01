"""Real decoder tests. Run only with the approved Pillow environment."""

import unittest
from io import BytesIO
from struct import pack
from unittest.mock import patch
from zlib import crc32

from PIL import Image, ImageFile
from PIL.PngImagePlugin import PngInfo

from local_fashion_ai.backend import BackendError
from local_fashion_ai.pillow_imaging import PillowImageProcessor


def encoded(image: Image.Image, fmt: str = "PNG", **options: object) -> bytes:
    with BytesIO() as buffer:
        image.save(buffer, format=fmt, **options)
        return buffer.getvalue()


def chunk(kind: bytes, data: bytes) -> bytes:
    return pack(">I", len(data)) + kind + data + pack(">I", crc32(kind + data))


class PillowImagingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.processor = PillowImageProcessor()

    def test_real_formats_and_aspect_ratio(self) -> None:
        source = Image.new("RGB", (80, 40), (144, 38, 29))
        mask = encoded(Image.new("L", source.size, 255))
        for fmt in ("PNG", "JPEG", "WEBP"):
            with self.subTest(fmt=fmt):
                prepared = self.processor.prepare(encoded(source, fmt), mask)
                self.assertEqual(prepared.source_dimensions, (80, 40))
                with Image.open(BytesIO(prepared.image), formats=("PNG",)) as working:
                    self.assertEqual(working.size, (512, 512))
                    self.assertEqual(working.getpixel((256, 127)), (0, 0, 0))
                    self.assertGreater(working.getpixel((256, 128))[0], 100)
                with Image.open(BytesIO(prepared.mask), formats=("PNG",)) as working_mask:
                    self.assertEqual(working_mask.getbbox(), (0, 128, 512, 384))

    def test_lossless_pixels_outside_mask_and_metadata_removed(self) -> None:
        size = (81, 45)
        source = Image.new("RGBA", size)
        source.putdata([(x, y, (x + y) % 256, (2 * x + y) % 256) for y in range(45)
                        for x in range(81)])
        notes = PngInfo()
        notes.add_text("description", "synthetic metadata")
        original = encoded(source, pnginfo=notes)
        mask = Image.new("L", size, 0)
        mask.paste(255, (30, 10, 50, 26))
        prepared = self.processor.prepare(original, encoded(mask))
        generated = encoded(Image.new("RGB", (512, 512), (255, 11, 88)), pnginfo=notes)
        actual = self.processor.finalize(prepared, generated)
        with Image.open(BytesIO(actual), formats=("PNG",)) as result:
            self.assertEqual(result.size, size)
            self.assertEqual(result.info, {})
            self.assertEqual(result.getpixel((35, 15)), (255, 11, 88, 255))
            for y in range(45):
                for x in range(81):
                    if mask.getpixel((x, y)) == 0:
                        self.assertEqual(result.getpixel((x, y)), source.getpixel((x, y)))
        self.assertEqual(original, encoded(source, pnginfo=notes))

    def test_exif_orientation_uses_display_coordinates(self) -> None:
        source = Image.new("RGB", (80, 40), (100, 20, 40))
        exif = Image.Exif()
        exif[274] = 6
        jpeg = encoded(source, "JPEG", exif=exif)
        with self.assertRaises(BackendError):
            self.processor.prepare(jpeg, encoded(Image.new("L", (80, 40))))
        prepared = self.processor.prepare(jpeg, encoded(Image.new("L", (40, 80))))
        self.assertEqual(prepared.source_dimensions, (40, 80))
        out = self.processor.finalize(prepared, encoded(Image.new("RGB", (512, 512))))
        with Image.open(BytesIO(out), formats=("PNG",)) as actual:
            self.assertEqual(actual.size, (40, 80))
            self.assertNotIn("exif", actual.info)

    def test_decode_whitelist_excludes_other_plugins_before_open(self) -> None:
        source = Image.new("RGB", (64, 64))
        mask = encoded(Image.new("L", source.size))
        valid = encoded(source)
        with patch.object(Image, "open", wraps=Image.open) as opened:
            for bad in (b"https://example.invalid/a.png", b"../image.png", b"%PDF-1.7",
                        encoded(source, "TIFF"), encoded(source, "GIF"), b"\xff\x4f\xff\x51"):
                with self.subTest(bad=bad[:8]), self.assertRaises(BackendError):
                    self.processor.prepare(bad, mask)
            opened.assert_not_called()
            self.processor.prepare(valid, mask)
            for call in opened.call_args_list:
                self.assertEqual(call.kwargs["formats"], ("PNG", "JPEG", "WEBP"))

    def test_bomb_warning_truncation_and_animation(self) -> None:
        source = Image.new("RGB", (64, 64))
        mask = encoded(Image.new("L", source.size))
        valid = encoded(source)
        animation = encoded(
            source, save_all=True, append_images=[Image.new("RGB", source.size, "red")],
            duration=100, loop=0,
        )
        invalid_stream = valid[:33] + chunk(b"IDAT", b"x") + chunk(b"IEND", b"")
        for bad in (valid[:-5], invalid_stream, animation):
            with self.assertRaises(BackendError):
                self.processor.prepare(bad, mask)
        with patch.object(Image, "MAX_IMAGE_PIXELS", 3000), self.assertRaises(BackendError):
            self.processor.prepare(valid, mask)
        with patch.object(ImageFile, "LOAD_TRUNCATED_IMAGES", True):
            with self.assertRaises(BackendError):
                self.processor.prepare(valid, mask)

    def test_mask_and_output_canvas_validation(self) -> None:
        source = encoded(Image.new("RGB", (64, 64)))
        with self.assertRaises(BackendError):
            self.processor.prepare(source, encoded(Image.new("RGBA", (64, 64), (0, 0, 0, 0))))
        prepared = self.processor.prepare(source, encoded(Image.new("L", (64, 64))))
        with self.assertRaises(BackendError):
            self.processor.finalize(prepared, encoded(Image.new("RGB", (64, 64))))

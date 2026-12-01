"""Bounded local decoding and compositing for an isolated image worker."""

import warnings
from contextlib import ExitStack, closing
from io import BytesIO
from struct import error as StructError

from PIL import Image, ImageFile, ImageOps

from local_fashion_ai._image_envelope import _MAX_IMAGE_BYTES, ImageEnvelopeError, inspect_image
from local_fashion_ai.backend import BackendError, PreparedImages

_FORMATS = ("PNG", "JPEG", "WEBP")
_CANVAS_SIDE = 512
_CANVAS_SIZE = (_CANVAS_SIDE, _CANVAS_SIDE)
_EXIF_ORIENTATION = 274
_MAX_CANONICAL_BYTES = 64 * 1024 * 1024


class _PngBuffer(BytesIO):
    def write(self, data: bytes) -> int:
        if self.tell() + len(data) > _MAX_IMAGE_BYTES:
            raise BackendError("Encoded PNG exceeds the output size limit.")
        return super().write(data)


def _decode(data: bytes, *, png: bool = False, mask: bool = False) -> Image.Image:
    try:
        dimensions = inspect_image(data, png=png)
    except ImageEnvelopeError as error:
        raise BackendError(str(error)) from None
    if ImageFile.LOAD_TRUNCATED_IMAGES:
        raise BackendError("Strict image decoding is required.")
    formats = ("PNG",) if png else _FORMATS
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            with BytesIO(data) as buffer, Image.open(buffer, formats=formats) as image:
                if (
                    image.format not in formats
                    or image.size != dimensions
                    or image.width * image.height * 4 > _MAX_CANONICAL_BYTES
                    or getattr(image, "n_frames", 1) != 1
                    or getattr(image, "is_animated", False)
                ):
                    raise BackendError("Expected a single image with matching dimensions.")
                image.load()
                if png:
                    return image.convert("RGB")
                orientation = image.getexif().get(_EXIF_ORIENTATION, 1)
                if type(orientation) is not int or not 1 <= orientation <= 8:
                    raise BackendError("Invalid image orientation.")
                ImageOps.exif_transpose(image, in_place=True)
                if mask:
                    if image.has_transparency_data:
                        alpha_image = image if "A" in image.getbands() else image.convert("RGBA")
                        if alpha_image.getchannel("A").getextrema() != (255, 255):
                            raise BackendError("Mask must be opaque.")
                    if image.mode in {"1", "L"}:
                        return image.convert("L")
                    if "R" in image.getbands():
                        return image.getchannel("R")
                    return image.convert("RGB").getchannel("R")
                return image.convert("RGBA" if image.has_transparency_data else "RGB")
    except (
        EOFError,
        OSError,
        StructError,
        SyntaxError,
        ValueError,
        Warning,
        Image.DecompressionBombError,
    ):
        raise BackendError("Image decoding failed.") from None


def _encode_png(image: Image.Image) -> bytes:
    image.info.clear()
    try:
        with _PngBuffer() as buffer:
            image.save(buffer, format="PNG")
            output = buffer.getvalue()
        inspect_image(output, png=True, metadata_free=True)
        return output
    except (OSError, ImageEnvelopeError):
        raise BackendError("Image encoding failed.") from None


def _content_box(dimensions: tuple[int, int]) -> tuple[int, int, int, int]:
    width, height = dimensions
    longest_side = max(width, height)
    fitted_width = max(1, round(width * _CANVAS_SIDE / longest_side))
    fitted_height = max(1, round(height * _CANVAS_SIDE / longest_side))
    left = (_CANVAS_SIDE - fitted_width) // 2
    top = (_CANVAS_SIDE - fitted_height) // 2
    return left, top, left + fitted_width, top + fitted_height


def _decode_source(image: bytes, mask: bytes) -> tuple[Image.Image, Image.Image]:
    original = _decode(image)
    with ExitStack() as stack:
        stack.enter_context(closing(original))
        source_mask = stack.enter_context(closing(_decode(mask, mask=True)))
        if original.size != source_mask.size:
            raise BackendError("Mask must match the oriented image dimensions.")
        stack.pop_all()
    return original, source_mask


class PillowImageProcessor:
    """Prepare a square engine canvas and composite onto the oriented source canvas."""

    def prepare(self, image: bytes, mask: bytes) -> PreparedImages:
        original, source_mask = _decode_source(image, mask)
        with ExitStack() as stack:
            def close(value: Image.Image) -> Image.Image:
                return stack.enter_context(closing(value))

            close(original)
            close(source_mask)
            left, top, right, bottom = _content_box(original.size)
            content_size = (right - left, bottom - top)
            working_image = close(Image.new("RGB", _CANVAS_SIZE))
            working_mask = close(Image.new("L", _CANVAS_SIZE))
            with closing(original.resize(content_size, Image.Resampling.LANCZOS)) as resized:
                working_image.paste(resized, (left, top))
            with closing(source_mask.resize(content_size, Image.Resampling.NEAREST)) as resized:
                working_mask.paste(resized, (left, top))
            return PreparedImages(
                image=_encode_png(working_image),
                mask=_encode_png(working_mask),
                source_image=image,
                source_mask=mask,
                source_dimensions=original.size,
            )

    def finalize(self, source: PreparedImages, generated: bytes) -> bytes:
        if source.source_image is None or source.source_mask is None:
            raise BackendError("Missing source canvas for compositing.")
        original, mask = _decode_source(source.source_image, source.source_mask)
        with closing(original), closing(mask), closing(_decode(generated, png=True)) as edited:
            if original.size != source.source_dimensions:
                raise BackendError("Source canvas dimensions changed.")
            if edited.size != _CANVAS_SIZE:
                raise BackendError("Generated image dimensions differ from the working canvas.")
            with closing(edited.crop(_content_box(original.size))) as cropped:
                with closing(cropped.convert(original.mode)) as converted:
                    fitted = converted.resize(original.size, Image.Resampling.LANCZOS)
            with closing(fitted), closing(Image.composite(fitted, original, mask)) as composite:
                return _encode_png(composite)

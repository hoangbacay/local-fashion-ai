"""Bounded still-image container checks before any pixel decoder is called."""

import re
from struct import unpack_from
from zlib import crc32

_MAX_IMAGE_BYTES = 16 * 1024 * 1024
_MAX_SOURCE_SIDE = 8192
_MAX_SOURCE_PIXELS = 16 * 1024 * 1024
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_PNG_DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
_PNG_ANIMATION = {b"acTL", b"fcTL", b"fdAT"}
_PNG_NORMALIZED_CHUNKS = {b"IHDR", b"PLTE", b"tRNS", b"IDAT", b"IEND"}
_JPEG_FRAME_MARKERS = frozenset(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}
_JPEG_SEGMENTS = _JPEG_FRAME_MARKERS | {0xC4, 0xDA, 0xDB, 0xDD, 0xFE} | set(range(0xE0, 0xF0))
# Outside restart markers and stuffed bytes, the next marker ends an entropy-coded scan.
_JPEG_SCAN_END = re.compile(rb"\xff[\x01-\xcf\xd8-\xfe]")


class ImageEnvelopeError(ValueError):
    """An unsupported or malformed still-image envelope."""


def _check_dimensions(width: int, height: int) -> tuple[int, int]:
    if (
        not (1 <= width <= _MAX_SOURCE_SIDE and 1 <= height <= _MAX_SOURCE_SIDE)
        or width * height > _MAX_SOURCE_PIXELS
    ):
        raise ImageEnvelopeError("Image dimensions exceed the source limits.")
    return width, height


def inspect_image(
    data: bytes, *, png: bool = False, metadata_free: bool = False
) -> tuple[int, int]:
    """Return declared dimensions for one supported still image, without decoding pixels."""
    if not isinstance(data, bytes) or not 1 <= len(data) <= _MAX_IMAGE_BYTES:
        raise ImageEnvelopeError("Invalid image payload size.")
    if data.startswith(_PNG_SIGNATURE):
        return _inspect_png(data, metadata_free=metadata_free)
    if png:
        raise ImageEnvelopeError("Expected a normalized PNG.")
    if data.startswith(b"\xff\xd8"):
        return _inspect_jpeg(data)
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return _inspect_webp(data)
    raise ImageEnvelopeError("Unsupported image format.")


def _inspect_png(data: bytes, *, metadata_free: bool) -> tuple[int, int]:
    if len(data) < 45 or data[8:16] != b"\x00\x00\x00\x0dIHDR":
        raise ImageEnvelopeError("Invalid PNG header.")
    width, height, depth, color, compression, filters, interlace = unpack_from(
        ">IIBBBBB", data, 16
    )
    if (
        depth not in _PNG_DEPTHS.get(color, ())
        or compression != 0
        or filters != 0
        or interlace not in (0, 1)
    ):
        raise ImageEnvelopeError("Invalid PNG header.")
    dimensions = _check_dimensions(width, height)
    view = memoryview(data)
    offset = 8
    found_image_data = False
    # Check framing and chunk integrity without inflating IDAT or ancillary chunks.
    while offset + 12 <= len(data):
        length, kind = unpack_from(">I4s", data, offset)
        crc_offset = offset + 8 + length
        next_offset = crc_offset + 4
        if next_offset > len(data) or (kind == b"IHDR" and offset != 8):
            break
        if kind in _PNG_ANIMATION:
            raise ImageEnvelopeError("Animated images are not supported.")
        if metadata_free and kind not in _PNG_NORMALIZED_CHUNKS:
            raise ImageEnvelopeError("Normalized PNG must omit ancillary metadata.")
        if unpack_from(">I", data, crc_offset)[0] != crc32(view[offset + 4:crc_offset]):
            break
        if kind == b"IEND":
            if length == 0 and found_image_data and next_offset == len(data):
                return dimensions
            break
        found_image_data |= kind == b"IDAT" and length > 0
        offset = next_offset
    raise ImageEnvelopeError("Invalid PNG container.")


def _inspect_jpeg(data: bytes) -> tuple[int, int]:
    offset = 2
    dimensions = None
    frame_components = 0
    found_scan = scanning = False
    while offset < len(data):
        if scanning:
            marker = _JPEG_SCAN_END.search(data, offset)
            if marker is None:
                break
            offset = marker.start()
            scanning = False
        elif data[offset] != 0xFF:
            break
        while offset < len(data) and data[offset] == 0xFF:
            offset += 1
        if offset == len(data):
            break
        marker_type = data[offset]
        offset += 1
        if marker_type == 0xD9:
            if offset == len(data) and found_scan and dimensions is not None:
                return dimensions
            break
        if marker_type not in _JPEG_SEGMENTS or offset + 2 > len(data):
            break
        length = unpack_from(">H", data, offset)[0]
        end = offset + length
        if length < 2 or end > len(data):
            break
        if marker_type in _JPEG_FRAME_MARKERS:
            if dimensions is not None or marker_type not in (0xC0, 0xC1, 0xC2) or length < 8:
                break
            precision, height, width, components = unpack_from(">BHHB", data, offset + 2)
            if precision != 8 or components not in (1, 3, 4) or length != 8 + 3 * components:
                break
            dimensions = _check_dimensions(width, height)
            frame_components = components
        if marker_type == 0xE2 and length >= 6 and data[offset + 2:offset + 6] == b"MPF\x00":
            raise ImageEnvelopeError("Multi-picture JPEG is not supported.")
        if marker_type == 0xDA:
            scan_components = data[offset + 2] if length >= 8 else 0
            if not 1 <= scan_components <= frame_components or length != 6 + 2 * scan_components:
                break
            found_scan = scanning = True
        offset = end
    raise ImageEnvelopeError("Invalid or unsupported JPEG container.")


def _webp_frame_dimensions(kind: bytes, header: bytes) -> tuple[int, int]:
    if kind == b"VP8L" and len(header) >= 5 and header[0] == 0x2F:
        bits = unpack_from("<I", header, 1)[0]
        if bits >> 29 == 0:
            return _check_dimensions((bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1)
    elif (
        kind == b"VP8 "
        and len(header) == 10
        and header[0] & 1 == 0
        and header[3:6] == b"\x9d\x01\x2a"
    ):
        width, height = unpack_from("<HH", header, 6)
        return _check_dimensions(width & 0x3FFF, height & 0x3FFF)
    raise ImageEnvelopeError("Invalid WebP frame header.")


def _inspect_webp(data: bytes) -> tuple[int, int]:
    if unpack_from("<I", data, 4)[0] != len(data) - 8:
        raise ImageEnvelopeError("Invalid WebP container size.")
    offset = 12
    canvas = frame = None
    while offset + 8 <= len(data):
        kind, length = unpack_from("<4sI", data, offset)
        start = offset + 8
        end = start + length
        next_offset = end + (length % 2)
        if next_offset > len(data) or (length % 2 and data[end] != 0):
            break
        if kind in (b"ANIM", b"ANMF"):
            raise ImageEnvelopeError("Animated images are not supported.")
        if kind == b"VP8X":
            if offset != 12 or length != 10 or data[start + 1:start + 4] != b"\x00" * 3:
                break
            flags = data[start]
            if flags & 0x02:
                raise ImageEnvelopeError("Animated images are not supported.")
            if flags & 0xC1:
                break
            width = int.from_bytes(data[start + 4:start + 7], "little") + 1
            height = int.from_bytes(data[start + 7:start + 10], "little") + 1
            canvas = _check_dimensions(width, height)
        if kind in (b"VP8 ", b"VP8L"):
            if frame is not None:
                break
            frame = _webp_frame_dimensions(kind, data[start:min(start + 10, end)])
        offset = next_offset
    if offset == len(data) and frame is not None and (canvas is None or canvas == frame):
        return frame
    raise ImageEnvelopeError("Invalid WebP container.")

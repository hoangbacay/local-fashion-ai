"""Inspect an approved local SD checkpoint without importing a tensor runtime."""

import argparse
import hashlib
import json
import os
import re
import stat
import sys
from dataclasses import asdict, dataclass
from math import prod
from pathlib import Path
from typing import BinaryIO

_MAX_HEADER_BYTES = 8 * 1024 * 1024
_MAX_RANK = 32
_DTYPE_BYTES = {
    "BOOL": 1, "U8": 1, "I8": 1, "U16": 2, "I16": 2, "F16": 2, "BF16": 2,
    "U32": 4, "I32": 4, "F32": 4, "U64": 8, "I64": 8, "F64": 8,
}
_SD_INPUT_CONV = "model.diffusion_model.input_blocks.0.0.weight"


class ModelVerificationError(ValueError):
    """A verification failure whose message excludes path and header contents."""


@dataclass(frozen=True, slots=True)
class ModelInspection:
    size: int
    sha256: str
    tensor_count: int
    unet_input_channels: int | None
    has_vae: bool
    has_text_encoder: bool


def _unique_keys(entries: list[tuple[str, object]]) -> dict[str, object]:
    values: dict[str, object] = {}
    for key, value in entries:
        if key in values:
            raise ModelVerificationError("Duplicate key in Safetensors header.")
        values[key] = value
    return values


def _read_header(file: BinaryIO, size: int) -> tuple[dict[str, object], int]:
    prefix = file.read(8)
    length = int.from_bytes(prefix, "little")
    if len(prefix) != 8 or not 2 <= length <= min(size - 8, _MAX_HEADER_BYTES):
        raise ModelVerificationError("Safetensors header length is outside the staging limit.")
    raw = file.read(length)
    if len(raw) != length or not raw.startswith(b"{"):
        raise ModelVerificationError("Invalid Safetensors header framing.")
    try:
        header = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_keys)
    except ModelVerificationError:
        raise
    except (ValueError, RecursionError) as error:
        raise ModelVerificationError("Invalid Safetensors header JSON.") from error
    metadata = header.pop("__metadata__", {})
    if not isinstance(metadata, dict) or any(not isinstance(v, str) for v in metadata.values()):
        raise ModelVerificationError("Safetensors metadata values must be strings.")
    if not header:
        raise ModelVerificationError("Safetensors header contains no tensors.")
    return header, size - 8 - length


def _tensor_layout(record: object, payload_size: int) -> tuple[int, int, list[int]]:
    if not isinstance(record, dict) or set(record) != {"dtype", "shape", "data_offsets"}:
        raise ModelVerificationError("Invalid Safetensors tensor descriptor.")
    dtype, shape, offsets = record["dtype"], record["shape"], record["data_offsets"]
    if not isinstance(dtype, str) or dtype not in _DTYPE_BYTES:
        raise ModelVerificationError("Tensor dtype is outside the supported SD checkpoint profile.")
    if (
        not isinstance(shape, list)
        or len(shape) > _MAX_RANK
        or any(type(dim) is not int or not 0 <= dim < 2**63 for dim in shape)
    ):
        raise ModelVerificationError("Invalid or unsupported tensor shape.")
    if (
        not isinstance(offsets, list)
        or len(offsets) != 2
        or any(type(value) is not int for value in offsets)
    ):
        raise ModelVerificationError("Invalid tensor data offsets.")
    start, end = offsets
    if not 0 <= start <= end <= payload_size or end - start != prod(shape) * _DTYPE_BYTES[dtype]:
        raise ModelVerificationError("Tensor range or byte count does not match its descriptor.")
    return start, end, shape


def _file_identity(info: os.stat_result) -> tuple[int, ...]:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _hash_payload(file: BinaryIO, expected_size: int) -> str:
    digest = hashlib.sha256()
    remaining = expected_size
    while remaining:
        chunk = file.read(min(remaining, 1 << 20))
        if not chunk:
            raise ModelVerificationError("Model size changed during hashing.")
        digest.update(chunk)
        remaining -= len(chunk)
    if file.read(1):
        raise ModelVerificationError("Model size changed during hashing.")
    return digest.hexdigest()


def inspect_safetensors(path: Path, expected_size: int, expected_sha256: str) -> ModelInspection:
    """Check exact pinned identity, bounded header and contiguous tensor ranges."""
    if type(expected_size) is not int or expected_size < 10:
        raise ModelVerificationError("Invalid expected model size.")
    if not isinstance(expected_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        raise ModelVerificationError("Invalid expected SHA-256 digest.")
    if path.suffix != ".safetensors":
        raise ModelVerificationError("Model must use the .safetensors extension.")

    try:
        claimed = path.lstat()
        if not stat.S_ISREG(claimed.st_mode):
            raise ModelVerificationError("Model must be a regular local file.")
        flags = os.O_RDONLY
        for flag in ("O_NOFOLLOW", "O_NONBLOCK", "O_BINARY"):
            flags |= getattr(os, flag, 0)
        with os.fdopen(os.open(path, flags), "rb") as file:
            opened = os.fstat(file.fileno())
            if (
                not stat.S_ISREG(opened.st_mode)
                or _file_identity(claimed) != _file_identity(opened)
            ):
                raise ModelVerificationError("Model file changed before verification.")
            if opened.st_size != expected_size:
                raise ModelVerificationError("Model size does not match the expected size.")
            sha256 = _hash_payload(file, expected_size)
            if sha256 != expected_sha256:
                raise ModelVerificationError("Model SHA-256 does not match the expected digest.")
            file.seek(0)
            header, payload_size = _read_header(file, expected_size)
            channels = None
            ranges = []
            for key, value in header.items():
                start, end, shape = _tensor_layout(value, payload_size)
                ranges.append((start, end))
                if key == _SD_INPUT_CONV and len(shape) == 4 and shape[1] in (4, 9):
                    channels = shape[1]
            cursor = 0
            for start, end in sorted(ranges):
                if start != cursor:
                    raise ModelVerificationError("Tensor data ranges overlap or contain a gap.")
                cursor = end
            if cursor != payload_size:
                raise ModelVerificationError("Tensor data ranges do not cover the payload.")
            if _file_identity(opened) != _file_identity(os.fstat(file.fileno())):
                raise ModelVerificationError("Model file changed during verification.")
    except OSError as error:
        raise ModelVerificationError("Cannot read staged model.") from error

    return ModelInspection(
        size=expected_size,
        sha256=sha256,
        tensor_count=len(header),
        unet_input_channels=channels,
        has_vae=any(key.startswith("first_stage_model.") for key in header),
        has_text_encoder=any(key.startswith("cond_stage_model.") for key in header),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--size", type=int, required=True)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        result = inspect_safetensors(args.path, args.size, args.sha256)
    except ModelVerificationError as error:
        print(error, file=sys.stderr)
        return 1
    print(json.dumps(asdict(result), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Read-only verification of the pinned Windows M7 candidate staging."""

import argparse
import hashlib
import json
import os
import stat
from pathlib import Path, PurePosixPath

CATALOG = Path(__file__).resolve().parents[2] / "security/windows-m7.candidate.json"
SOURCE_PLAN = CATALOG.with_name("windows-m7.source-plan.json")


def check_path(path: Path, *, directory: bool) -> os.stat_result:
    info = path.stat(follow_symlinks=False)
    attributes = getattr(info, "st_file_attributes", 0)
    is_type = stat.S_ISDIR if directory else stat.S_ISREG
    if (
        attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
        or path != path.resolve(strict=True)
        or not is_type(info.st_mode)
    ):
        raise ValueError(f"Expected local regular staging entry: {path.name}")
    return info


def check_artifact(staging: Path, name: str, size: int, sha256: str) -> None:
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or "\\" in name or ":" in name:
        raise ValueError("Invalid artifact path in catalog.")
    candidate = staging / path
    for parent in candidate.parents:
        check_path(parent, directory=True)
        if parent == staging:
            break
    claimed = check_path(candidate, directory=False)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(candidate, flags), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if not os.path.samestat(claimed, opened) or opened.st_size != size:
            raise ValueError(f"Artifact changed or has wrong size: {candidate.name}")
        observed = hashlib.file_digest(stream, "sha256").hexdigest()
        after = os.fstat(stream.fileno())
        if (
            observed != sha256 or opened.st_size != after.st_size
            or opened.st_mtime_ns != after.st_mtime_ns or opened.st_ctime_ns != after.st_ctime_ns
        ):
            raise ValueError(f"Artifact differs from catalog: {candidate.name}")


def check_sources(staging: Path) -> None:
    plan = json.loads(SOURCE_PLAN.read_bytes())
    rust, pillow = plan["rust"], plan["pillow"]
    inputs = [
        *(recipe["source"] for recipe in rust["recipes"].values()),
        *rust["distributions"],
        pillow["source"],
        *pillow["native_sources"],
        *pillow["build_wheels"],
    ]
    for row in inputs:
        check_artifact(staging, "sources/" + row["filename"], row["size"], row["sha256"])
    print(f"Matched bytes for {len(inputs)} pinned Windows build inputs.")
    print("HOLD — verify the Windows build host, boundary, and resulting binaries separately.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("staging", type=Path)
    parser.add_argument(
        "--sources", action="store_true", help="check staged sources and toolchain archives only",
    )
    args = parser.parse_args()
    staging = args.staging.absolute()
    check_path(staging, directory=True)
    if args.sources:
        check_sources(staging)
        return 2
    catalog = json.loads(CATALOG.read_bytes())
    for row in catalog["artifacts"]:
        check_artifact(staging, "wheels/" + row["filename"], row["size"], row["sha256"])
    for row in catalog["model_inputs"]:
        check_artifact(staging, row["path"], row["size"], row["sha256"])
    print(
        f"Matched bytes for {len(catalog['artifacts'])} wheel and"
        f" {len(catalog['model_inputs'])} model/config inputs."
    )
    print("HOLD — catalog is for M7 preparation. Local deployment requires separate approval.")
    return 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as error:
        print(f"Artifact verification failed: {error.__class__.__name__}")
        raise SystemExit(1) from None

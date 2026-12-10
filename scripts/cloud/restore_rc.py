"""Verify and reassemble the frozen Linux Cloud RC from a local artifact staging directory."""

import argparse
import asyncio
import base64
import csv
import ctypes
import errno
import hashlib
import json
import os
import platform
import shutil
import socket
import stat
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
FREEZE = ROOT / "security/cloud-rc.freeze.json"
REBUILD = ROOT / "security/cloud-rc.rebuild-v2.json"
TOOL_DIR = Path("/usr/bin")


def digest(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def verified(path: Path, expected: str, size: int | None = None) -> Path:
    if path != path.resolve(strict=True) or not path.is_file():
        raise ValueError(f"Expected a regular non-symlink input: {path.name}")
    if (size is not None and path.stat().st_size != size) or digest(path) != expected:
        raise ValueError(f"Input differs from the recorded pin: {path.name}")
    return path


def profile(use_rebuild: bool = False) -> tuple[dict, dict, dict]:
    freeze = json.loads(FREEZE.read_bytes())
    lock = json.loads((ROOT / freeze["runtime_lock"]).read_bytes())
    if not use_rebuild:
        return freeze, lock, {}
    rebuild = json.loads(REBUILD.read_bytes())
    if rebuild["status"] != "verified_cloud_cpu" or rebuild["baseline_freeze_sha256"] != digest(
        FREEZE
    ):
        raise ValueError("The rebuilt profile has not passed the Cloud CPU gate.")
    freeze["frozen_files_sha256"].update(rebuild["source_overrides"])
    freeze["glibc"] = rebuild["glibc"]
    lock["glibc_runtime"].update(rebuild["glibc_runtime"])
    wheels = {row["filename"]: row for row in lock["wheel_layer"]["packages"]}
    for package in rebuild["rust"].values():
        wheel = package["wheel"]
        wheels[wheel["filename"]].update(wheel)
    return freeze, lock, rebuild


def offline(seccomp: Path) -> None:
    lib = ctypes.CDLL(str(seccomp))
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
    lib.seccomp_load.argtypes = [ctypes.c_void_p]
    lib.seccomp_release.argtypes = [ctypes.c_void_p]

    class Compare(ctypes.Structure):
        _fields_ = [
            ("arg", ctypes.c_uint), ("op", ctypes.c_int),
            ("a", ctypes.c_uint64), ("b", ctypes.c_uint64),
        ]

    ctx = lib.seccomp_init(0x7FFF0000)
    denied = 0x00050000 | errno.EPERM
    if not ctx:
        raise RuntimeError("Could not initialize seccomp.")
    try:
        for name in (
            b"socket", b"connect", b"io_uring_setup", b"io_uring_enter", b"io_uring_register",
        ):
            number = lib.seccomp_syscall_resolve_name(name)
            if number < 0 or lib.seccomp_rule_add(ctx, denied, number, 0):
                raise RuntimeError("Could not configure seccomp.")
        lib.seccomp_rule_add_array.argtypes = [
            ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int,
            ctypes.c_uint, ctypes.POINTER(Compare),
        ]
        # asyncio and Cargo use an anonymous Unix socket pair for local IPC.
        compare = Compare(0, 1, socket.AF_UNIX, 0)
        pair = lib.seccomp_syscall_resolve_name(b"socketpair")
        if pair < 0 or lib.seccomp_rule_add_array(ctx, denied, pair, 1, ctypes.byref(compare)):
            raise RuntimeError("Could not restrict socketpair.")
        if lib.seccomp_load(ctx):
            raise RuntimeError("Could not activate seccomp.")
    finally:
        lib.seccomp_release(ctx)
    for family in (socket.AF_INET, socket.AF_INET6, socket.AF_UNIX):
        try:
            with socket.socket(family):
                raise RuntimeError("Socket restriction probe failed.")
        except PermissionError as error:
            if error.errno != errno.EPERM:
                raise


def wheel_to(path: Path, target: Path, *, ignored_startup: str | None = None) -> None:
    with zipfile.ZipFile(path) as wheel:
        table, = [
            n for n in wheel.namelist() if n.count("/") == 1 and n.endswith(".dist-info/RECORD")
        ]
        rows = list(csv.reader(wheel.read(table).decode("utf-8").splitlines()))
        files = [info.filename for info in wheel.infolist() if not info.is_dir()]
        names = set(files)
        if len(rows) != len(names) or len(names) != len(files):
            raise ValueError("Unexpected wheel manifest.")
        if {n for n, _, _ in rows} != names:
            raise ValueError("Wheel RECORD does not describe all entries.")
        for name, expected, size in rows:
            rel = PurePosixPath(name)
            if (
                rel.is_absolute() or ".." in rel.parts or not rel.parts
                or "\\" in name or name.endswith("/") or rel.parts[0].endswith(".data")
                or (name.endswith(".pth") and name != ignored_startup)
                or stat.S_ISLNK(wheel.getinfo(name).external_attr >> 16)
            ):
                raise ValueError("Wheel contains an unsupported path.")
            data = wheel.read(name)
            encoded = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
            if name == table:
                if expected or size:
                    raise ValueError("Invalid wheel RECORD self-entry.")
            elif expected != "sha256=" + encoded or len(data) != int(size):
                raise ValueError("Wheel member differs from RECORD.")
            if name == ignored_startup:
                continue
            dest = target / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(data)


def metadata_keys(value) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if not key.isascii() or key.startswith("$serde_json::"):
                raise ValueError("Unexpected key in package metadata.")
            metadata_keys(item)
    elif isinstance(value, list):
        for item in value:
            metadata_keys(item)


def unpack(path: Path, destination: Path, decoder: list[str], tmp: Path) -> None:
    destination.mkdir()
    if path.name.endswith(".tar.bz2"):
        with tarfile.open(path, "r:bz2") as archive:
            archive.extractall(destination, filter="data")
        return
    with zipfile.ZipFile(path) as archive:
        names = [f"{kind}-{path.stem}.tar.zst" for kind in ("info", "pkg")]
        if sorted(archive.namelist()) != sorted(["metadata.json", *names]):
            raise ValueError(f"Unexpected Conda archive: {path.name}")
        for name in names:
            with tempfile.TemporaryFile(dir=tmp) as plain:
                with tempfile.TemporaryFile(dir=tmp) as compressed:
                    with archive.open(name) as stream:
                        shutil.copyfileobj(stream, compressed)
                    compressed.seek(0)
                    subprocess.run(decoder, stdin=compressed, stdout=plain, check=True, timeout=120)
                plain.seek(0)
                with tarfile.open(fileobj=plain) as payload:
                    payload.extractall(destination, filter="data")


def check_cache(directory: Path, row: dict) -> None:
    info = directory / "info"
    for path in info.glob("*.json"):
        if path != path.resolve(strict=True) or not path.is_file():
            raise ValueError("Unexpected metadata path.")
        metadata_keys(json.loads(path.read_bytes()))
    index = json.loads((info / "index.json").read_bytes())
    if any(index[k] != row[k] for k in ("name", "version", "build")):
        raise ValueError("Package identity differs from lock.")
    for entry in json.loads((info / "paths.json").read_bytes())["paths"]:
        member = directory / entry["_path"]
        if not member.resolve().is_relative_to(directory):
            raise ValueError("Package path escapes cache.")
        if entry["path_type"] == "hardlink":
            verified(member, entry["sha256"], entry["size_in_bytes"])
        elif entry["path_type"] != "softlink" or not member.is_symlink():
            raise ValueError("Unexpected package path type.")


async def link(cache: Path, installer: Path, target: Path, packages: list[dict]) -> None:
    sys.path.insert(0, str(installer))
    from rattler import PackageRecord, RepoDataRecord, install
    from rattler.package_cache import PackageCache, ValidationMode

    records = []
    absent = target.parent / "no-source-archives"
    for row in packages:
        archive = row["filename"]
        stem = archive.removesuffix(".conda").removesuffix(".tar.bz2")
        record = PackageRecord.from_index_json(cache / stem / "info/index.json", size=row["size"])
        records.append(RepoDataRecord(
            record, archive, (absent / archive).as_uri(), "https://conda.anaconda.org/conda-forge",
        ))
    source = PackageCache.new_layered([cache], validation_mode=ValidationMode.full())
    inventory = await source.index()
    if absent.exists() or not all(inventory.contains_record(record) for record in records):
        raise ValueError("Local package cache incomplete.")
    await install(
        records, target_prefix=target, package_cache=source,
        execute_link_scripts=False, show_progress=False,
    )
    linked = [json.loads(p.read_bytes()) for p in (target / "conda-meta").glob("*.json")]
    keys = ("name", "version", "build")
    if {tuple(r[k] for k in keys) for r in linked} != {tuple(r[k] for k in keys) for r in packages}:
        raise ValueError("Installed prefix differs from lock.")


def assemble(stage: Path, destination: Path, freeze: dict, lock: dict) -> None:
    if sys.platform != "linux" or platform.machine() != "x86_64" or not sys.flags.no_site:
        raise RuntimeError("Use the frozen Cloud host with Python -I -S.")
    for filename, sha in freeze["host_tools_sha256"].items():
        if digest(Path(filename)) != sha:
            raise RuntimeError(f"Host tool differs from Cloud pin: {Path(filename).name}")
    os.umask(0o077)
    destination.mkdir()
    tmp = destination / "tmp"
    tmp.mkdir()
    os.environ.clear()
    os.environ.update(HOME=str(tmp), TMPDIR=str(tmp), PATH="/usr/bin:/bin", LC_ALL="C.UTF-8")
    offline(Path("/usr/lib/x86_64-linux-gnu/libseccomp.so.2"))
    glibc = destination / "debian"
    subprocess.run([
        str(TOOL_DIR / "dpkg-deb"), "-x", str(stage / freeze["glibc"]["path"]), str(glibc),
    ], check=True, timeout=45)
    libdir = glibc / "usr/lib/x86_64-linux-gnu"
    loader = verified(libdir / "ld-linux-x86-64.so.2", lock["glibc_runtime"]["loader_sha256"])
    verified(libdir / "libc.so.6", lock["glibc_runtime"]["libc_sha256"])
    cache = destination / "cache"
    cache.mkdir()
    bootstrap = [str(TOOL_DIR / "zstd"), "-qdc"]
    seeds = {item["name"]: item for item in lock["packages"] if item["name"] in ("zstd", "libzlib")}
    for row in seeds.values():
        archive = stage / "conda" / row["filename"]
        entry = cache / archive.stem
        unpack(archive, entry, bootstrap, tmp)
        check_cache(entry, row)
    dec = cache / Path(seeds["zstd"]["filename"]).stem
    zlib = cache / Path(seeds["libzlib"]["filename"]).stem / "lib"
    decoder = [
        str(loader), "--library-path", f"{libdir}:{dec / 'lib'}:{zlib}",
        str(dec / "bin/zstd"), "-qdc",
    ]
    for row in lock["packages"]:
        if row["name"] not in seeds:
            archive = stage / "conda" / row["filename"]
            stem = archive.name.removesuffix(".conda").removesuffix(".tar.bz2")
            entry = cache / stem
            unpack(archive, entry, decoder, tmp)
            check_cache(entry, row)
    installer = destination / "installer"
    wheel_to(stage / freeze["installer"]["path"], installer)
    asyncio.run(link(cache, installer, destination / "conda", lock["packages"]))
    for row in lock["wheel_layer"]["packages"]:
        wheel_to(stage / "wheels" / row["filename"], destination / "wheels")
    print(
        f"Linked {len(lock['packages'])} Conda packages"
        f" and {len(lock['wheel_layer']['packages'])} wheels."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--assemble", type=Path, metavar="NEW_DIRECTORY")
    parser.add_argument("--rebuild-v2", action="store_true")
    args = parser.parse_args()
    stage = args.stage.resolve(strict=True)
    freeze, lock, _ = profile(args.rebuild_v2)
    for name, sha in freeze["frozen_files_sha256"].items():
        verified(ROOT / name, sha)
    for row in lock["packages"]:
        verified(stage / "conda" / row["filename"], row["sha256"], row["size"])
    for row in lock["wheel_layer"]["packages"]:
        verified(stage / "wheels" / row["filename"], row["sha256"], row["size_bytes"])
    for row in [freeze["glibc"], freeze["installer"], *freeze["model_inputs"]]:
        verified(stage / row["path"], row["sha256"], row.get("size"))
    print("Frozen runtime and model staging hashes match.")
    if args.assemble is not None:
        path = args.assemble.absolute()
        if not path.parent.is_dir() or path.parent.resolve() != path.parent:
            raise ValueError("Choose a new directory in an existing local parent directory.")
        assemble(stage, path, freeze, lock)


if __name__ == "__main__":
    main()

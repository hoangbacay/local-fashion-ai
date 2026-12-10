"""Stage locked Rust sources and build Cloud RC extensions without running the outputs."""

import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

from repack_rc_rust import PROFILE
from restore_rc import ROOT, digest, offline, profile, verified
from stage_rc import acquire

_MANIFESTS = {
    "safetensors": "bindings/python/Cargo.toml",
    "tokenizers": "bindings/python/Cargo.toml",
    "pydantic-core": "Cargo.toml",
    "hf-xet": "hf_xet/Cargo.toml",
    "kernels": "Cargo.toml",
}
_METADATA_NAMES = {"safetensors": "cargo", "pydantic-core": "pydantic"}
_SECCOMP = Path("/usr/lib/x86_64-linux-gnu/libseccomp.so.2")


def _extract(archive: tarfile.TarFile, target: Path, root_name: str) -> None:
    for member in archive.getmembers():
        path = PurePosixPath(member.name)
        if not path.parts or path.parts[0] != root_name:
            raise ValueError(f"Unexpected source archive root: {root_name}")
    archive.extractall(target, filter="data")


def _vendor_checksum(target: Path, package: str | None) -> None:
    files = {path.relative_to(target).as_posix(): digest(path)
             for path in sorted(target.rglob("*")) if path.is_file()}
    (target / ".cargo-checksum.json").write_text(
        json.dumps({"files": files, "package": package}), encoding="utf-8",
    )


def _vendor_git(build: Path, pin: dict) -> None:
    repository = build / "hf-hub-git"
    repository.mkdir()
    subprocess.run(["git", "init", "--quiet", str(repository)], check=True)
    stub = ["git", "-C", str(repository)]
    subprocess.run([*stub, "fetch", "--quiet", "--depth=1", pin["repository"], pin["commit"]],
                   check=True)
    subprocess.run([*stub, "fsck", "--full", "--no-dangling"], check=True)
    revision = subprocess.check_output(
        [*stub, "rev-parse", "FETCH_HEAD^{commit}", "FETCH_HEAD^{tree}"], text=True,
    ).splitlines()
    if revision != [pin["commit"], pin["tree"]]:
        raise ValueError("The hf-hub source revision differs from its pin.")
    vendor = build / "git-vendor"
    vendor.mkdir()
    destination = vendor / "hf-hub"
    body = subprocess.check_output(
        [*stub, "archive", "--prefix=hf-hub/", "FETCH_HEAD:hf-hub"],
    )
    with tarfile.open(fileobj=io.BytesIO(body), mode="r:") as archive:
        _extract(archive, vendor, "hf-hub")
    _vendor_checksum(destination, None)


def _prepare(build: Path, cache: Path, recipe: dict, freeze: dict, packages: list[str],
             compiler_path: Path) -> None:
    source_tree = build / "source"
    vendor = build / "vendor"
    tools = build / "toolchain"
    home = build / "cargo-home"
    for path in (source_tree, vendor, tools, home):
        path.mkdir()
    native = recipe["native_builds"]
    crate_pins = {}
    for package in packages:
        pin = native[package]
        lock = verified(ROOT / pin["cargo_lock"], pin["cargo_lock_sha256"])
        for row in tomllib.loads(lock.read_text(encoding="utf-8"))["package"]:
            if "checksum" not in row:
                continue
            name, version = row["name"], row["version"]
            if row["source"] != "registry+https://github.com/rust-lang/crates.io-index":
                raise ValueError(f"Unexpected Cargo registry for {name}.")
            if crate_pins.setdefault((name, version), row["checksum"]) != row["checksum"]:
                raise ValueError(f"Conflicting crate digests for {name} {version}.")

    def vendor_crate(item: tuple[tuple[str, str], str]) -> None:
        (name, version), checksum = item
        stem = f"{name}-{version}"
        rel = f"crates/{stem}.crate"
        stem_path = cache / rel
        # crate archive checksums are supplied by Cargo.lock, without a byte count.
        acquire(cache, rel, checksum, None, f"https://static.crates.io/crates/{name}/{stem}.crate")
        with tarfile.open(stem_path, "r:gz") as archive:
            _extract(archive, vendor, stem)
        _vendor_checksum(vendor / stem, checksum)

    def pinned_source(pin: dict) -> Path:
        name = pin["filename"]
        size = pin.get("size_bytes", pin.get("size"))
        acquire(cache, name, pin["sha256"], size, pin["url"])
        return cache / name

    with ThreadPoolExecutor(max_workers=8) as pool:
        for _ in pool.map(vendor_crate, sorted(crate_pins.items())):
            pass
    for row in recipe["toolchain"]["verified_debs"]:
        name = PurePosixPath(row["Filename"]).name
        acquire(cache, name, row["SHA256"], int(row["Size"]), row["url"])
        subprocess.run(["/usr/bin/dpkg-deb", "-x", str(cache / name), str(tools)], check=True)
    for package in packages:
        pin = native[package]
        source = pinned_source(pin["source"])
        with tarfile.open(source, "r:gz") as archive:
            _extract(archive, source_tree, source.name.removesuffix(".tar.gz"))
        pinned_source(freeze["upstream_wheels_for_metadata_only"][package])
    config = (
        "[source.crates-io]\nreplace-with = 'vendored'\n"
        f"[source.vendored]\ndirectory = {json.dumps(str(compiler_path / 'vendor'))}\n"
    )
    if "kernels" in packages:
        license_pin = freeze["kernels_license"]
        acquire(cache, license_pin["filename"], license_pin["sha256"], license_pin["size"],
                license_pin["url"], origins={"raw.githubusercontent.com"})
        license_file = cache / license_pin["filename"]
        shutil.copyfile(license_file, build / license_file.name)
        git_pin = native["kernels"]["git_dependency"]
        _vendor_git(build, git_pin)
        config += (
            f"[source.hf-hub-git]\ngit = {json.dumps(git_pin['repository'])}\n"
            f"rev = {json.dumps(git_pin['commit'])}\n"
            "replace-with = 'git-vendored'\n"
            f"[source.git-vendored]\ndirectory = {json.dumps(str(compiler_path / 'git-vendor'))}\n"
        )
    (home / "config.toml").write_text(config, encoding="utf-8")


def _build_one(build: Path, package: str, pin: dict, python: str) -> bool:
    source = build / "source" / pin["source"]["filename"].removesuffix(".tar.gz")
    manifest = source / _MANIFESTS[package]
    lock = verified(manifest.with_name("Cargo.lock"), pin["upstream_cargo_lock_sha256"])
    shutil.copyfile(verified(ROOT / pin["cargo_lock"], pin["cargo_lock_sha256"]), lock)
    _, _, target, log, _ = PROFILE[package]
    toolchain = build / "toolchain/usr"
    home = build / "cargo-home"
    env = {
        "PATH": f"{toolchain}/bin:/usr/bin:/bin",
        "LD_LIBRARY_PATH": str(toolchain / "lib/x86_64-linux-gnu"),
        "LC_ALL": "C.UTF-8",
        "CARGO_HOME": str(home),
        "HOME": str(home),
        "PYO3_PYTHON": python,
        "SOURCE_DATE_EPOCH": "1796688000",
        "CARGO_TARGET_DIR": str(build / target),
        "CARGO_NET_OFFLINE": "true",
    }
    if package == "pydantic-core":
        env["RUSTFLAGS"] = "-C force-frame-pointers=yes"
    common = ["--manifest-path", str(manifest), "--locked", "--offline",
              "--features", ",".join(pin["build_features"])]
    cargo = str(toolchain / "bin/cargo")
    selection = ["-p", "kernels-python"] if package == "kernels" else []
    with (build / f"{log}.jsonl").open("x") as output:
        subprocess.run(
            [cargo, "build", "--release", "--message-format=json", "--jobs", "4",
             *common, *selection], cwd=source, env=env, stdout=output, check=True,
        )
    metadata = _METADATA_NAMES.get(package, package)
    with (build / f"{metadata}-metadata.json").open("x") as output:
        subprocess.run(
            [cargo, "metadata", "--format-version", "1", *common],
            cwd=source, env=env, stdout=output, check=True,
        )
    binary = build / target / "release" / pin["elf"]["filename"]
    actual = digest(binary)
    matches = actual == pin["elf"]["sha256"] and binary.stat().st_size == pin["elf"]["size_bytes"]
    print(f"{package}: {actual} ({'recorded pin matches' if matches else 'quarantined mismatch'})",
          flush=True)
    return matches


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("cache", type=Path)
    parser.add_argument("packages", nargs="*")
    parser.add_argument("--rebuild-v2", action="store_true")
    phase = parser.add_mutually_exclusive_group()
    phase.add_argument("--prepare-only", action="store_true")
    phase.add_argument("--compile-only", action="store_true")
    args = parser.parse_args()
    packages = args.packages or list(_MANIFESTS)
    if len(set(packages)) != len(packages) or set(packages) - _MANIFESTS.keys():
        parser.error("Choose distinct packages from: " + ", ".join(_MANIFESTS))
    build, cache = args.build.absolute(), args.cache.absolute()
    for path in (build, cache):
        if path.resolve() != path or path == ROOT or ROOT in path.parents:
            raise ValueError("Use a regular directory outside Git for all artifacts.")
    if cache == build or build in cache.parents or cache in build.parents:
        raise ValueError("Use separate directories for the build and the download cache.")
    os.umask(0o077)
    freeze, _, rebuild = profile(args.rebuild_v2)
    compiler_path = Path(rebuild["build_path"]) if rebuild else build
    if not args.prepare_only and build != compiler_path:
        raise ValueError("Use the recorded absolute build path for the rebuilt profile.")
    manifests = ("security/rust-remediation.json", "security/pillow-linux-source-build.json")
    for name in manifests:
        verified(ROOT / name, freeze["frozen_files_sha256"][name])
    for name, sha256 in freeze["host_tools_sha256"].items():
        verified(Path(name).resolve(), sha256)
    pillow = json.loads((ROOT / "security/pillow-linux-source-build.json").read_bytes())
    verified(Path(sys.executable).resolve(), pillow["toolchain"]["python"]["binary_sha256"])
    for name, sha256 in pillow["toolchain"]["executables"].items():
        verified(Path(name).resolve(), sha256)
    recipe = json.loads((ROOT / "security/rust-remediation.json").read_bytes())
    if rebuild:
        for package in packages:
            recipe["native_builds"][package]["elf"] = rebuild["rust"][package]["elf"]
    if not args.compile_only:
        build.mkdir()
        cache.mkdir(parents=True, exist_ok=True)
        _prepare(build, cache, recipe, freeze, packages, compiler_path)
    if args.prepare_only:
        return 0
    offline(_SECCOMP)
    outcome = [_build_one(build, p, recipe["native_builds"][p], sys.executable) for p in packages]
    return 0 if all(outcome) else 2


if __name__ == "__main__":
    raise SystemExit(main())

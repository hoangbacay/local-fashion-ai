"""Build the five locked Rust extensions without importing the candidate wheels."""

import base64
import csv
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from stage_m7_sources import _ROOT, _extract, load_plan, verified

# isort: split
from repack_rc_rust import PROFILE, sbom
from restore_rc import digest, wheel_to

_TARGET = "x86_64-pc-windows-msvc"
_PROFILE = {
    "safetensors": ("bindings/python/Cargo.toml", "safetensors-python"),
    "tokenizers": ("bindings/python/Cargo.toml", "tokenizers-python"),
    "pydantic-core": ("Cargo.toml", "pydantic-core"),
    "hf-xet": ("hf_xet/Cargo.toml", "hf_xet"),
    "kernels": ("Cargo.toml", "kernels-python"),
}


def toolchain(stage: Path, plan: dict) -> Path:
    install = stage / "rust-toolchain"
    for pin in plan["rust"]["distributions"]:
        archive = verified(stage / "sources" / pin["filename"], pin["sha256"], pin["size"])
        component = stage / f"rust-{pin['name']}"
        component.mkdir()
        name = archive.name.removesuffix(".tar.xz")
        with tarfile.open(archive, "r:xz") as stream:
            _extract(stream, component, name)
        part = f"rust-std-{_TARGET}" if pin["name"] == "rust-std" else pin["name"]
        for directory in (component / name / part).iterdir():
            if directory.name in ("bin", "lib", "libexec"):
                shutil.copytree(directory, install / directory.name, dirs_exist_ok=True)
    return install


def pack(wheel: Path, files: dict[str, bytes]) -> None:
    metadata, = [name for name in files if name.endswith(".dist-info/METADATA")]
    record = metadata.removesuffix("METADATA") + "RECORD"
    table = io.StringIO()
    out = csv.writer(table, lineterminator="\n")
    for name, contents in sorted(files.items()):
        sha = base64.urlsafe_b64encode(hashlib.sha256(contents).digest()).decode().rstrip("=")
        out.writerow([name, f"sha256={sha}", len(contents)])
    out.writerow([record, "", ""])
    files[record] = table.getvalue().encode()
    with ZipFile(wheel, "x", compression=ZIP_DEFLATED) as archive:
        for name, contents in sorted(files.items()):
            item = ZipInfo(name, (2026, 12, 8, 0, 0, 0))
            item.external_attr = 0o100644 << 16
            archive.writestr(item, contents, compress_type=ZIP_DEFLATED)
    wheel_to(wheel, wheel.parent / (wheel.stem + "-record-check"))


def build_rust(stage: Path, env: dict[str, str], plan: dict) -> list[dict]:
    rust = stage / "cargo-build"
    source_root = rust / "source"
    source_root.mkdir()
    outputs = stage / "candidate-wheels"
    outputs.mkdir(exist_ok=True)
    native = json.loads((_ROOT / "security/rust-remediation.json").read_bytes())["native_builds"]
    freeze = json.loads((_ROOT / "security/cloud-rc.freeze.json").read_bytes())
    catalog = json.loads((_ROOT / "security/windows-m7.candidate.json").read_bytes())
    official = {row["name"]: row for row in catalog["artifacts"] if row["name"] in _PROFILE}
    cargo = toolchain(stage, plan) / "bin"
    env = env | {
        "PATH": str(cargo) + os.pathsep + env["PATH"],
        "CARGO_HOME": str(rust / "cargo-home"),
        "CARGO_NET_OFFLINE": "true",
        "PYO3_PYTHON": sys.executable,
        "AWS_LC_SYS_NO_ASM": "1",
        "AWS_LC_SYS_PREBUILT_NASM": "0",
    }
    identity = subprocess.check_output([str(cargo / "rustc.exe"), "-vV"], env=env, text=True)
    version = subprocess.check_output([str(cargo / "cargo.exe"), "-V"], env=env, text=True)
    if "release: 1.98.1" not in identity or f"host: {_TARGET}" not in identity:
        raise ValueError("Unexpected Rust native release or target.")
    if not version.startswith("cargo 1.98.1 "):
        raise ValueError("Unexpected Cargo release.")
    print(identity, version, flush=True)
    evidence = []
    for name, (manifest_name, package) in _PROFILE.items():
        recipe = plan["rust"]["recipes"][name]
        src = recipe["source"]
        source_name = src["filename"].removesuffix(".tar.gz")
        source = source_root / source_name
        archive = verified(stage / "sources" / src["filename"], src["sha256"], src["size"])
        with tarfile.open(archive, "r:gz") as stream:
            _extract(stream, source_root, source_name)
        manifest = source / manifest_name
        lock = verified(_ROOT / recipe["cargo_lock"], recipe["cargo_lock_sha256"])
        verified(manifest.with_name("Cargo.lock"), native[name]["upstream_cargo_lock_sha256"])
        shutil.copyfile(lock, manifest.with_name("Cargo.lock"))
        module, py, target, log, extension = PROFILE[name]
        target_path = rust / target
        flags = "-C link-arg=/Brepro"
        if name == "pydantic-core":
            flags += " -C force-frame-pointers=yes"
        child = env | {"CARGO_TARGET_DIR": str(target_path), "RUSTFLAGS": flags}
        common = [
            "--manifest-path", str(manifest), "--locked", "--offline",
            "--features", ",".join(recipe["build_features"]),
        ]
        exe = str(cargo / "cargo.exe")
        events = rust / f"{log}.jsonl"
        with events.open("x", encoding="utf-8") as output:
            subprocess.run(
                [exe, "build", "--release", "--target", _TARGET, "--lib", "--jobs", "4",
                 "-p", package, "--message-format=json", *common],
                cwd=source, env=child, stdout=output, check=True,
            )
        metadata = rust / f"{name}-metadata.json"
        with metadata.open("x", encoding="utf-8") as output:
            subprocess.run(
                [exe, "metadata", "--format-version=1", "--filter-platform", _TARGET, *common],
                cwd=source, env=child, stdout=output, check=True,
            )
        pin = official[name]
        info = f"{source_name}.dist-info"
        upstream = verified(
            stage / "metadata-only" / pin["filename"], pin["sha256"], pin["size"],
        )
        files = {
            p.relative_to(source / py).as_posix(): p.read_bytes()
            for p in sorted((source / py / module).rglob("*")) if p.is_file()
        }
        filename = native[name]["elf"]["filename"].removeprefix("lib").removesuffix(".so")
        binary = target_path / _TARGET / "release" / (filename + ".dll")
        extension = extension.removesuffix(".abi3")
        files[f"{module}/{extension}.cp314-win_amd64.pyd"] = binary.read_bytes()
        license_file = source / ("tokenizers/LICENSE" if name == "tokenizers" else "LICENSE")
        if name == "kernels":
            license_pin = freeze["kernels_license"]
            license_file = verified(
                stage / "sources" / license_pin["filename"], license_pin["sha256"],
                license_pin["size"],
            )
        files[f"{info}/licenses/LICENSE"] = license_file.read_bytes()
        if name == "tokenizers":
            onig = rust / "vendor/onig_sys-69.9.3/oniguruma/COPYING"
            files[f"{info}/licenses/Oniguruma-COPYING"] = onig.read_bytes()
        with ZipFile(upstream) as archive:
            files[f"{info}/METADATA"] = archive.read(f"{info}/METADATA")
            if name == "hf-xet":
                files[f"{module}/__init__.py"] = archive.read(f"{module}/__init__.py")
            if name == "kernels":
                files[f"{info}/entry_points.txt"] = archive.read(f"{info}/entry_points.txt")
        files[f"{info}/WHEEL"] = (
            b"Wheel-Version: 1.0\nGenerator: local-fashion-ai-verified-cargo\n"
            b"Root-Is-Purelib: false\nTag: cp314-cp314-win_amd64\n"
        )
        bom = sbom(module, pin["version"], name, lock, metadata, events).encode()
        files[f"{info}/sboms/{module}.cdx.json"] = bom
        wheel = outputs / f"{source_name}-cp314-cp314-win_amd64.whl"
        pack(wheel, files)
        evidence.append({
            "wheel": wheel.name, "wheel_sha256": digest(wheel), "size": wheel.stat().st_size,
            "pe_sha256": digest(binary), "sbom_sha256": hashlib.sha256(bom).hexdigest(),
            "components": len(json.loads(bom)["components"]), "flags": flags,
            "cargo_lock_sha256": recipe["cargo_lock_sha256"], "features": recipe["build_features"],
        })
        print(json.dumps(evidence[-1]), flush=True)
    return evidence


if __name__ == "__main__":
    if os.name != "nt":
        raise SystemExit("The native M7 build requires the reviewed Windows runner.")
    result = build_rust(Path(sys.argv[1]).resolve(strict=True), dict(os.environ), load_plan())
    print(json.dumps(result, indent=2))

"""Assemble the frozen Linux Rust wheels from verified Cargo outputs and upstream metadata."""

import argparse
import base64
import csv
import hashlib
import io
import json
import tomllib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from restore_rc import ROOT, digest, profile, verified

PROFILE = {
    "safetensors": ("safetensors", "py_src", "target", "build", "_safetensors_rust.abi3"),
    "tokenizers": ("tokenizers", "py_src", "target-tokenizers", "tokenizers-build", "tokenizers"),
    "pydantic-core": (
        "pydantic_core", "python", "target-pydantic", "pydantic-build", "_pydantic_core",
    ),
    "hf-xet": ("hf_xet", "_generated", "target-hf-xet", "hf-xet-build", "hf_xet"),
    "kernels": ("kernels", "src", "target-kernels", "kernels-build", "_rust"),
}
TAG = "cp312-cp312-linux_x86_64"


def sbom(dist: str, version: str, package: str, lock: Path, meta: Path, log: Path) -> str:
    events = [json.loads(line) for line in log.read_text().splitlines()]
    if not events or events[-1] != {"reason": "build-finished", "success": True}:
        raise ValueError(f"No completed Cargo build for {package}.")
    compiled = {
        e["package_id"] for e in events if e["reason"] == "compiler-artifact"
        and e["target"]["kind"] != ["custom-build"]
    }
    metadata = json.loads(meta.read_bytes())
    pins = {
        (p["name"], p["version"]): p.get("checksum")
        for p in tomllib.loads(lock.read_text())["package"]
    }
    components = {}
    for p in metadata["packages"]:
        if p["id"] in compiled:
            name, pv = p["name"], p["version"]
            ref = f"pkg:cargo/{name}@{pv}"
            row = {"type": "library", "bom-ref": ref, "name": name, "version": pv, "purl": ref}
            if p.get("license"):
                row["licenses"] = [{"expression": p["license"]}]
            if sha := pins[name, pv]:
                row["hashes"] = [{"alg": "SHA-256", "content": sha}]
            components[p["id"]] = row
    graph = [
        {
            "ref": components[n["id"]]["bom-ref"],
            "dependsOn": sorted(
                components[d]["bom-ref"] for d in n["dependencies"] if d in components
            ),
        }
        for n in metadata["resolve"]["nodes"] if n["id"] in components
    ]
    body = {
        "bomFormat": "CycloneDX", "specVersion": "1.5", "version": 1,
        "metadata": {"component": {
            "type": "library", "name": dist, "version": version,
            "purl": f"pkg:pypi/{dist}@{version}",
        }},
        "components": sorted(components.values(), key=lambda x: x["bom-ref"]),
        "dependencies": sorted(graph, key=lambda x: x["ref"]),
    }
    return json.dumps(body, indent=2, sort_keys=True) + "\n"


def repack(
    package: str, build: Path, upstream: Path, output: Path, recipe: dict, kernels_license: dict,
) -> None:
    module, py, target, event_name, extension = PROFILE[package]
    source = build / "source" / recipe["source"]["filename"].removesuffix(".tar.gz")
    dist = source.name
    info = f"{dist}.dist-info"
    license_source = source / ("tokenizers/LICENSE" if package == "tokenizers" else "LICENSE")
    if package == "kernels":
        license_source = verified(
            build / kernels_license["filename"], kernels_license["sha256"], kernels_license["size"],
        )
    data = {
        p.relative_to(source / py).as_posix(): p.read_bytes()
        for p in sorted((source / py / module).rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    }
    binary = recipe["elf"]
    ext = verified(build / target / "release" / binary["filename"], binary["sha256"])
    if package != "safetensors":
        extension += ".cpython-312-x86_64-linux-gnu"
    data[f"{module}/{extension}.so"] = ext.read_bytes()
    data[f"{info}/licenses/LICENSE"] = license_source.read_bytes()
    if package == "tokenizers":
        onig = build / "vendor/onig_sys-69.9.3/oniguruma/COPYING"
        data[f"{info}/licenses/Oniguruma-COPYING"] = onig.read_bytes()
    with ZipFile(upstream) as official:
        data[f"{info}/METADATA"] = official.read(f"{info}/METADATA")
        if package == "hf-xet":
            data[f"{module}/__init__.py"] = official.read(f"{module}/__init__.py")
        if package == "kernels":
            data[f"{info}/entry_points.txt"] = official.read(f"{info}/entry_points.txt")
    data[f"{info}/WHEEL"] = (
        f"Wheel-Version: 1.0\nGenerator: local-fashion-ai-verified-cargo\n"
        f"Root-Is-Purelib: false\nTag: {TAG}\n"
    ).encode()
    name = {
        "safetensors": "safetensors-python", "pydantic-core": "pydantic",
    }.get(package, package)
    meta = build / ("cargo-metadata.json" if package == "safetensors" else f"{name}-metadata.json")
    lock = verified(ROOT / recipe["cargo_lock"], recipe["cargo_lock_sha256"])
    version = dist.rsplit("-", 1)[1]
    data[f"{info}/sboms/{name}.cdx.json"] = sbom(
        module, version, package, lock, meta, build / f"{event_name}.jsonl",
    ).encode()
    table = io.StringIO()
    writer = csv.writer(table, lineterminator="\n")
    for path, contents in sorted(data.items()):
        key = base64.urlsafe_b64encode(hashlib.sha256(contents).digest()).decode().rstrip("=")
        writer.writerow([path, f"sha256={key}", len(contents)])
    record = f"{info}/RECORD"
    writer.writerow([record, "", ""])
    data[record] = table.getvalue().encode()
    pin = recipe["wheel"]
    dest = output / pin["filename"]
    with ZipFile(dest, "x", compression=ZIP_DEFLATED) as wheel:
        for path, contents in sorted(data.items()):
            entry = ZipInfo(path, (2026, 12, 8, 0, 0, 0))
            entry.external_attr = 0o100644 << 16
            wheel.writestr(entry, contents, compress_type=ZIP_DEFLATED)
    if digest(dest) != pin["sha256"] or dest.stat().st_size != pin["size_bytes"]:
        raise ValueError(f"Wheel differs from recorded digest: {dest.name}")
    print(f"{dest.name} matches the recorded digest.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build_root", type=Path)
    parser.add_argument("upstream_wheel_dir", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rebuild-v2", action="store_true")
    args = parser.parse_args()
    freeze, _, rebuild = profile(args.rebuild_v2)
    manifest = ROOT / "security/rust-remediation.json"
    verified(manifest, freeze["frozen_files_sha256"]["security/rust-remediation.json"])
    builds = json.loads((ROOT / "security/rust-remediation.json").read_bytes())["native_builds"]
    args.output.mkdir()
    for package in PROFILE:
        pin = freeze["upstream_wheels_for_metadata_only"][package]
        wheel = verified(
            args.upstream_wheel_dir.resolve(strict=True) / pin["filename"],
            pin["sha256"], pin["size_bytes"],
        )
        recipe = builds[package]
        if rebuild:
            reviewed = rebuild["rust"][package]
            recipe = recipe | {"elf": reviewed["elf"], "wheel": reviewed["wheel"]}
        repack(
            package, args.build_root.resolve(strict=True), wheel, args.output, recipe,
            freeze["kernels_license"],
        )


if __name__ == "__main__":
    main()

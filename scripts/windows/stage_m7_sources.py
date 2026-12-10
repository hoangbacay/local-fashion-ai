"""Acquire pinned M7 source inputs and prepare an offline Cargo vendor tree."""

import argparse
import json
import sys
import tarfile
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_ROOT / "scripts/cloud"))

from rebuild_rc_rust import _extract, _vendor_checksum, _vendor_git  # noqa: E402
from restore_rc import verified  # noqa: E402
from stage_rc import acquire  # noqa: E402

_ORIGINS = {
    "files.pythonhosted.org", "github.com", "static.crates.io", "static.rust-lang.org",
    "storage.googleapis.com", "zlib.net", "raw.githubusercontent.com", "cmake.org",
}


def load_plan() -> dict:
    return json.loads((_ROOT / "security/windows-m7.source-plan.json").read_bytes())


def stage_sources(stage: Path, plan: dict) -> None:
    rust, pillow = plan["rust"], plan["pillow"]
    rows = [
        *(recipe["source"] for recipe in rust["recipes"].values()),
        *rust["distributions"], pillow["source"], *pillow["native_sources"],
        *pillow["build_wheels"],
    ]
    freeze = json.loads((_ROOT / "security/cloud-rc.freeze.json").read_bytes())
    license_file = freeze["kernels_license"]
    catalog = json.loads((_ROOT / "security/windows-m7.candidate.json").read_bytes())
    metadata_wheels = [
        row for row in catalog["artifacts"] if row["name"] in rust["recipes"]
    ]
    if len(metadata_wheels) != len(rust["recipes"]):
        raise ValueError("The Windows metadata-only wheel set differs from the source plan.")
    with ThreadPoolExecutor(max_workers=6) as pool:
        tasks = [
            pool.submit(
                acquire, stage, f"{kind}/{row['filename']}", row["sha256"], row["size"],
                row["url"], origins=_ORIGINS,
            )
            for kind, pins in (
                ("sources", [*rows, license_file]), ("metadata-only", metadata_wheels),
            )
            for row in pins
        ]
        for task in tasks:
            task.result()
    print(f"Verified {len(rows)} source inputs, a license and {len(metadata_wheels)} wheels.")


def stage_vendor(stage: Path, plan: dict) -> None:
    rust = plan["rust"]["recipes"]
    crates = {}
    for recipe in rust.values():
        lock = verified(_ROOT / recipe["cargo_lock"], recipe["cargo_lock_sha256"])
        for row in tomllib.loads(lock.read_text(encoding="utf-8"))["package"]:
            if "checksum" not in row:
                continue
            key = (row["name"], row["version"])
            if row["source"] != "registry+https://github.com/rust-lang/crates.io-index":
                raise ValueError(f"Unexpected Cargo source for {key[0]}.")
            if crates.setdefault(key, row["checksum"]) != row["checksum"]:
                raise ValueError(f"Conflicting Cargo digests for {key[0]}.")
    build = stage / "cargo-build"
    build.mkdir()
    vendor = build / "vendor"
    vendor.mkdir()

    def stage_crate(item: tuple[tuple[str, str], str]) -> None:
        (name, version), sha = item
        stem = f"{name}-{version}"
        rel = f"crates/{stem}.crate"
        acquire(
            stage, rel, sha, None, f"https://static.crates.io/crates/{name}/{stem}.crate",
            origins=_ORIGINS,
        )
        with tarfile.open(stage / rel, "r:gz") as archive:
            _extract(archive, vendor, stem)
        _vendor_checksum(vendor / stem, sha)

    with ThreadPoolExecutor(max_workers=8) as pool:
        for _ in pool.map(stage_crate, sorted(crates.items())):
            pass
    git_pin = rust["kernels"]["git_dependency"]
    _vendor_git(build, git_pin)
    home = build / "cargo-home"
    home.mkdir()
    (home / "config.toml").write_text(
        "[source.crates-io]\nreplace-with = 'vendored'\n"
        f"[source.vendored]\ndirectory = {json.dumps(str(vendor))}\n"
        f"[source.hf-hub-git]\ngit = {json.dumps(git_pin['repository'])}\n"
        f"rev = {json.dumps(git_pin['commit'])}\n"
        "replace-with = 'git-vendored'\n"
        f"[source.git-vendored]\ndirectory = {json.dumps(str(build / 'git-vendor'))}\n",
        encoding="utf-8",
    )
    print(f"Verified and vendored {len(crates)} registry archives and the pinned hf-hub tree.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("staging", type=Path)
    parser.add_argument("--vendor", action="store_true")
    args = parser.parse_args()
    stage = args.staging.absolute()
    if stage.resolve() != stage or stage == _ROOT or _ROOT in stage.parents:
        raise ValueError("Use a regular staging directory outside the Git checkout.")
    stage.mkdir(exist_ok=True)
    plan = load_plan()
    stage_sources(stage, plan)
    if args.vendor:
        stage_vendor(stage, plan)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

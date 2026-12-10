"""Build and statically inspect M7 Windows wheel candidates in a hosted runner."""

import json
import os
import re
import stat
import struct
import subprocess
import sys
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

from build_m7_pillow import build_pillow
from build_m7_rust import build_rust
from stage_m7_sources import _ORIGINS, _ROOT, acquire, load_plan, verified

# isort: split
from restore_rc import digest

_MAINTENANCE = {
    "RUSTSEC-2026-0543", "RUSTSEC-2026-0542", "RUSTSEC-2024-0436", "RUSTSEC-2026-0441",
}
_HELD_PE = re.compile(r"freetype|libpng|fltk|libavcodec|mkl", re.IGNORECASE)


def build_tools(stage: Path) -> list[str]:
    pins = json.loads((_ROOT / "security/windows-m7.build-tools.json").read_bytes())["tools"]
    paths = []
    for pin in pins:
        name = f"tools/{pin['filename']}"
        acquire(stage, name, pin["sha256"], pin["size"], pin["url"], origins=_ORIGINS)
        extracted = stage / "tools" / pin["name"]
        extracted.mkdir()
        with ZipFile(stage / name) as archive:
            seen = set()
            for member in archive.infolist():
                path = PurePosixPath(member.filename)
                key = path.as_posix().casefold()
                if (path.is_absolute() or ".." in path.parts or "\\" in member.filename
                        or ":" in member.filename or key in seen
                        or stat.S_ISLNK(member.external_attr >> 16)):
                    raise ValueError("Unexpected path in the pinned tool archive.")
                seen.add(key)
            archive.extractall(extracted)
        executable = verified(extracted / pin["executable"], pin["executable_sha256"])
        paths.append(str(executable.parent))
    return paths


def audit_pe(binary: Path, linker: Path) -> dict:
    with binary.open("rb") as src:
        dos = src.read(64)
        if len(dos) != 64 or dos[:2] != b"MZ":
            raise ValueError("Expected a PE image.")
        src.seek(struct.unpack_from("<I", dos, 60)[0])
        pe = src.read(96)
    if (len(pe) != 96 or pe[:6] != b"PE\0\0\x64\x86"
            or struct.unpack_from("<H", pe, 24)[0] != 0x20B):
        raise ValueError("Expected an AMD64 PE32+ extension.")
    dll_flags = struct.unpack_from("<H", pe, 94)[0]
    if dll_flags & 0x0140 != 0x0140:
        raise ValueError(f"Missing NXCOMPAT or DYNAMICBASE: {binary.name}")
    table = subprocess.check_output(
        [str(linker), "/dump", "/dependents", "/imports", "/exports", str(binary)],
        encoding="utf-8", errors="replace",
    )
    imports = sorted({line.strip().lower() for line in table.splitlines()
                      if re.fullmatch(r"\s+[A-Za-z0-9_.-]+\.dll\s*", line, re.IGNORECASE)})
    exports = sorted(set(re.findall(r"\bPyInit_[A-Za-z0-9_]+\b", table)))
    if not imports or not exports or any(_HELD_PE.search(name) for name in imports):
        raise ValueError(f"Missing Python export or unexpected native import: {binary.name}")
    return {"file": binary.name, "sha256": digest(binary), "imports": imports, "exports": exports}


def audit(candidates: Path, linker: Path) -> tuple[list[dict], set[tuple[str, str]]]:
    result = []
    crates = set()
    for wheel in sorted(candidates.glob("*.whl")):
        prefix = "pillow" if wheel.name.startswith("pillow-") else wheel.stem
        root = candidates / (prefix + "-record-check")
        binaries = sorted(root.rglob("*.pyd"))
        if not binaries or any("_imagingft" in item.name for item in binaries):
            raise ValueError(f"Unexpected or missing native extension in {wheel.name}.")
        reports = [audit_pe(binary, linker) for binary in binaries]
        if prefix == "pillow" and not any(row["file"].startswith("_webp.") for row in reports):
            raise ValueError("The rebuilt Pillow wheel is missing WebP.")
        for file in root.rglob("*.cdx.json"):
            bom = json.loads(file.read_bytes())
            for package in bom["components"]:
                if package.get("hashes"):
                    crates.add((package["name"], package["version"]))
        result.append({
            "file": wheel.name, "size": wheel.stat().st_size, "sha256": digest(wheel),
            "native": reports,
        })
    if len(result) != 6 or not crates:
        raise ValueError("The native candidate set is incomplete.")
    return result, crates


def check_advisories(crates: set[tuple[str, str]]) -> None:
    versions = sorted(crates)
    matches = set()
    for offset in range(0, len(versions), 80):
        rows = versions[offset:offset + 80]
        payload = {"queries": [
            {"package": {"ecosystem": "crates.io", "name": name}, "version": version}
            for name, version in rows
        ]}
        raw = subprocess.check_output(
            ["curl.exe", "--fail", "--silent", "--show-error", "--proto", "=https",
             "--max-time", "45", "-H", "Content-Type: application/json",
             "--data-binary", "@-", "https://api.osv.dev/v1/querybatch"],
            input=json.dumps(payload).encode(),
        )
        for (name, version), result in zip(rows, json.loads(raw)["results"], strict=True):
            for item in result.get("vulns", []):
                matches.add(item["id"])
                print(f"{name} {version}: {item['id']}")
    if matches - _MAINTENANCE:
        raise ValueError("New advisory matches require review.")
    print(f"Reviewed advisory results for {len(versions)} compiled Cargo package versions.")


def main() -> int:
    if os.name != "nt" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
        raise ValueError("The reviewed GitHub-hosted Windows runner is required.")
    stage = Path(sys.argv[1]).resolve(strict=True)
    temp = stage / "build-temp"
    temp.mkdir()
    path = build_tools(stage)
    names = ("SystemRoot", "COMSPEC", "INCLUDE", "LIB", "VCToolsInstallDir")
    env = {name: os.environ[name] for name in names}
    system = Path(env["SystemRoot"])
    tools = Path(os.environ["LFA_M7_MSVC_BIN"]).resolve(strict=True)
    sdk = Path(os.environ["LFA_M7_SDK_BIN"]).resolve(strict=True)
    env.update({
        "SOURCE_DATE_EPOCH": "1796688000", "TEMP": str(temp), "TMP": str(temp),
        "USERPROFILE": str(temp),
        "PATH": os.pathsep.join([*path, str(tools), str(sdk), str(system / "System32")]),
    })
    plan = load_plan()
    built = build_rust(stage, env, plan)
    build_pillow(stage, env, plan)
    binaries, crates = audit(stage / "candidate-wheels", tools / "link.exe")
    check_advisories(crates)
    print(json.dumps({"rust": built, "wheels": binaries}, indent=2), flush=True)
    print("Native candidate build and static checks finished. Runtime gate remains on hold.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

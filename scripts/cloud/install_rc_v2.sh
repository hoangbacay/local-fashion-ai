#!/usr/bin/env bash
# Prepare the pinned development tools and Cloud RC v2 runtime.
set -euo pipefail
umask 077
source "$(dirname -- "${BASH_SOURCE[0]}")/rc_v2_paths.sh"
if [[ $# -gt 1 || ( $# -eq 1 && "$1" != --dev-only ) ]]; then
    printf '%s\n' 'Usage: bash scripts/cloud/install_rc_v2.sh [--dev-only]' >&2
    exit 2
fi
mkdir -p "$dev"
exec 9>"$dev/setup.lock"
flock 9
work=$(mktemp -d "$dev/setup.XXXXXX")
trap 'rm -rf -- "$work"' EXIT
cache="$dev/download-cache"
pillow=pillow-13.0.0-cp312-cp312-linux_x86_64.whl

python3 -I -S -B - "$dev" "$cache" "$pillow" <<'PY'
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

sys.path.insert(0, "scripts/cloud")
from restore_rc import ROOT, profile, verified
from stage_rc import acquire, registry_url

dev, cache = map(Path, sys.argv[1:3])
wheel = dev / sys.argv[3]
freeze, _, _ = profile(True)
for filename in ("security/artifact-manifest.json", "security/pillow-linux-source-build.json"):
    verified(ROOT / filename, freeze["frozen_files_sha256"][filename])
for path, digest in freeze["host_tools_sha256"].items():
    verified(Path(path).resolve(), digest)

manifest = json.loads((ROOT / "security/artifact-manifest.json").read_bytes())
pillow = json.loads((ROOT / "security/pillow-linux-source-build.json").read_bytes())
verified(Path(sys.executable).resolve(), pillow["toolchain"]["python"]["binary_sha256"])
ruff, = (row for row in manifest["artifacts"]
         if row.get("filename", "").startswith("ruff-0.17.6-py3-none-manylinux"))
pin = ruff["verification"]
rows = [(f"lint-wheel/{ruff['filename']}", pin["expected_sha256"],
         pin["expected_size_bytes"], ruff["url"])]
if wheel.exists() or wheel.is_symlink():
    verified(wheel, pillow["wheel"]["sha256"], pillow["wheel"]["size_bytes"])
else:
    source = pillow["source"]
    rows.append((source["filename"], source["sha256"], source["size_bytes"], source["url"]))
    for row in pillow["native_inputs"]:
        filename = Path(row["Filename"]).name
        rows.append((f"debs/{filename}", row["SHA256"], int(row["Size"]), row["url"]))
    for row in pillow["toolchain"]["python_build_wheels"]:
        filename = row["filename"]
        relative = f"build-wheels/{filename}"
        url = None
        if not (cache / relative).exists():
            package, version, _ = filename.split("-", 2)
            url = registry_url(f"https://pypi.org/pypi/{package}/{version}/json",
                               filename, row["sha256"], row["size_bytes"])
        rows.append((relative, row["sha256"], row["size_bytes"], url))

with ThreadPoolExecutor(max_workers=4) as pool:
    pending = [pool.submit(acquire, cache, *row, origins={"files.pythonhosted.org", "deb.debian.org"})
               for row in rows]
    for row, future in zip(rows, pending, strict=True):
        print(f"{future.result()}: {row[0]}")
PY

if [[ ! -f "$dev/$pillow" ]]; then
    python3 -I -S -B \
        -c 'import runpy,sys;sys.path.insert(0,sys.argv.pop(1));sys.argv=sys.argv[1:];runpy.run_path(sys.argv[0],run_name="__main__")' \
        "$PWD/scripts/cloud" scripts/cloud/rebuild_rc_pillow.py \
        --source "$cache/pillow-13.0.0.tar.gz" --native-debs "$cache/debs" \
        --build-wheels "$cache/build-wheels" --output "$work/pillow"
    ln "$work/pillow/$pillow" "$dev/$pillow"
fi

python3 -I -m venv --without-pip "$dev/venv"
HOME="$work" python3 -I -B - "$dev" "$cache" "$work" <<'PY'
import json
from pathlib import Path
import runpy
import sys

sys.path.insert(0, "scripts/cloud")
from restore_rc import ROOT, offline, profile, verified

dev, cache, work = map(Path, sys.argv[1:])
freeze, _, _ = profile(True)
wheel = json.loads((ROOT / "security/pillow-linux-source-build.json").read_bytes())["wheel"]
verified(dev / wheel["filename"], wheel["sha256"], wheel["size_bytes"])
lock = work / "pillow.lock"
lock.write_text(f"pillow==13.0.0 --hash=sha256:{wheel['sha256']}\n", encoding="utf-8")
seccomp = "/usr/lib/x86_64-linux-gnu/libseccomp.so.2"
offline(verified(Path(seccomp).resolve(), freeze["host_tools_sha256"][seccomp]))
sys.argv = [
    "pip", "--isolated", "--disable-pip-version-check", "--no-cache-dir",
    "--python", str(dev / "venv/bin/python"), "install", "--no-index", "--no-deps",
    "--require-hashes", "--only-binary=:all:", "--force-reinstall",
    "--find-links", str(cache / "lint-wheel"), "--find-links", str(dev),
    "-r", "requirements-dev.lock", "-r", str(lock),
]
runpy.run_module("pip", run_name="__main__", alter_sys=True)
PY

python3 -I -S -B - "$dev" <<'PY'
import json
from pathlib import Path
import sys

sys.path.insert(0, "scripts/cloud")
from restore_rc import ROOT, verified

ruff, = (entry for entry in json.loads((ROOT / "security/artifact-manifest.json").read_bytes())["artifacts"]
         if entry.get("filename", "").startswith("ruff-0.17.6-py3-none-manylinux"))
verified(Path(sys.argv[1]) / "venv/bin/ruff", ruff["verification"]["native_executable"]["sha256"])
PY
/usr/bin/python3 -I -S -B \
    -c 'import runpy,sys; sys.path.insert(0,"scripts/cloud"); runpy.run_path("scripts/cloud/stage_x11_font.py",run_name="__main__")' \
    "$dev"

if [[ "${1:-}" != --dev-only ]]; then
    bash scripts/cloud/setup_rc_v2.sh
fi

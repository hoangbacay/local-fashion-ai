#!/usr/bin/env bash
set -euo pipefail
umask 077
source "$(dirname -- "${BASH_SOURCE[0]}")/rc_v2_paths.sh"
private=$(mktemp -d "$dev/test.XXXXXX")
trap 'rm -rf -- "$private"' EXIT

env -i PATH=/usr/bin:/bin HOME="$private" TMPDIR="$private" LC_ALL=C.UTF-8 TERM=dumb \
    "$dev/venv/bin/python" -I -B - <<'PY'
import json
from pathlib import Path
import subprocess
import sys
import unittest

sys.path[:0] = [str(Path("src").resolve()), str(Path("scripts/cloud").resolve())]
from restore_rc import ROOT, offline, profile, verified

freeze, _, _ = profile(True)
seccomp = "/usr/lib/x86_64-linux-gnu/libseccomp.so.2"
offline(verified(Path(seccomp).resolve(), freeze["host_tools_sha256"][seccomp]))
from local_fashion_ai.__main__ import main

if main() != 0:
    sys.exit("Application configuration check failed")
manifest = verified(ROOT / "security/artifact-manifest.json",
                    freeze["frozen_files_sha256"]["security/artifact-manifest.json"])
ruff, = (row for row in json.loads(manifest.read_bytes())["artifacts"]
         if row.get("filename", "").startswith("ruff-0.17.6-py3-none-manylinux"))
binary = verified(Path(sys.executable).with_name("ruff"),
                  ruff["verification"]["native_executable"]["sha256"])
subprocess.run([str(binary), "check", "--no-cache", "."], check=True)
suite = unittest.TestSuite()
for directory in ("tests/unit", "tests/imaging"):
    group = unittest.TestLoader().discover(directory)
    if not group.countTestCases():
        sys.exit(f"No tests discovered in {directory}")
    suite.addTests(group)
result = unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
PY

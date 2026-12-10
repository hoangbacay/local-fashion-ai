"""Download and verify the published inputs for the frozen Linux Cloud RC."""

import argparse
import json
import os
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

from restore_rc import ROOT, profile, verified

_ORIGINS = {
    "conda.anaconda.org",
    "deb.debian.org",
    "files.pythonhosted.org",
    "huggingface.co",
    "pypi.org",
    "static.crates.io",
}
_CURL = (
    "curl", "--fail", "--silent", "--show-error", "--location",
    "--proto", "=https", "--proto-redir", "=https",
    "--connect-timeout", "20", "--max-time", "900",
)


def registry_url(url: str, filename: str, sha256: str, size: int) -> str:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc != "pypi.org":
        raise ValueError("Unexpected package registry origin.")
    raw = subprocess.check_output(
        [*_CURL, "--max-filesize", str(8 * 1024 * 1024), url],
    )
    matches = [
        row["url"] for row in json.loads(raw)["urls"]
        if row["filename"] == filename and not row["yanked"]
        and row["digests"]["sha256"] == sha256 and row["size"] == size
    ]
    if len(matches) != 1:
        raise ValueError(f"Registry metadata does not identify the frozen file: {filename}")
    return matches[0]


def acquire(
    stage: Path, name: str, sha256: str, size: int | None, url: str | None,
    *, origins: set[str] = _ORIGINS,
) -> str:
    rel = PurePosixPath(name)
    if rel.is_absolute() or ".." in rel.parts or not rel.parts or "\\" in name:
        raise ValueError(f"Unsafe staging path: {name}")
    path = stage / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.parent.resolve() != path.parent:
        raise ValueError(f"Symlink in staging path: {name}")
    if path.exists() or path.is_symlink():
        verified(path, sha256, size)
        return "cached"
    if url is None:
        return "local build required"
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc not in origins:
        raise ValueError(f"Unexpected artifact origin: {name}")
    with tempfile.TemporaryDirectory(prefix=".download-", dir=path.parent) as work:
        candidate = Path(work) / rel.name
        limit = size if size is not None else 100_000_000
        subprocess.run(
            [*_CURL, "--max-filesize", str(limit), "--output", str(candidate), url],
            check=True,
        )
        verified(candidate, sha256, size)
        try:
            os.link(candidate, path)
        except FileExistsError:
            verified(path, sha256, size)
    return "downloaded"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--rebuild-v2", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    stage = args.stage.absolute()
    if stage.resolve() != stage:
        raise ValueError("Use a regular staging directory outside the checkout.")
    if stage == ROOT or ROOT in stage.parents:
        raise ValueError("Keep staged artifacts outside the checkout.")
    stage.mkdir(parents=True, exist_ok=True)
    freeze, lock, _ = profile(args.rebuild_v2)
    upstream_manifest = "security/diffusers-linux-cpu-rust.candidate.json"
    for name in (freeze["runtime_lock"], upstream_manifest):
        verified(ROOT / name, freeze["frozen_files_sha256"][name])
    upstream = json.loads((ROOT / upstream_manifest).read_bytes())
    published = {
        (row["filename"], row["sha256"]) for row in upstream["packages"] if row.get("url")
    }
    installer = freeze["installer"]
    rows = [
        (f"conda/{p['filename']}", p["sha256"], p["size"], p["url"])
        for p in lock["packages"]
    ]
    rows.extend((p["path"], p["sha256"], p["size"], p["url"])
                for p in [freeze["glibc"], *freeze["model_inputs"]])
    # The workspace file is always reverified by acquire. Resolve registry URLs only on a miss.
    rows.append((installer["path"], installer["sha256"], installer["size"], None))

    def stage_published(row: tuple[str, str, int, str | None]) -> tuple[str, str]:
        name, sha256, size, url = row
        if name == installer["path"] and not (stage / name).exists():
            url = registry_url(
                installer["registry_version_metadata"], PurePosixPath(name).name, sha256, size,
            )
        return name, acquire(stage, name, sha256, size, url)

    def stage_wheel(p: dict) -> tuple[str, str]:
        filename, sha256, size = p["filename"], p["sha256"], p["size_bytes"]
        name = f"wheels/{filename}"
        url = None
        if (filename, sha256) in published and not (stage / name).exists():
            package, version = p["name"], p["version"]
            # CDN paths in historical captures can expire or contain a transcription error.
            url = registry_url(f"https://pypi.org/pypi/{package}/{version}/json",
                               filename, sha256, size)
        return name, acquire(stage, name, sha256, size, url)

    missing = False
    with ThreadPoolExecutor(max_workers=5) as pool:
        downloads = [pool.submit(stage_published, row) for row in rows]
        downloads.extend(pool.submit(stage_wheel, p) for p in lock["wheel_layer"]["packages"])
        for download in downloads:
            name, status = download.result()
            print(f"{status}: {name}", flush=True)
            missing |= status == "local build required"
    return 2 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())

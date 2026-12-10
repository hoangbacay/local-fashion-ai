"""Stage the verified Vietnamese-capable font for the Cloud Tk X11 display."""

import argparse
import gzip
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

from restore_rc import FREEZE, ROOT, verified
from stage_rc import acquire


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--register", action="store_true")
    args = parser.parse_args()
    base = args.directory.absolute()
    if base.resolve() != base or base == ROOT or ROOT in base.parents:
        raise ValueError("Use a regular directory outside the checkout.")
    os.umask(0o077)
    pin = json.loads((ROOT / "security/cloud-x11-font.json").read_bytes())
    font = pin["font"]
    fonts = base / "x11-font"
    installed = fonts / font["name"]
    index = fonts / "fonts.dir"
    notice = fonts / "copyright"
    if not args.register:
        fonts.mkdir(parents=True, exist_ok=True)
        if fonts.resolve() != fonts:
            raise ValueError("Symlink in X11 font directory.")
        if not installed.exists() or not index.exists() or not notice.exists():
            name = "xfonts-unifont.deb"
            acquire(base, name, pin["sha256"], pin["size"], pin["url"])
            freeze = json.loads(FREEZE.read_bytes())
            deb = verified(
                Path("/usr/bin/dpkg-deb"), freeze["host_tools_sha256"]["/usr/bin/dpkg-deb"],
            )
            with tempfile.TemporaryDirectory(prefix="unifont-", dir=base) as temporary:
                work = Path(temporary)
                subprocess.run([str(deb), "-x", str(base / name), str(work)], check=True)
                extracted = verified(
                    work / "usr/share/fonts/X11/misc" / font["name"], font["sha256"], font["size"],
                )
                license_notice = verified(
                    work / "usr/share/doc/xfonts-unifont/copyright", font["copyright_sha256"],
                )
                with gzip.open(extracted) as stream:
                    if stream.read(4) != b"\x01fcp":
                        raise ValueError("The extracted font is not a PCF font.")
                directory_index = f"1\n{font['name']} {font['xlfd']}\n".encode("ascii")
                if hashlib.sha256(directory_index).hexdigest() != font["index_sha256"]:
                    raise ValueError("The generated X11 font index differs from its pin.")
                index_source = work / "fonts.dir"
                index_source.write_bytes(directory_index)
                sources = (
                    (installed, extracted, font["sha256"]),
                    (notice, license_notice, font["copyright_sha256"]),
                    (index, index_source, font["index_sha256"]),
                )
                for target, source, digest in sources:
                    try:
                        os.link(source, target)
                    except FileExistsError:
                        verified(target, digest)
    verified(installed, font["sha256"], font["size"])
    verified(index, font["index_sha256"])
    verified(notice, font["copyright_sha256"])
    if args.register:
        xset = verified(Path("/usr/bin/xset"), pin["xset_sha256"])
        subprocess.run([str(xset), "+fp", str(fonts)], check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

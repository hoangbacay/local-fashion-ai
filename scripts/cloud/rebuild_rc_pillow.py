"""Rebuild the frozen Pillow wheel with the approved offline SDK and CPython."""

import argparse
import json
import os
import subprocess
import sys
import tarfile
from pathlib import Path

from restore_rc import FREEZE, ROOT, offline, verified, wheel_to


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "native-debs", "build-wheels", "output"):
        parser.add_argument(f"--{key}", required=True, type=Path)
    args = parser.parse_args()
    pin = json.loads((ROOT / "security/pillow-linux-source-build.json").read_bytes())
    exe = Path(sys.executable).resolve(strict=True)
    verified(exe, pin["toolchain"]["python"]["binary_sha256"])
    source_archive = verified(
        args.source.absolute(), pin["source"]["sha256"], pin["source"]["size_bytes"],
    )
    for tool, sha in pin["toolchain"]["executables"].items():
        verified(Path(tool).resolve(strict=True), sha)
    freeze = json.loads(FREEZE.read_bytes())
    keys = freeze["host_tools_sha256"]
    deb_installer = verified(Path("/usr/bin/dpkg-deb"), keys["/usr/bin/dpkg-deb"])
    seccomp = Path("/usr/lib/x86_64-linux-gnu/libseccomp.so.2")
    seccomp = verified(seccomp.resolve(strict=True), keys[str(seccomp)])
    native = [
        verified(
            args.native_debs.absolute() / Path(row["Filename"]).name,
            row["SHA256"], int(row["Size"]),
        )
        for row in pin["native_inputs"]
    ]
    build_wheels = [
        verified(args.build_wheels.absolute() / row["filename"], row["sha256"], row["size_bytes"])
        for row in pin["toolchain"]["python_build_wheels"]
    ]
    os.umask(0o077)
    output = args.output.absolute()
    output.mkdir()
    input_source = output / "source"
    input_source.mkdir()
    with tarfile.open(source_archive, "r:gz") as tar:
        tar.extractall(input_source, filter="data")
    (source,) = input_source.iterdir()
    sdk = output / "sdk" / "usr"
    include = sdk / "include"
    appended = f"-I{include} -I{include / 'x86_64-linux-gnu'}"
    lib = sdk / "lib/x86_64-linux-gnu"
    home = output / "home"
    home.mkdir()
    os.environ.clear()
    os.environ.update(
        HOME=str(home), TMPDIR=str(home), PATH="/usr/bin:/bin", LC_ALL="C.UTF-8",
        SOURCE_DATE_EPOCH=str(pin["recipe"]["source_date_epoch"]),
        CC="/usr/bin/gcc", CXX="/usr/bin/g++",
        AR="/usr/bin/ar", RANLIB="/usr/bin/ranlib", CFLAGS=appended,
        LDFLAGS=f"-L{lib} -L/usr/lib/x86_64-linux-gnu",
        LDSHARED=(
            "/usr/bin/gcc -shared -Wl,-z,noexecstack -Wl,-z,relro -Wl,-z,now "
            "-Wl,--build-id=sha1 -Wl,--exclude-libs,ALL"
        ),
    )
    offline(seccomp)
    for package in native:
        subprocess.run([str(deb_installer), "-x", str(package), str(sdk.parent)],
                       check=True, timeout=45)
    build_site = output / "build-site"
    for wheel in build_wheels:
        startup = "distutils-precedence.pth" if wheel.name.startswith("setuptools-") else None
        wheel_to(wheel, build_site, ignored_startup=startup)
    os.chdir(source)
    sys.path[:0] = [str(source / "_custom_build"), str(build_site)]
    from backend import build_wheel

    features = {name: "disable" for name in pin["recipe"]["disabled_features"]}
    features.update({name: "enable" for name in pin["recipe"]["required_features"]})
    features["platform-guessing"] = "disable"
    filename = build_wheel(str(output), config_settings=features)
    wheel = pin["wheel"]
    if filename != wheel["filename"]:
        raise ValueError("The rebuilt Pillow target differs from the frozen target.")
    verified(output / filename, wheel["sha256"], wheel["size_bytes"])
    print(f"{filename} matches the frozen digest.")


if __name__ == "__main__":
    main()

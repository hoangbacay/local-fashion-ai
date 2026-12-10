"""Build the locked Windows Pillow codec profile from verified local archives."""

import json
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

from stage_m7_sources import _ROOT, _extract, verified

# isort: split
from restore_rc import wheel_to

_CODECS = {
    "libjpeg-turbo": (
        ("ENABLE_SHARED=OFF", "ENABLE_STATIC=ON", "WITH_SIMD=OFF", "WITH_TURBOJPEG=OFF"),
        ("jpeg-static",),
    ),
    "libwebp": (
        ("BUILD_SHARED_LIBS=OFF", "WEBP_LINK_STATIC=OFF", "WEBP_BUILD_LIBWEBPMUX=ON",
         "WEBP_BUILD_ANIM_UTILS=OFF", "WEBP_BUILD_CWEBP=OFF", "WEBP_BUILD_DWEBP=OFF",
         "WEBP_BUILD_GIF2WEBP=OFF", "WEBP_BUILD_IMG2WEBP=OFF", "WEBP_BUILD_VWEBP=OFF",
         "WEBP_BUILD_WEBPINFO=OFF", "WEBP_BUILD_EXTRAS=OFF"),
        ("webp", "webpmux", "webpdemux"),
    ),
    "zlib": (
        ("BUILD_SHARED_LIBS=OFF", "ZLIB_BUILD_SHARED=OFF", "ZLIB_BUILD_STATIC=ON",
         "ZLIB_BUILD_TESTING=OFF"),
        ("zlibstatic",),
    ),
}


def unpack(stage: Path, target: Path, pin: dict) -> Path:
    archive = verified(stage / "sources" / pin["filename"], pin["sha256"], pin["size"])
    name = archive.name.removesuffix(".tar.gz")
    with tarfile.open(archive, "r:gz") as stream:
        _extract(stream, target, name)
    return target / name


def build_pillow(stage: Path, env: dict[str, str], plan: dict) -> Path:
    recipe = plan["pillow"]
    sources = stage / "pillow-build"
    sources.mkdir()
    sdks = {}
    for pin in recipe["native_sources"]:
        name = pin["component"]
        source = unpack(stage, sources, pin)
        verified(source / "CMakeLists.txt", pin["cmake_lists_sha256"])
        if "msvc_link_patch" in pin:
            patch = pin["msvc_link_patch"]
            verified(_ROOT / patch["path"], patch["sha256"])
            file = verified(source / patch["source_file"], patch["before_sha256"])
            marker = b'#include "sharpyuv/sharpyuv.h"\n'
            contents = file.read_bytes()
            if contents.count(marker) != 1:
                raise ValueError("The reviewed WebP patch context differs.")
            file.write_bytes(contents.replace(
                marker, marker + b'#pragma comment(lib, "libsharpyuv.lib")\n',
            ))
            verified(file, patch["after_sha256"])
        options, targets = _CODECS[name]
        build = sources / (name + "-output")
        subprocess.run(
            ["cmake", "-S", str(source), "-B", str(build), "-G", "Ninja",
             "-DCMAKE_BUILD_TYPE=Release", *(f"-D{opt}" for opt in options)],
            env=env, check=True,
        )
        subprocess.run(
            ["cmake", "--build", str(build), "--parallel", "4", "--target", *targets],
            env=env, check=True,
        )
        sdk = sources / (name + "-sdk")
        include, lib = sdk / "include", sdk / "lib"
        include.mkdir(parents=True)
        lib.mkdir()
        for file in build.rglob("*.lib"):
            shutil.copyfile(file, lib / file.name)
        if name == "libjpeg-turbo":
            for header in ("jpeglib.h", "jmorecfg.h", "jerror.h", "jconfig.h"):
                choices = list(build.rglob(header)) or list(source.rglob(header))
                shutil.copyfile(choices[0], include / header)
            if not (lib / "jpeg.lib").exists():
                shutil.copyfile(lib / "jpeg-static.lib", lib / "jpeg.lib")
        elif name == "libwebp":
            shutil.copytree(
                source / "src/webp", include / "webp",
                ignore=shutil.ignore_patterns("*.c", "*.in", "Makefile*"),
            )
            for component in ("webp", "webpmux", "webpdemux", "sharpyuv"):
                normalized = lib / f"lib{component}.lib"
                if not normalized.exists():
                    shutil.copyfile(lib / f"{component}.lib", normalized)
        else:
            for header in ("zlib.h", "zconf.h"):
                choices = list(build.rglob(header)) or list(source.rglob(header))
                shutil.copyfile(choices[0], include / header)
            if not (lib / "zlib.lib").exists():
                shutil.copyfile(lib / "zlibstatic.lib", lib / "zlib.lib")
        sdks[name] = sdk

    site = sources / "build-site"
    for row in recipe["build_wheels"]:
        wheel = verified(stage / "sources" / row["filename"], row["sha256"], row["size"])
        startup = "distutils-precedence.pth" if wheel.name.startswith("setuptools-") else None
        wheel_to(wheel, site, ignored_startup=startup)
    pillow = unpack(stage, sources, recipe["source"])
    outputs = stage / "candidate-wheels"
    outputs.mkdir(exist_ok=True)
    child = env | {
        "DISTUTILS_USE_SDK": "1",
        "MSSdk": "1",
        "JPEG_ROOT": str(sdks["libjpeg-turbo"]),
        "WEBP_ROOT": str(sdks["libwebp"]),
        "ZLIB_ROOT": str(sdks["zlib"]),
    }
    command = (
        "import sys;sys.path[:0]=sys.argv[1:3];"
        "from backend import build_wheel;"
        "from json import loads;"
        "print(build_wheel(sys.argv[3],config_settings=loads(sys.argv[4])))"
    )
    features = {name: "disable" for name in recipe["features"]["disabled"]}
    features.update({name: "enable" for name in recipe["features"]["required"]})
    subprocess.run(
        [sys.executable, "-I", "-S", "-B", "-c", command, str(pillow / "_custom_build"),
         str(site), str(outputs), json.dumps(features)],
        cwd=pillow, env=child, check=True,
    )
    wheel, = outputs.glob("pillow-*-cp314-cp314-win_amd64.whl")
    wheel_to(wheel, outputs / "pillow-record-check")
    return wheel


if __name__ == "__main__":
    raise SystemExit("Use the reviewed M7 native build entry point.")

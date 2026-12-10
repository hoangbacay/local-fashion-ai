"""Run the frozen Cloud CPU controller against the active MVP presets."""

import argparse
import hashlib
import json
import runpy
from io import BytesIO
from pathlib import Path
from time import monotonic

from PIL import Image

from local_fashion_ai.backend import Color, FashionOptions, Preset
from local_fashion_ai.engines.base import JobStatus
from local_fashion_ai.engines.diffusers import DiffusersRuntime, build_cloud_controller
from local_fashion_ai.pillow_imaging import _encode_png

CASES = (
    (Preset.CASUAL, Color.BLUE),
    (Preset.OFFICE, Color.BLACK),
    (Preset.EVENING, Color.WHITE),
    (Preset.SPORT, Color.GREEN),
)
CASUAL_RC_SHA256 = "11e39ac016bd3e536dd783f53c4cbfc3f99cf68f48fefc1f04641da6d7c6b6b2"


def evaluate(runtime: DiffusersRuntime, output: Path, preset: Preset, color: Color) -> dict:
    smoke = runpy.run_path(str(Path(__file__).with_name("smoke_diffusers.py")))
    image, mask = smoke["sample"]()
    before = image.get_flattened_data()
    selection = mask.get_flattened_data()
    controller = build_cloud_controller(runtime)
    start = monotonic()
    job = controller.start(
        _encode_png(image), _encode_png(mask), FashionOptions(preset, color, 31415),
        permission_confirmed=True,
    )
    report = {"preset": preset.name, "color": color.name, "seed": 31415}
    try:
        status = smoke["wait_job"](controller, job, runtime.timeout_seconds + 4)
        if status is not JobStatus.SUCCEEDED:
            return report | {
                "status": status.name,
                "exported": False,
                "wall_seconds": round(monotonic() - start, 2),
            }
        data = controller.result(job)
    finally:
        controller.cleanup(job)
    with Image.open(BytesIO(data), formats=["PNG"]) as edited:
        edited.load()
        if edited.size != image.size or edited.mode != "RGB":
            raise RuntimeError("Invalid controller image.")
        inside = 0
        outside = 0
        rgb = [0, 0, 0]
        for original, pixel, selected in zip(
            before, edited.get_flattened_data(), selection, strict=True,
        ):
            if selected:
                inside += original != pixel
                for channel, (left, right) in enumerate(zip(original, pixel, strict=True)):
                    rgb[channel] += right - left
            else:
                outside += original != pixel
    if outside or not inside:
        raise RuntimeError("Controller violated the mask contract.")
    with (output / f"{preset.name.lower()}.png").open("xb") as stream:
        stream.write(data)
    sha = hashlib.sha256(data).hexdigest()
    if preset is Preset.CASUAL and sha != CASUAL_RC_SHA256:
        raise RuntimeError("The frozen casual fixture differs from its Cloud RC digest.")
    selected_count = sum(bool(x) for x in selection)
    return report | {
        "status": "PASS",
        "exported": True,
        "sha256": sha,
        "inside_mask_changed": inside,
        "outside_mask_changed": outside,
        "rgb_mean_delta_in_mask": [round(value / selected_count, 3) for value in rgb],
        "wall_seconds": round(monotonic() - start, 2),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("prefix", "glibc", "wheel-site", "artifacts", "model", "output"):
        parser.add_argument(f"--{option}", type=Path, required=True)
    parser.add_argument("--preset", choices=[preset.name for preset, _ in CASES])
    args = parser.parse_args()
    runtime = DiffusersRuntime(
        args.prefix, args.glibc, args.wheel_site, args.artifacts, args.model, timeout_seconds=240,
    )
    args.output.mkdir()
    rows = []
    for preset, color in CASES:
        if args.preset is not None and preset.name != args.preset:
            continue
        row = evaluate(runtime, args.output, preset, color)
        rows.append(row)
        print(json.dumps(row), flush=True)
    (args.output / "report.json").write_text(json.dumps(rows, indent=2) + "\n")
    return 0 if all(row["status"] == "PASS" for row in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())

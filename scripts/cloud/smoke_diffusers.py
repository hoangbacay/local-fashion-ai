"""Run the Linux CPU controller and safety checks on a synthetic display mannequin."""

import argparse
import resource
from dataclasses import replace
from io import BytesIO
from pathlib import Path
from tempfile import gettempdir
from time import monotonic, sleep

from PIL import Image, ImageDraw

from local_fashion_ai.backend import BackendError, Color, FashionOptions, Preset
from local_fashion_ai.engines.base import JobStatus
from local_fashion_ai.engines.diffusers import DiffusersRuntime, build_cloud_controller
from local_fashion_ai.pillow_imaging import _encode_png


def sample() -> tuple[Image.Image, Image.Image]:
    image = Image.new("RGB", (512, 512), (221, 223, 224))
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 440, 512, 512), fill=(189, 192, 196))
    draw.ellipse((128, 419, 383, 476), fill=(147, 150, 156))
    draw.rounded_rectangle((138, 189, 374, 410), radius=65, fill=(64, 74, 90))
    draw.rounded_rectangle((198, 128, 314, 357), radius=36, fill=(82, 92, 109))
    draw.ellipse((207, 53, 305, 181), fill=(95, 101, 110))
    draw.polygon(
        [(193, 175), (256, 217), (319, 175), (338, 275), (331, 412), (180, 412), (174, 275)],
        fill=(57, 69, 87),
    )
    draw.line((256, 218, 256, 409), fill=(36, 49, 65), width=5)
    mask = Image.new("L", image.size)
    ImageDraw.Draw(mask).rounded_rectangle((193, 230, 318, 390), radius=18, fill=255)
    return image, mask


def job_directories() -> set[Path]:
    root = Path(gettempdir())
    return set(root.glob("lfa-inpaint-*")) | set(root.glob("lfa-check-*"))


def wait_job(controller, job: str, timeout: float) -> JobStatus:
    deadline = monotonic() + timeout
    status = controller.status(job)
    while status in (JobStatus.PENDING, JobStatus.RUNNING) and monotonic() < deadline:
        sleep(0.2)
        status = controller.status(job)
    return status


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("prefix", "glibc", "wheel-site", "artifacts", "model"):
        parser.add_argument(f"--{key}", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    runtime = DiffusersRuntime(args.prefix, args.glibc, args.wheel_site, args.artifacts, args.model)
    baseline = job_directories()
    image, mask = sample()
    png = _encode_png(image)
    mask_png = _encode_png(mask)
    options = FashionOptions(Preset.CASUAL, Color.BLUE, 31415)
    controller = build_cloud_controller(runtime)
    try:
        controller.start(png, mask_png, options)
    except BackendError:
        pass
    else:
        raise RuntimeError("Expected a per-job permission confirmation.")

    start = monotonic()
    job = controller.start(png, mask_png, options, permission_confirmed=True)
    try:
        if wait_job(controller, job, runtime.timeout_seconds + 4) is not JobStatus.SUCCEEDED:
            raise RuntimeError("The CPU inference worker did not produce a checked image.")
        generated = monotonic()
        result = controller.result(job)
        finish = monotonic()
    finally:
        controller.cleanup(job)
    with Image.open(BytesIO(result), formats=["PNG"]) as edited:
        edited.load()
        if edited.size != image.size or edited.mode != "RGB":
            raise RuntimeError("Unexpected output image format.")
        inside_changed = False
        for before, after, selected in zip(
            image.get_flattened_data(), edited.get_flattened_data(),
            mask.get_flattened_data(), strict=True,
        ):
            if not selected and before != after:
                raise RuntimeError("A pixel outside the mask changed.")
            if selected and before != after:
                inside_changed = True
        if not inside_changed:
            raise RuntimeError("Inpainting left the entire mask unchanged.")
    print(
        f"CPU inference {generated - start:.2f} s, final checker {finish - generated:.2f} s",
        flush=True,
    )

    job = controller.start(png, mask_png, options, permission_confirmed=True)
    try:
        if not controller.cancel(job) or controller.status(job) is not JobStatus.CANCELLED:
            raise RuntimeError("The actual inference worker was not cancelled.")
    finally:
        controller.cleanup(job)
        controller.cleanup(job)

    short = build_cloud_controller(replace(runtime, timeout_seconds=1))
    job = short.start(png, mask_png, options, permission_confirmed=True)
    try:
        if wait_job(short, job, 8) is not JobStatus.FAILED:
            raise RuntimeError("The finite worker deadline did not stop the job.")
        try:
            short.result(job)
        except BackendError:
            pass
        else:
            raise RuntimeError("The timed-out job exposed an image.")
    finally:
        short.cleanup(job)
    if job_directories() != baseline:
        raise RuntimeError("A worker job directory survived cleanup.")
    if args.output is not None:
        with args.output.open("xb") as output:
            output.write(result)
    print(f"Peak child RSS {resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss} KiB")
    print("Mask, final content verdict, cancellation, deadline and cleanup passed.")


if __name__ == "__main__":
    main()

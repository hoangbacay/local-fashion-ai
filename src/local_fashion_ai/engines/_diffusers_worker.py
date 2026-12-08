"""Isolated subprocess entry point. The parent never imports the tensor runtime."""

import ctypes
import errno
import hashlib
import json
import socket
import sys
from contextlib import closing
from importlib.util import find_spec
from pathlib import Path


def _offline() -> None:
    lib = ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
    lib.seccomp_load.argtypes = [ctypes.c_void_p]
    lib.seccomp_release.argtypes = [ctypes.c_void_p]
    context = lib.seccomp_init(0x7FFF0000)
    if not context:
        raise RuntimeError("Unable to initialize the worker system call filter.")
    try:
        for name in (
            b"socket", b"connect", b"socketpair",
            b"io_uring_setup", b"io_uring_enter", b"io_uring_register",
        ):
            number = lib.seccomp_syscall_resolve_name(name)
            if number < 0 or lib.seccomp_rule_add(context, 0x00050000 | errno.EPERM, number, 0):
                raise RuntimeError("Unable to restrict worker sockets.")
        if lib.seccomp_load(context):
            raise RuntimeError("Unable to apply the worker system call filter.")
    finally:
        lib.seccomp_release(context)
    for family in (socket.AF_INET, socket.AF_INET6, socket.AF_UNIX):
        try:
            probe = socket.socket(family)
        except OSError as error:
            if error.errno != errno.EPERM:
                raise
        else:
            probe.close()
            raise RuntimeError("Worker socket isolation failed.")


def _hash_file(path: Path, expected: str) -> None:
    if path.resolve(strict=True) != path or not path.is_file() or path.stat().st_size > 8 << 20:
        raise ValueError("Invalid local configuration artifact.")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError("Local configuration artifact failed verification.")


def _milestone_manifest() -> dict:
    checkout = Path(__file__).resolve().parents[3]
    return json.loads((checkout / "security/artifact-manifest.json").read_text())["m1b_cloud_gate"]


def _load_checker(artifacts: Path, candidate: dict):
    import torch
    from diffusers.pipelines.stable_diffusion.safety_checker import StableDiffusionSafetyChecker
    from safetensors.torch import load_file
    from transformers import CLIPConfig
    from transformers.models.clip.image_processing_pil_clip import CLIPImageProcessorPil

    from local_fashion_ai.model_verification import inspect_safetensors

    metadata = candidate["safety_checker"]
    checker_root = artifacts / "checker"
    processor_root = artifacts / "feature_extractor"
    weights = checker_root / "model.safetensors"
    _hash_file(checker_root / "config.json", metadata["config_sha256"])
    _hash_file(processor_root / "preprocessor_config.json", metadata["preprocessor_config_sha256"])
    if weights.resolve(strict=True) != weights:
        raise ValueError("Invalid local Safety Checker path.")
    inspection = inspect_safetensors(weights, metadata["size_bytes"], metadata["sha256"])
    if inspection.tensor_count != 397:
        raise ValueError("Unexpected Safety Checker tensor count.")
    processor = CLIPImageProcessorPil.from_pretrained(str(processor_root), local_files_only=True)
    config = CLIPConfig.from_pretrained(str(checker_root), local_files_only=True)
    checker = StableDiffusionSafetyChecker(config).eval()
    state = load_file(str(weights), device="cpu")
    legacy = "vision_model.vision_model."
    ids = state.pop(legacy + "embeddings.position_ids")
    if ids.shape != (1, 257) or ids.dtype != torch.int64:
        raise ValueError("Invalid Safety Checker positional buffer.")
    if not torch.equal(ids[0], torch.arange(257, dtype=torch.int64)):
        raise ValueError("Invalid Safety Checker positions.")
    mapped = {}
    for name, tensor in state.items():
        actual_name = (
            "vision_model." + name.removeprefix(legacy) if name.startswith(legacy) else name
        )
        if actual_name in mapped:
            raise ValueError("Duplicate Safety Checker parameter.")
        mapped[actual_name] = tensor
    expected = checker.state_dict()
    if len(mapped) != 396 or mapped.keys() != expected.keys() or any(
        tensor.shape != expected[name].shape or tensor.dtype != expected[name].dtype
        for name, tensor in mapped.items()
    ):
        raise ValueError("Invalid Safety Checker parameter mapping.")
    checker.load_state_dict(mapped, strict=True, assign=True)
    return checker, processor


def _require_clear(verdicts) -> None:
    if type(verdicts) is not list or len(verdicts) != 1 or verdicts[0] is not False:
        raise RuntimeError("Content safety check declined the image.")


def _check_composite(path: Path, checker, processor) -> bytes:
    import numpy as np
    import torch

    from local_fashion_ai.pillow_imaging import _decode

    png = path.read_bytes()
    with closing(_decode(png, png=True)) as image, torch.inference_mode():
        features = processor(image, return_tensors="pt").pixel_values
        _, verdicts = checker(features, np.asarray(image, dtype=np.float32)[None] / 255)
    _require_clear(verdicts)
    return png


def _inpaint(artifacts: Path, model: Path, directory: Path, manifest: dict, checker, processor):
    import torch
    from diffusers import DDIMScheduler, StableDiffusionInpaintPipeline
    from transformers import CLIPTokenizer

    from local_fashion_ai.model_verification import inspect_safetensors
    from local_fashion_ai.pillow_imaging import _decode, _encode_png

    config = artifacts / "config"
    files = manifest["diffusers_candidate"]["base_configuration"]["files_sha256"]
    local_files = {str(path.relative_to(config)) for path in config.rglob("*") if path.is_file()}
    if local_files != files.keys():
        raise ValueError("Unexpected SD 1.5 configuration files.")
    for relative, digest in files.items():
        _hash_file(config / relative, digest)
    pin = manifest["model"]
    if model.name != pin["filename"] or model.resolve(strict=True) != model:
        raise ValueError("Invalid local SD 1.5 checkpoint.")
    inspection = inspect_safetensors(model, pin["expected_size_bytes"], pin["expected_sha256"])
    if inspection.tensor_count != 1145 or inspection.unet_input_channels != 4:
        raise ValueError("Unexpected SD 1.5 checkpoint architecture.")
    tokenizer = CLIPTokenizer.from_pretrained(str(config / "tokenizer"), local_files_only=True)
    scheduler = DDIMScheduler.from_pretrained(str(config / "scheduler"), local_files_only=True)
    pipe = StableDiffusionInpaintPipeline.from_single_file(
        str(model), config=str(config), local_files_only=True, dtype=torch.float32,
        tokenizer=tokenizer, scheduler=scheduler, safety_checker=checker,
        feature_extractor=processor, requires_safety_checker=True,
    )
    if (
        pipe.safety_checker is not checker or pipe.feature_extractor is not processor
        or pipe.unet.config.in_channels != 4 or pipe.device.type != "cpu"
    ):
        raise RuntimeError("Invalid Diffusers CPU pipeline.")
    pipe.set_progress_bar_config(disable=True)
    prompt = (directory / "prompt.txt").read_text(encoding="ascii")
    seed = int((directory / "seed.txt").read_text(encoding="ascii"))
    image_bytes = (directory / "image.png").read_bytes()
    mask_bytes = (directory / "mask.png").read_bytes()
    with closing(_decode(image_bytes, png=True)) as image, torch.inference_mode():
        with closing(_decode(mask_bytes, png=True)) as mask:
            result = pipe(
                prompt=f"{prompt}, retail clothing catalog",
                image=image, mask_image=mask, num_inference_steps=8,
                guidance_scale=5, strength=0.55, height=512, width=512,
                num_images_per_prompt=1, generator=torch.Generator(device="cpu").manual_seed(seed),
            )
    _require_clear(result.nsfw_content_detected)
    if len(result.images) != 1:
        raise RuntimeError("Invalid Diffusers image count.")
    png = _encode_png(result.images[0])
    (directory / "result.png").write_bytes(png)
    return png


def _reject_pickle(*args, **kwargs):
    raise RuntimeError("This worker accepts Safetensors weights only.")


def main() -> None:
    # Apply limits before importing any inference dependency.
    import resource

    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_AS, (26 * 1024**3, 26 * 1024**3))
    _offline()
    action, site, wheels, assets, checkpoint, directory = sys.argv[1:]
    sys.path[:0] = [str(Path(__file__).resolve().parents[2]), site, wheels]
    if any(find_spec(name) is not None for name in ("av", "torchvision")):
        raise RuntimeError("Unexpected optional multimedia runtime.")
    import torch

    if (
        torch.__version__ != "2.15.0" or torch.version.cuda is not None
        or torch.backends.mkl.is_available()
    ):
        raise RuntimeError("Unexpected PyTorch CPU build.")
    torch.load = _reject_pickle
    torch.serialization.load = _reject_pickle
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    artifacts, model, job = Path(assets), Path(checkpoint), Path(directory)
    manifest = _milestone_manifest()
    checker, processor = _load_checker(artifacts, manifest["diffusers_candidate"])
    if action == "inpaint":
        png = _inpaint(artifacts, model, job, manifest, checker, processor)
    elif action == "check":
        png = _check_composite(job / "image.png", checker, processor)
    else:
        raise ValueError("Unknown Diffusers worker action.")
    (job / "clear.sha256").write_text(hashlib.sha256(png).hexdigest(), encoding="ascii")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        raise SystemExit(1) from None

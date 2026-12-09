# Third-party notices · Draft for owner review

This inventory refers to Local Fashion AI third-party components by the files, revisions and digests recorded in the associated manifests. The proposed MIT file concerns project source only and remains pending owner approval. Final notices for a deployable artifact set must preserve the license and attribution files from its exact archives.

| Component | License evidence and distribution notes |
| --- | --- |
| SD 1.5 Base and CompVis Safety Checker | CreativeML OpenRAIL-M. Preserve the license, attribution, use restrictions and downstream notices. The base artifact is a pinned mirror with partial provenance. [Model license](https://huggingface.co/spaces/CompVis/stable-diffusion-license/blob/main/license.txt) · [Model manifest](../../security/artifact-manifest.json) |
| Diffusers, Transformers, Hugging Face Hub, Safetensors, Tokenizers, HF Xet and kernels | Apache 2.0 declarations for these projects. Preserve package license and notices. Native crate licenses and optional entries are recorded per SBOM. Tokenizers includes the Oniguruma notice. [Rust evidence](../../security/rust-remediation.json) |
| PyTorch, OpenBLAS, oneDNN and Conda runtime | PyTorch and OpenBLAS upstream use BSD-style licenses. oneDNN uses Apache 2.0. The exact Conda archive license and native terms are listed per package. Debian glibc is separately licensed. [Runtime lock](../../security/pytorch-cpu-conda.candidate.json) |
| Pillow, codecs and CPython | Pillow uses MIT-CMU. The codecs, Tcl/Tk, zlib and other linked libraries retain their own terms. CPython includes PSF and bundled-component terms. [Linux build](../../security/pillow-linux-source-build.json) · [Windows candidate](../../security/windows-m7.candidate.json) |
| NVIDIA and Microsoft components | CUDA and cuDNN DLLs in the Windows candidate have NVIDIA SDK and redistribution terms. NVIDIA driver and Microsoft VC/UCRT components are existing host prerequisites with publisher terms. Review the exact DLL redistribution terms before publishing a bundle. [CUDA EULA](https://docs.nvidia.com/cuda/eula/index.html) · [Microsoft VC runtime](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist) |
| Remaining packages | Keep notices and license files from the verified archive of each entry. Windows wheel rows without an SPDX declaration record the upstream declaration separately. [Cloud lock](../../security/pytorch-cpu-conda.candidate.json) · [Windows catalog](../../security/windows-m7.candidate.json) |

The draft does not authorize redistribution or change the upstream license of any dependency, model or Windows component. Confirm the project copyright holder, year and desired license before placing a `LICENSE` file at the repository root.

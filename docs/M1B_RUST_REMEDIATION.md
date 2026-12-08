# M1B · Khắc phục crate Rust

Khôi phục từ `2aa385a`. Năm extension Rust đã build từ sdist chính thức và thử độc lập. Prefix Diffusers vẫn khóa do advisory native của PyTorch. SD 1.5 Base và checker CompVis có sẵn, đã băm lại và khớp các digest đã ghim. [Manifest](../security/rust-remediation.json)

| Thành phần | Kết quả đã kiểm tra |
| --- | --- |
| safetensors 0.9.0rc1 | Wheel chính thức chứa PyO3 0.29.2 và memmap2 0.9.11, còn serde_json 1.0.151 và rustix 1.1.4. Bản build local chỉ đổi pin serde_json lên 1.0.157 và rustix lên 1.1.6. Tra OSV 45 crate trong lock mới không trả mục khớp. Hai lần build cho ELF giống hệt. Đã kiểm tra RECORD, ELF và smoke offline đọc safetensors tổng hợp bằng `deserialize` và `safe_open`. [Lock](../security/rust-locks/safetensors-0.9.0rc1.Cargo.lock) |
| tokenizers 0.23.3 | Đã build với serde_json 1.0.157, rustix 1.1.6, tokio 1.53.3 và pin-project-lite 0.2.19. Pin-project-lite cũ bị yank. OSV còn mục bảo trì của proc-macro `paste` ở build time. Đã đối chiếu Oniguruma 6.9.10 trong source `onig_sys`. Smoke tokenizer JSON và encode văn bản đạt. [Lock](../security/rust-locks/tokenizers-0.23.3.Cargo.lock) |
| pydantic-core 2.50.5 | Đã build với serde_json 1.0.157, url 2.5.9 và form_urlencoded 1.2.3. Không thấy version match trong tra cứu OSV cho graph theo metadata Linux. Smoke JSON, schema và URL đạt. [Lock](../security/rust-locks/pydantic_core-2.50.5.Cargo.lock) |

| hf-xet 1.8.0 | Đã build với serde_json 1.0.157, rustix 1.1.6, url 2.5.9 và quinn-udp 0.5.16. OSV đối chiếu 215 crate registry đã compile, còn thông báo bảo trì. quick-xml và memmap2 không nằm trong graph thực tế của wheel này. Import extension offline đạt. [Lock](../security/rust-locks/hf_xet-1.8.0.Cargo.lock) |
| kernels 0.19.1 | Đã build lại graph có quinn-proto 0.11.19, quinn-udp 0.5.16, rustls 0.23.46, h2 0.4.19, tokio 1.53.3, serde_json 1.0.157, rustix 1.1.6 và url 2.5.9. Đã kiểm tra Git dependency hf-hub tại commit upstream ghim. OSV đối chiếu 246 crate registry đã compile, còn thông báo bảo trì. Thành phần builder Git và ruzstd ngoài graph của extension. Import native và lớp Metadata offline đạt. [Lock](../security/rust-locks/kernels-0.19.1.Cargo.lock) |

Rust/Cargo 1.98.1 lấy từ Debian Backports có chữ ký index và hash .deb. Build dùng source vendor với checksum Cargo và index crates.io, `--offline --locked`, bộ lọc seccomp và môi trường không credential. Cargo dùng socketpair Unix nội bộ khi spawn process. Bộ lọc chặn socket mới, connect, io_uring và socketpair khác Unix. Maturin 1.16.0 giữ ở staging sau phát hiện advisory ZIP. Wheel local đóng gói bằng Python chuẩn, giữ metadata phiên bản upstream, có RECORD và CycloneDX từ crate đã compile. Các wheel ở ngoài Git.

Kiểm tra tĩnh tên API safetensors mà Diffusers 0.43.0 và Transformers 5.25.0 import xác nhận pre-release còn xuất các tên đó. RC đổi API serialize cấp thấp sang `TensorSpec`. Kiểm chứng nạp checkpoint, CLIP PIL và checker trên toàn pipeline vẫn cần runtime đã qua gate. [Safetensors release](https://github.com/safetensors/safetensors/releases/tag/v0.9.0-rc.1)

`HF_HUB_DISABLE_XET=1` chặn nhánh download Xet của Hub. Trên Linux x86-64, METADATA của Hub vẫn yêu cầu package hf-xet. Transformers yêu cầu kernels và module tích hợp import package khi version đủ điều kiện. `USE_HUB_KERNELS=NO` kiểm soát các nhánh kích hoạt kernel từ Hub. Hai biến này chưa chứng minh mọi đường gọi native không bị ảnh hưởng. Cả hai package được giữ trong lock và kiểm tra như phụ thuộc bắt buộc.


## Cổng runtime hiện tại

Đã khóa 48 wheel trong wheelhouse riêng và kiểm tra SHA-256, RECORD và metadata phụ thuộc cho từng wheel. Chạy pip `--dry-run --ignore-installed --no-index --require-hashes` dưới seccomp đạt, gồm pin safetensors 0.9.0rc1. Không có torchvision, PyAV hoặc FFmpeg. Smoke PyTorch CPU và roundtrip `safetensors.torch` trên tensor tổng hợp đạt trước khi phát hiện advisory oneMKL. Bằng chứng này kiểm tra đường đọc và ghi tensor đơn lẻ. [Lock ứng viên](../security/diffusers-linux-cpu-rust.candidate.json)

**BLOCKED tại PyTorch 2.15.0+cpu.** Cấu hình của đúng wheel báo `USE_MKL=ON`, Intel oneMKL **2024.2**, build 20240605. Intel liệt kê bản trước 2025.2 cho **CVE-2025-31948**, mức Medium theo CVSS 4.0. `libtorch_cpu.so` không có DT_NEEDED libmkl, nên bản vá hệ thống không cho bằng chứng thay binary nhúng. Còn thiếu wheel CPU có oneMKL đã vá, wheel build từ source với BLAS phù hợp, hoặc bằng chứng đường gọi đủ để loại trừ ảnh hưởng cho đúng artifact. Index PyTorch CPU x86-64 CPython 3.12 chỉ có pin 2.15.0 trong các dòng 2.15 và 2.16 được kiểm tra. Conda Forge có hai gói CPU generic tương ứng với `nomkl` trong metadata. Chúng mới được đối chiếu metadata và cần lock, audit prefix riêng nếu chọn. [Intel advisory](https://www.intel.com/content/www/us/en/security-center/advisory/intel-sa-01366.html) · [PyTorch CPU index](https://download.pytorch.org/whl/cpu/torch/) · [Conda Forge](https://anaconda.org/conda-forge/pytorch/files)

Hồi quy theo Pillow đã build **81 PASS, 0 FAIL, 1 SKIP Windows-only**. Ruff và hai smoke cấu hình đạt. Cài toàn prefix, import Diffusers, CLIP PIL, nạp Safety Checker, adapter và inference thật chưa chạy. Cloud RC và tích hợp main chờ M1B.

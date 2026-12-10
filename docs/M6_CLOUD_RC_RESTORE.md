# Tái lập Cloud Release Candidate

Bản freeze ghim source tại `c44dd4ed3e829e076c98e4fd32faeb36e747478c` và tree `043cbeeeb53c028b482c39028e982b59725b14ed`. SHA-256 của mã engine, đồng hồ kiểm thử, các manifest và Cargo.lock được lưu riêng. Các digest trong hồ sơ nghiệm thu cũ giữ nguyên. [Freeze](../security/cloud-rc.freeze.json) · [Commit GitHub](https://github.com/hoangbacay/local-fashion-ai/commit/c44dd4ed3e829e076c98e4fd32faeb36e747478c)

## Cloud RC dựng lại ngày 2026-12-10

Bản v2 giữ 64 gói Conda, các pin model/checker và toàn bộ wheel upstream của bản freeze. Năm ELF Rust được dựng lại từ sdist và Cargo.lock đã ghim với Rust/Cargo 1.98.1. Bản v2 dùng glibc Debian `2.41-12+deb13u6` theo DSA-6693-1. Các digest bản cũ vẫn dùng để kiểm tra staging bản cũ. [Manifest v2 và kết quả smoke](../security/cloud-rc.rebuild-v2.json)

Bản dựng của cả năm extension khác digest ELF cũ trước khi đóng gói. Hai lần build tại cùng đường dẫn đã tái tạo byte của cả năm ELF, kể cả Kernels. Build thử Safetensors ở đường dẫn khác giữ toolchain, feature, flags và epoch, nhưng tạo digest khác và chứa đường dẫn mới trong ELF. Thiếu bản ELF và đường dẫn đầy đủ của lần đóng băng cũ nên chưa thể xác định toàn bộ nguồn chênh lệch lịch sử. Hai lần đóng gói từng ELF v2 cho wheel byte-identical, dùng ZIP timestamp và mode cố định. Hồ sơ ghi riêng digest ELF và wheel, thư viện DT_NEEDED, SBOM, advisory và output thực tế.

Từ thư mục repo, chạy install script ở dưới để chuẩn bị Pillow, Ruff, font Cloud và runtime. Có thể chạy riêng `setup_rc_v2.sh` nếu môi trường phát triển đã được chuẩn bị.

```sh
bash scripts/cloud/install_rc_v2.sh
bash scripts/cloud/check_rc_v2.sh
bash scripts/cloud/run_rc_v2.sh smoke
```

Từ terminal của desktop Cloud, dùng `bash scripts/cloud/run_rc_v2.sh desktop`. Launcher Cloud v2 đặt deadline worker 300 giây để có dư địa cho CPU giới hạn. Vẫn có thể chạy lại một preset cụ thể với `benchmark --preset SPORT --output <thư-mục-mới>`. Setup băm lại archive trong staging nếu có. Một workspace sạch tải artifact công bố và dựng năm wheel Rust từ cache nội dung đã khóa. Đường dẫn tuyệt đối `/workspace/scratch/lfa-rc-bootstrap` dành cho bản build v2 và cần trống khi dựng từ đầu. Nếu đã có build cũ, giữ nó ở thư mục khác trước khi thử lại. Prefix được đánh dấu sau khi lắp thành công. Các lần khởi động worker dùng bộ lọc socket và Safety Checker trong source đã ghim.

Các đường dẫn mặc định nằm dưới `/workspace/scratch`. `lfa-rc-review-stage` chứa archive, model và cấu hình đã ghim. `lfa-rc-review-prefix` chứa runtime đã lắp. `local-fashion-ai-rc-v2/download-cache` là cache đầu vào dựng Rust. `local-fashion-ai-dev` chứa Ruff, Pillow và font X11. Install script tái sử dụng wheel Pillow và cache tải của môi trường phát triển sau khi băm lại. Pip chỉ lấy wheel theo lock cục bộ trong tiến trình chặn mạng.

### Dựng từ cache dự án trống và giữ runtime hiện có

Trên Debian Cloud x86-64 có các công cụ hệ thống đúng SHA-256 và Docker rootless do môi trường cung cấp, tạo một thư mục riêng ngoài checkout. Chạy các lệnh dưới cùng một phiên shell để dùng đúng thư mục.

```sh
export LFA_CLOUD_ROOT=$(mktemp -d /workspace/scratch/lfa-cloud-clean.XXXXXX)
bash scripts/cloud/install_rc_v2.sh
bash scripts/cloud/check_rc_v2.sh
bash scripts/cloud/run_rc_v2.sh smoke --output "$LFA_CLOUD_ROOT/smoke.png"
```

Setup tải lại các đầu vào dự án đã ghim và dùng cache, staging, prefix, venv, font riêng. Khi dựng Rust, bước tải và đối chiếu nguồn chạy trước. Bước biên dịch giữ đường dẫn logic `/workspace/scratch/lfa-rc-bootstrap` trong container rootless dùng `--network none`, root filesystem chỉ đọc và không có capability. Mount build trỏ vào thư mục mới dưới `LFA_CLOUD_ROOT`. Hai thư mục `scripts/cloud` và `security` cùng các đường dẫn công cụ host được gắn chỉ đọc. Image rỗng tạo tại chỗ, không kéo image từ registry. Trình đóng gói vẫn đối chiếu ELF và wheel với pin RC v2 trước khi đưa vào staging. Bước lắp runtime dùng các công cụ và bộ lọc mạng đã ghim trong freeze.

Đây là quy trình dựng lại từ cache **dự án** trống trên image Codex Cloud có sẵn. Công cụ nền Debian, CPython và Docker do image cung cấp. Khi bootstrap hoặc build bị gián đoạn, giữ thư mục lần thử làm bằng chứng và chọn thư mục riêng mới để thử lại. Nếu chỉ thiếu đường dẫn cũ sau khi thử, bỏ `LFA_CLOUD_ROOT` để quay lại runtime mặc định.

### Kết quả dựng lại từ cache dự án trống ngày 2026-12-10

- Từ một thư mục trống, tải và đối chiếu 109 tệp phân phối cho runtime, gồm 64 archive Conda, 30 wheel upstream, 13 tệp model/cấu hình và hai đầu vào lắp prefix. Tải 719 archive crate theo Cargo.lock và đối chiếu commit/tree của `hf-hub`. Chỉ tái sử dụng cache đã tải trong lần thử này khi tiếp tục sau khi sửa origin tải giấy phép Kernels và ánh xạ linker trong container.
- Năm ELF Rust và sáu wheel nội bộ, gồm Pillow, khớp kích thước và SHA-256 đã ghim. Đã kiểm tra wheel RECORD lúc lắp 64 gói Conda và 36 wheel vào prefix mới. Nhập thành công cả năm extension Rust và Pillow từ prefix này. JPEG, PNG qua zlib, WebP và Torch CPU dùng OpenBLAS đều đạt. Probe IPv4 và IPv6 bị chặn trong tiến trình kiểm thử.
- Hồi quy trên prefix mới đạt 83 PASS, 0 FAIL và 1 SKIP dành riêng cho Windows. Ruff và kiểm tra cấu hình đạt. Install script đã chạy lại với cache riêng và băm lại wheel Pillow đã dựng cùng wheel Ruff trước khi cài offline. Cấu hình và các tệp của runtime mặc định vẫn giữ nguyên.
- Inference CPU trên mannequin tổng hợp, preset Casual, màu xanh và seed 31415 tạo PNG có SHA-256 `11e39ac016bd3e536dd783f53c4cbfc3f99cf68f48fefc1f04641da6d7c6b6b2`, đúng bằng kết quả đã đóng băng. Không có pixel nào thay đổi ngoài mask. Safety Checker của pipeline và kiểm tra ảnh ghép đạt. Hủy, deadline và dọn worker cũng đạt. Lần này ghi 153,92 giây cho inference và 27,59 giây cho kiểm tra ảnh ghép. Đây là số đo smoke của lần dựng này.

## Staging và lắp lại prefix

Chuẩn bị staging ngoài Git trên Debian Cloud x86-64 với các công cụ khớp hash trong freeze. Tách tải và dựng offline. Sau khi đối chiếu nguồn, tải đúng pin còn thiếu, kiểm tra kích thước, hash và chữ ký áp dụng, dùng cấu trúc sau.

| Đường dẫn dưới staging | Nguồn |
| --- | --- |
| `conda/<filename>` | 64 archive, URL và SHA-256 theo mục `packages` của lock OpenBLAS. |
| `wheels/<filename>` | 36 wheel theo `wheel_layer.packages`. URL upstream cho wheel nguyên bản nằm trong lock Rust ứng viên, tra theo tên file và SHA-256. Sáu wheel nội bộ lấy từ bản sao đã xác minh hoặc dựng lại theo phần bên dưới. |
| `tools/<filename>` | Gói glibc Debian khớp Packages index đã ký và wheel Rattler dùng riêng để link cache. Freeze ghi pin và nguồn. |
| `model/`, `diffusers/config/`, `diffusers/checker/`, `diffusers/feature_extractor/` | URL Hugging Face ghim revision và SHA-256 của 13 tệp model/config trong freeze. Model nguồn dùng Safetensors. |

[Lock runtime](../security/pytorch-cpu-conda.candidate.json) · [Nguồn wheel](../security/diffusers-linux-cpu-rust.candidate.json)

`stage_rc.py` tải các tệp công bố còn thiếu và băm lại cache ở mỗi lần chạy. Với wheel PyPI, nó tra URL theo tên tệp, phiên bản, size và SHA-256 đã ghim để xử lý URL CDN cũ. Mã 2 báo staging còn thiếu wheel phải tự build. Mã 0 xác nhận đủ tệp cho bước xác minh tiếp theo. Nếu staging có tệp sai pin, công cụ dừng để giữ bằng chứng.

```sh
/usr/bin/python3 -I -S -B scripts/cloud/restore_rc.py "$staging"
/usr/bin/python3 -I -S -B scripts/cloud/restore_rc.py "$staging" --assemble "$new_prefix"
```

Lệnh thứ hai tạo thư mục mới, dùng env sạch và seccomp. Mỗi archive được băm trước khi giải nén. Decoder Zstandard 1.6.0 từ lock xử lý closure sau khi bootstrap hai archive decoder đã ghim. Trình link Rattler dùng cache đã xác minh, kiểm tra đầy đủ và tắt link scripts; fallback đến đường dẫn archive không tồn tại. Wheel layer chỉ chứa wheel phẳng có RECORD khớp, tách khỏi Conda và chạy với `-I -S`. glibc Debian được giải nén riêng, không sửa hệ thống. Giữ thư mục một lần dựng bị lỗi để đối chiếu và dùng đường dẫn đích mới khi chạy lại.

Dùng `$new_prefix/conda`, `$new_prefix/debian/usr/lib/x86_64-linux-gnu`, `$new_prefix/wheels` và các đường dẫn model/config dưới staging trong lệnh hiện có. [Cách chạy và smoke](M6_CLOUD_RC.md)

## Dựng lại wheel nội bộ

| Đầu ra | Recipe và nguồn gốc |
| --- | --- |
| Pillow 13.0.0 Linux | Dùng sdist, hai wheel build và chín gói SDK .deb đã đối chiếu index Debian có chữ ký. `rebuild_rc_pillow.py` đối chiếu hash, giải nén SDK và tạo build-site offline trong thư mục mới. Dùng đúng CPython 3.12.14 và GCC đã ghi. Giữ JPEG/WebP/zlib, tắt các codec ngoài MVP theo manifest và dùng SOURCE_DATE_EPOCH cố định. [Hồ sơ build](../security/pillow-linux-source-build.json) |
| Năm extension Rust | Giải nén sdist đã ghim, dùng Cargo.lock đã vá của repo và Debian Rust/Cargo 1.98.1 cùng dependency toolchain đã ghi. Vendor từng crate theo checksum trong Cargo.lock; dependency Git của kernels ghim commit và tree. Giữ môi trường offline, Cargo vendor, SOURCE_DATE_EPOCH `1796688000` và ABI CPython 3.12. [Hồ sơ Rust](../security/rust-remediation.json) |

Dùng `cargo build --release --locked --offline --message-format=json` và `cargo metadata --locked --offline --format-version 1` với cùng manifest/features. Lưu compiler events và metadata để tạo SBOM từ đồ thị thực build. Dùng `PYO3_PYTHON` trỏ đến CPython đã xác minh. Thư mục source và target, tên log, ABI và ELF kỳ vọng nằm trong recipe đóng gói. Nếu hash ELF khác, giữ output ngoài runtime và đối chiếu path build, flags cùng toolchain trước khi chấp nhận.

| Thành phần | Manifest Cargo trong sdist | Cấu hình chính |
| --- | --- | --- |
| safetensors | `bindings/python/Cargo.toml` | `pyo3/extension-module`, đầu ra `libsafetensors_rust.so`. |
| tokenizers | `bindings/python/Cargo.toml` | `ext-module,abi3`, giữ Oniguruma đã audit. |
| pydantic-core | `Cargo.toml` | `pyo3/extension-module`, `RUSTFLAGS=-C force-frame-pointers=yes`. |
| hf-xet | `hf_xet/Cargo.toml` | Package `hf_xet` với `pyo3/extension-module`. Mặc định giữ `no-default-cache` và `elevated_information_level`. Graph dependency bật Python và rustls. |
| kernels | `Cargo.toml` | Workspace package `kernels-python` với `pyo3/extension-module` và nguồn hf-hub pin dùng rustls. |

`scripts/cloud/repack_rc_rust.py` đối chiếu ELF, tạo SBOM và đóng gói năm wheel. Các wheel upstream cũ trong freeze chỉ cung cấp METADATA và tệp Python/notice được liệt kê. Đặt LICENSE upstream của kernels vào thư mục build theo tên và SHA-256 trong freeze. Dùng runner Python ở dưới để import công cụ trong thư mục script mà vẫn khóa site startup.

```sh
run_build_tool() {
  "$verified_python" -I -S -B \
    -c 'import runpy,sys;sys.path.insert(0,sys.argv.pop(1));sys.argv=sys.argv[1:];runpy.run_path(sys.argv[0],run_name="__main__")' \
    "$PWD/scripts/cloud" "$@"
}
run_build_tool scripts/cloud/rebuild_rc_pillow.py \
  --source "$pillow_sdist" --native-debs "$verified_debs" --build-wheels "$verified_build_wheels" \
  --output "$new_build"
run_build_tool scripts/cloud/repack_rc_rust.py "$cargo_build_root" "$metadata_wheels" "$new_wheels"
```

`run_build_tool scripts/cloud/stage_rc.py "$staging"` chuẩn bị archive có URL công bố.
`run_build_tool scripts/cloud/rebuild_rc_rust.py "$cargo_build_root" "$download_cache"` tải hoặc băm lại sdist, crate, gói Debian và đầu vào đóng gói. Công cụ kiểm tra commit/tree hf-hub, dựng offline vào thư mục chưa tồn tại và giữ compiler events cùng Cargo metadata. Các wheel upstream dùng làm metadata nằm trong `$download_cache`. Mã 2 của công cụ dựng Rust giữ ELF lệch pin trong thư mục build để phân tích. Chỉ chuyển wheel đã khớp pin vào staging runtime.

## Bằng chứng lần chuẩn bị M7

Đã lắp offline prefix và wheel layer mới từ bản export sạch của source RC cùng các archive local khớp pin. Pillow build lại từ sdist vào đường dẫn mới và đúng SHA-256. Cả năm extension Rust build offline với Cargo target trống, source và vendor cache đã ghim. Cả ELF và wheel tạo lại đều khớp SHA-256. Prefix tái lập cho 83 PASS và 1 SKIP dành riêng cho Windows. Ca mannequin áo khoác cho đúng SHA-256 của RC. Khả năng tải lại toàn bộ archive từ các nhà cung cấp khi staging rỗng vẫn chưa được kiểm tra. [Hồ sơ chuẩn bị M7](M7_PREPARATION.md)

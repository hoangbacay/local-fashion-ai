# M7 · Khắc phục runtime Windows từ source

**WINDOWS BUILD AND RUNTIME HOLD.** Kế hoạch giữ 43 wheel trong danh mục ứng viên và yêu cầu thay sáu wheel trước khi cài. Các gói thay thế vẫn cần metadata, hash, license, SBOM và bằng chứng Windows riêng. [Danh mục Windows](../security/windows-m7.candidate.json) · [Khóa đầu vào](../security/windows-m7.source-plan.json)

Ngày 2026-12-10, kiểm tra lại staging Cloud khớp đủ 14 archive trong khóa đầu vào. GitHub ghi nhận một lượt Windows CPU thủ công đã chạy cho M5 tại `a1172e8f`. Workflow hiện còn điều kiện `if: false`. Quyền một lượt M5 đã dùng hết. Manifest offline ghi riêng trạng thái này với sáu wheel cần thay và các tiêu chí nghiệm thu native Windows. [Lượt M5](https://github.com/hoangbacay/local-fashion-ai/actions/runs/47246343237) · [Manifest triển khai offline](../security/windows-m7.offline-deployment.json)

Lượt dựng M7 đầu tiên dùng workflow dành riêng cho nhánh chạy một lần `m7/windows-build-run-1`, yêu cầu attempt 1 và quyền `contents: read`. Báo cáo sau khi build dự kiến gồm hash, ABI, SBOM và import PE. Wheel và binary nằm trong staging tạm của runner. Chủ sở hữu đã cấp một lượt build thay thế và giữ quyền cho một lượt Windows CPU tích hợp có điều kiện, cả hai trên runner chuẩn miễn phí `windows-2025`. Lượt tích hợp cần đủ sáu wheel đã đạt Security Gate, có cách tái tạo hoặc đưa artifact vào runner mới an toàn và có bằng chứng cách ly độc lập. [Workflow build](../.github/workflows/m7-windows-artifacts.yml)

Lượt M7 số 1 dừng ở preflight. Nhãn `windows-2025` cấp image `20261129.326.1` có Visual Studio 2026, khác image tham chiếu `20261207.357.1` có Visual Studio 2022. Checkout đã hoàn tất. Các bước tải nguồn trên runner và dựng binary đều bị bỏ qua. Danh mục tại commit `6ebce85` ghi VS Enterprise 2026 18.12.1 (18.12.12412.261), thành phần MSVC 14.44, SDK 10.0.26100.0 và cache Python 3.14.10. Bản linker, UCRT, chữ ký và hash của các tệp thực tế vẫn cần xác minh trên runner. [Job M7](https://github.com/hoangbacay/local-fashion-ai/actions/runs/48504154468) · [Image được cấp](https://github.com/actions/runner-images/releases/tag/win25-vs2026%2F20261129.326)

Hai image Windows Server 2025 mới nhất được công bố ngày 2026-12-08, `20261207.335.1` và `20261207.357.1`, cùng ghi build `10.0.26100.33828`. Microsoft ghi hai build đã vá CVE-2026-122215 (CVSS 8,2) là `10.0.26100.34029` và `10.0.26100.33919`, tương ứng với gói cập nhật áp dụng. Các bản VS công bố cũng thấp hơn 18.12.2 và 17.14.46, hai bản đã vá CVE-2026-139925 và CVE-2026-144362. Giữ preflight và khóa workflow hiện tại. Cả hai lượt còn lại chưa dùng. Khi GitHub cung cấp image chuẩn có bản vá áp dụng, cần xác minh phiên bản, provenance, tương thích và chữ ký/hash trước khi dùng lượt build thay thế. [Hồ sơ runner](../security/windows-m7.runner-review.json) · [MSRC tháng 12](https://api.msrc.microsoft.com/cvrf/v3.0/cvrf/2026-Dec)

Đã kiểm tra lại trên Cloud 14 archive nguồn, năm wheel chỉ lấy metadata, 719 crate và cây hf-hub đã ghim. Gói CMake khớp bảng SHA-256 ký bởi khóa Kitware công bố, và Ninja khớp digest asset của nhà phát hành. Image tham chiếu `20261207.357.1` có Python 3.14.10. Preflight dùng bộ cài CPython 3.14.11 đã ghim trong runner khi cache thiếu và yêu cầu chữ ký Authenticode hợp lệ trước khi chạy. [Khóa công cụ build](../security/windows-m7.build-tools.json)

Ngày 2026-12-11, GitHub chưa công bố image Windows x64 mới hơn. Bản tin MSRC cập nhật lúc 01:26:56 giữ nguyên bản vá cho CVE-2026-122215, CVE-2026-139925 và CVE-2026-144362. Bản tin bổ sung CVE-2026-105519 (IIS) và CVE-2026-145712 (DFS) có mục dành cho Windows Server 2025 và 2022. Khi xét image mới, đối chiếu bản vá và mức độ áp dụng với vai trò, thành phần thực tế trên runner. Security Gate vẫn HOLD và cả hai lượt CI còn nguyên. [Image GitHub](https://github.com/actions/runner-images/releases) · [MSRC tháng 12](https://api.msrc.microsoft.com/cvrf/v3.0/cvrf/2026-Dec)

## Chọn phương án

- Hai bản pydantic phải khớp theo pin `pydantic-core==2.50.5`. Transformers 5.25.0 yêu cầu `tokenizers>=0.23.1,<0.24.0` và `kernels>=0.19.1,<0.20`. HF Hub 2.5.0 yêu cầu hf-xet trên AMD64 ngay cả khi app tắt chức năng tải. Giữ phiên bản hiện tại và áp dụng các Cargo.lock đã vá. Wheel Rust Windows upstream vẫn HOLD. [Các bản PyPI](https://pypi.org/project/tokenizers/#history) · [Đồ thị Rust Windows dự kiến](../security/windows-m7.rust-projection.cdx.json)
- Cấu hình Pillow từ source giữ JPEG, WebP và zlib cho PNG, đồng thời bỏ FreeType, libpng, TIFF, OpenJPEG, AVIF, Little CMS, Raqm, XCB và libimagequant khỏi build Pillow. _imagingft_.pyd phải vắng mặt. Kiểm kê link map và kiểm thử PNG, JPEG, WebP qua app. Audit libpng của Tcl/Tk riêng theo đúng DLL. [CVE-2026-50811](https://www.cve.org/CVERecord?id=CVE-2026-50811) · [Pillow build options](https://pillow.readthedocs.io/en/stable/installation/building-from-source.html)
- Đã chạy `cargo tree --locked --offline --target x86_64-pc-windows-msvc --edges normal,build` từ source đã kiểm tra và so từng Cargo.lock với pin. Truy vấn OSV trên toàn bộ PyPI lock và crate đã resolve. Bốn kết quả là thông báo ngừng bảo trì đối với chrono, humantime, pin-utils và paste. Cần đối chiếu crate phía build host và đồ thị thật từ compiler events trên Windows. [Hồ sơ Cargo Linux](../security/rust-remediation.json) · [OSV](https://osv.dev/)

## Chuẩn bị build trên Windows đã được phê duyệt

Đặt 14 archive trong `sources/` dưới staging và kiểm tra bằng lệnh bên dưới. Đã đối chiếu toàn bộ 14 tệp trên Cloud. Exit 2 báo dữ liệu khớp nhưng cổng build Windows vẫn HOLD. Tập wheel triển khai được kiểm tra riêng bằng cùng verifier ở chế độ mặc định.

```text
<verified-python> -I -S -B scripts/windows/verify_m7_artifacts.py --sources <local-staging>
```

1. Xác nhận image standard `windows-2025`, Windows build, phiên bản MSVC x64 và Windows SDK được định danh. So hash, nguồn, chữ ký và advisory của `cl.exe`, `link.exe`, SDK, UCRT, CMake, Ninja, CPython 3.14.11 và dependency của toolchain trước khi dùng. Dùng tool từ image đã thẩm định hoặc archive chính thức đã ghim. Setup chạy bằng tài khoản thường trong staging tạm, giữ công cụ ngoài runtime.
2. Xác minh manifest Rust 1.98.1 chính thức với release key ghi trong khóa. Các archive Windows Cargo, rustc và rust-std đã khớp SHA-256 của manifest có chữ ký. Tạo prefix riêng từ đúng thành phần bin/lib của các archive và xác nhận `rustc -vV` báo host `x86_64-pc-windows-msvc`. Thư mục Python dùng exact CPython GIL x64, headers và `python314.lib`; khi dùng `abi3` kiểm tra `python3.lib` và tag ABI. [Rust release key](https://www.rust-lang.org/policies/keys)
3. Tải và kiểm tra toàn bộ sdist, lock, crate checksum và cây Git hf-hub theo manifest. Tái tạo Cargo vendor directory từ byte đã kiểm tra và sinh cấu hình source replacement theo thư mục staging mới. Mỗi package có một target dir mới. Khóa outbound sau khi chuẩn bị đầu vào, đặt `CARGO_NET_OFFLINE=true`, `PYO3_PYTHON` trỏ đến interpreter đã xác minh, `SOURCE_DATE_EPOCH=1796688000`. Audit AWS-LC Windows cụ thể. Thử `AWS_LC_SYS_NO_ASM=1` cùng `AWS_LC_SYS_PREBUILT_NASM=0` để build từ source C và không link object NASM đóng sẵn. Kiểm tra build notices và link map. Nếu upstream không hỗ trợ cấu hình đó trên runner, giữ HOLD cho đến khi có NASM đã thẩm định.
4. Đối chiếu lại các trường METADATA, license, tên hàm `PyInit_*` và tag wheel. Dùng wheel builder đã xác minh hoặc đóng gói từ PE mới build, Python sources đã ghim, METADATA chính thức, license/SBOM cùng RECORD tạo lại. Giữ một profile `cp314-cp314-win_amd64` cho Windows để hạn chế giả định về ABI. Chỉ dùng tag abi3 nếu build và import chỉ dùng stable ABI. Maturin 1.16.0 Windows đã khớp hash PyPI nhưng wheel công cụ thiếu SBOM nhúng. Giữ nó ngoài chuỗi build cho đến khi audit có đủ bằng chứng.
5. Tạo SBOM từ compiler events và xác minh RECORD, PE machine AMD64, exports, SHA-256, thư viện link tĩnh, import thường/delay-load và DLL thực tế. Kiểm thử riêng từng extension trước khi triển khai runtime. Nếu runner cho phép, build lần hai trong target mới, dùng path remapping và C locale. Ghi lại SHA-256 cả hai và phân tích timestamp/debug path nếu khác. Một wheel không khớp pin cũ chỉ được xem xét như artifact mới.

### Rust · Cargo profiles

Chạy Cargo từ từng workspace tương ứng. Cài đúng Cargo.lock đã ghim vào vị trí dưới đây. Thêm `--release --locked --offline --target x86_64-pc-windows-msvc --message-format=json --lib` khi build và lưu metadata với cùng feature. Rust không có bước vá PE sau build.

| Sdist | Chọn package và feature | Cargo.lock tại |
| --- | --- | --- |
| Safetensors | `--manifest-path bindings/python/Cargo.toml -p safetensors-python --features pyo3/extension-module` | `bindings/python/` |
| Tokenizers | `--manifest-path bindings/python/Cargo.toml -p tokenizers-python --features ext-module,abi3` | `bindings/python/` |
| pydantic-core | `-p pydantic-core --features pyo3/extension-module` và `RUSTFLAGS=-C force-frame-pointers=yes` | root |
| hf-xet | `--manifest-path hf_xet/Cargo.toml -p hf_xet --features pyo3/extension-module` với các default đã audit | `hf_xet/` |
| Kernels | `-p kernels-python --features pyo3/extension-module` với cây hf-hub ghim | root |

### Pillow · Codec profiles

Trong Developer Command Prompt x64 đã xác minh, dùng CMake với `-G Ninja -DCMAKE_BUILD_TYPE=Release` và output riêng cho từng source. Link runtime MSVC dùng cấu hình tương ứng với CPython. Khi CMake tạo thêm target tiện ích, chỉ build các target thư viện cần dùng.

| Source đã khóa | Cấu hình static ứng viên |
| --- | --- |
| libjpeg-turbo 3.2.1 | `-DENABLE_SHARED=OFF -DENABLE_STATIC=ON -DWITH_SIMD=OFF -DWITH_TURBOJPEG=OFF`. Target `jpeg-static` với headers và `jconfig.h` của đúng build. |
| libwebp 1.6.0 | `-DBUILD_SHARED_LIBS=OFF -DWEBP_LINK_STATIC=OFF -DWEBP_BUILD_LIBWEBPMUX=ON`. Tắt các options dành cho CLI, extras và test. Dùng linker directive MSVC SharpYUV từ recipe Pillow upstream. Đã thử áp patch trên sdist ghim và ghi hash trước/sau. Build `webp`, `webpmux` và `webpdemux`; kiểm tra `libsharpyuv.lib` trong link map. [Patch](../scripts/windows/patches/libwebp-1.6.0-msvc-link.patch) |
| zlib 1.4 | `-DZLIB_BUILD_SHARED=OFF -DZLIB_BUILD_STATIC=ON -DZLIB_BUILD_TESTING=OFF`. Target `zlibstatic` với headers sinh ra từ CMake. |

Dùng `JPEG_ROOT`, `WEBP_ROOT`, `ZLIB_ROOT` trỏ tới prefix chứa đúng `lib` và `include`. Pillow tìm `jpeg.lib` hoặc `libjpeg.lib`, `z.lib` hoặc `zlib.lib` và các archive WebP theo tên chuẩn. Nếu tên archive static khác tên Pillow tìm, copy đúng archive đã băm sang tên chuẩn trong build prefix và giữ SHA-256. Đối chiếu thêm `sharpyuv` qua link map và chỉ mở build profile sau khi linker thực tế chấp nhận closure. Dùng setuptools/pybind11 đã ghim với `platform-guessing=disable`, khóa cấu hình chỉ JPEG/WebP/zlib. Smoke xác nhận các codec ngoài phạm vi vắng mặt. [Khóa và chính sách build Pillow Cloud](../security/pillow-linux-source-build.json)

## Runner và cổng tích hợp

Windows standard GitHub-hosted là ứng viên CPU miễn phí của repo Public. Lượt M5 đã dùng hết quyền một lần. Sau phê duyệt M7, lượt build dùng source và build inputs đã khóa, quyền `contents: read`, job có deadline, log chỉ giữ phiên bản, hash, kết quả advisory và trạng thái. Dùng runner Windows tích hợp sau khi có binary đạt cổng và ranh giới egress đã xác minh. Nếu các wheel không được lưu giữa hai lượt, build lại từ lock và so digest trước cài. Kiểm tra Job Object và AppContainer hoặc boundary mạng đã được duyệt độc lập. Dùng canary nội bộ với control dương và worker/child IPv4, IPv6 phải bị chặn. Giữ runner chuẩn ở trạng thái HOLD cho inference nếu không chứng minh được ranh giới mạng. Quyết định PC/GPU áp dụng riêng. [Quy trình cài và rollback](INSTALL_WINDOWS.md) · [Standard runner](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners)

Thứ tự smoke sau cổng là CPython/Tcl/Tk → Pillow → Diffusers và Torch trên CPU → CLIP PIL → nạp 396 learned parameters strict và kiểm tra cả trường hợp verdict từ chối → model Safetensors local → controller → timeout, cancellation, giới hạn nhớ và cleanup → GUI và toàn bộ regression. Nhãn runner chọn image động. Phải kiểm chứng image và bản CPython 3.14.11 thực có Tcl/Tk trước khi thực thi. [Hồ sơ runner](../security/windows-m7.runner-review.json)

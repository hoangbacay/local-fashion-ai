# Kế hoạch triển khai an toàn trên Windows

Tài liệu S0 dùng để chuẩn bị cho M7. Bắt đầu sau khi M6 đạt tiêu chí và chủ sở hữu duyệt. Xác minh mục tiêu Windows 11, GTX 1660 SUPER 6 GB và RAM từ 64 GB bằng PC thực tế ở M7.

1. Làm preflight chỉ đọc khi được cấp quyền. Kiểm tra phiên bản/edition Windows, Defender Real-time Protection và chữ ký, Firewall, GPU/VRAM/driver, Python, Git, dung lượng đĩa và phạm vi thư mục. Dùng công cụ sẵn có như `Get-MpComputerStatus`, `Get-NetFirewallProfile`, `nvidia-smi`, `python --version` và `git --version`. Nếu cơ chế bảo vệ quan trọng bị tắt hoặc chưa xác minh được, dừng ở BLOCKED.
2. Trình duyệt danh sách tải gồm commit/tag, publisher, version, URL, size, SHA-256, chữ ký nếu có, license, phụ thuộc, đích cài, quyền, rủi ro và cách xác minh theo [kế hoạch artifact](security/ARTIFACT_VERIFICATION.md).
3. Sau duyệt tải, lưu vào staging đã duyệt. Kiểm tra nguồn, hash/chữ ký, archive paths, nội dung script, CVE, quyền yêu cầu và quét bằng Defender. Staging chỉ là thư mục chuẩn bị. Có thể kiểm tra cô lập trong VM hoặc Windows Sandbox khi phù hợp, không dựa vào hỗ trợ CUDA tại đó.
4. Xin duyệt riêng trước khi cài/chạy và trước khi chạy GPU test trên host. Dùng tài khoản thường, venv, artifact xác minh và loopback, không chỉnh bảo mật Windows hay driver. Sau khi chạy smoke test GPU, đo hiệu năng thực tế, kiểm thử offline và privacy trước khi nghiệm thu.

## Danh mục chuẩn bị cho Windows 11 và GTX 1660 SUPER

Danh mục này phục vụ chuẩn bị RC và thẩm định metadata. Giữ runtime ứng dụng và runtime ComfyUI ở hai venv. Các pin Windows phụ thuộc vào M1B và kết quả preflight chỉ đọc trên máy mục tiêu sau khi chủ sở hữu cấp quyền. [Model và runtime](COMFYUI_CONTRACT.md#windows-cuda-và-6-gb-vram)

| Thành phần | Ứng viên và điều kiện còn thiếu |
| --- | --- |
| Desktop | CPython 3.14.10 x64 có GIL, Tkinter và Pillow 13.0.0 Windows. Đã kiểm thử trên runner Windows Server 2025. Artifact CPython cho máy mục tiêu còn cần hồ sơ nguồn, hash và chữ ký. |
| ComfyUI | Source v0.47.0 tại `4ff9e8438fef74e5953a852e9ce22b738f0c837a`, CPython 3.13 x64 là ứng viên. Cần khóa closure Windows x64, xác minh license và có PyAV đã vá theo đúng platform. |
| `torch-2.14.1+cu130-cp313-cp313-win_amd64.whl` | 1.990.610.146 byte. SHA-256 kỳ vọng `f064c797bb497daf2b2b5e32b6d794abef087e3f24e758e6c6f8010bd2698319`. [Artifact chính thức](https://download-r2.pytorch.org/whl/cu130/torch-2.14.1%2Bcu130-cp313-cp313-win_amd64.whl) |
| `torchvision-0.29.1+cu130-cp313-cp313-win_amd64.whl` | 6.566.281 byte. SHA-256 kỳ vọng `8c3f9aea88ab9d28be63d8bc09103d49dccfae26965d8a94c99522417b8c8db1`. [Artifact chính thức](https://download-r2.pytorch.org/whl/cu130/torchvision-0.29.1%2Bcu130-cp313-cp313-win_amd64.whl) |
| Model | Ưu tiên SD 1.5 Base Comfy-Org safetensors đã ghim. Tuyến tải còn BLOCKED. Cần xác minh bytes, license, kiến trúc và workflow trước khi thêm vào bộ cài offline. [Hồ sơ model](MODEL_VERIFICATION.md) |

Size của hai wheel CUDA được ghi từ HTTP HEAD và hash lấy từ index. Chưa tải để kiểm tra native libraries, giấy phép nhúng hoặc `sm_75` của đúng artifact. Sau duyệt M7, đối chiếu driver hiện hữu với runtime, xác nhận kiến trúc trong `torch.cuda.get_arch_list()`, thử 512 × 512 batch 1 và đo peak VRAM. Giữ Windows 11 và GPU mục tiêu **NOT VERIFIED** đến khi có bằng chứng thực tế.

## M5 · Chuẩn bị offline

Các script trong `scripts/windows/` đã được kiểm thử trên Windows Server 2025 GitHub-hosted. Kết quả runner và phạm vi nghiệm thu nằm ở cuối trang. Windows 11 và GTX 1660 SUPER trên PC mục tiêu vẫn **NOT VERIFIED**. Cổng duyệt cài và chạy trên PC áp dụng riêng.

1. `security_check.ps1` đọc trạng thái bảo mật bằng quyền thường. Kết quả UNKNOWN hoặc FAIL cần được xử lý theo quy trình phê duyệt hiện có. Script không sửa thiết lập Windows.
2. `doctor.ps1 -PythonPath <python.exe>` kiểm tra bản CPython 3.14 x64 có GIL, Tkinter/Tcl và metadata Pillow nếu đã có. Xác nhận riêng bản phân phối Python, Tcl/Tk thực tế và nguồn artifact. [Ma trận Python](PYTHON_COMPATIBILITY.md) · [Tcl/Tk](DESKTOP_DEPENDENCIES.md)
3. Sau duyệt tải, kiểm tra đúng wheel bằng `verify_download.ps1 -WheelPath <wheel>`. Sau duyệt cài/chạy, dùng `setup.ps1 -PythonExe <python.exe> -WheelPath <wheel>` trong checkout local đã duyệt. Setup yêu cầu venv đích mới và package offline đã khóa, không truy cập registry hay tìm package khác.
4. `test.ps1` chạy unit/imaging, gồm fixture Unicode, đường dẫn có khoảng trắng và phép thử tệp khóa bằng Windows API. `start.ps1` hoặc `start.bat` chạy desktop từ venv dự án. Bắt đầu bằng tài khoản thường và fixture tổng hợp. Nếu PowerShell chặn script, dừng và kiểm tra chính sách hiện hành. Không thay Execution Policy.
5. Kiểm thử trên NTFS local. Xác nhận từ chối tệp reparse, quyền ghi, không clobber, dọn staging và đóng UI. Đường dẫn trong test Linux không chứng minh semantics NTFS.

### Kết quả xác minh tĩnh Pillow Windows

- **PASS nguồn và byte thực.** Đã tải đúng một wheel, `pillow-13.0.0-cp314-cp314-win_amd64.whl`, vào staging ngoài checkout. Đối chiếu lại ngày 2026-12-04 xác nhận **7.281.830 byte** và SHA-256 thực `f7cbb7a64e7ec664775195e4f81923bc8a93d9451b963f844e59118f63147a7a`. PyPI ghi Trusted Publishing và `yanked=false`. [Metadata PyPI](https://pypi.org/pypi/pillow/13.0.0/json) · [URL wheel chính xác](https://files.pythonhosted.org/packages/50/e2/7ad17747517e4c813dca78257d6bb593466f8231baf1384bc98d92745edb/pillow-13.0.0-cp314-cp314-win_amd64.whl)
- **PASS cấu trúc.** 120 mục ZIP, 119 hash/kích thước RECORD và CRC khớp. Kiểm tra đường dẫn Windows, tên thiết bị, va chạm chữ hoa/thường, symlink/reparse flags, giới hạn kích thước và tệp khởi động tự động. METADATA khớp PyPI PEP 658, wheel tag đúng, không khai báo Python dependency mặc định. LICENSE gồm MIT-CMU upstream và notice native. [Artifact manifest](../security/artifact-manifest.json)
- **PASS kiểm kê tĩnh native.** Tám module `.pyd` PE32+ AMD64. Không có DLL rời. Bảng import tham chiếu Python 3.14, Windows và Microsoft C runtime. SBOM ghi codec nhúng như libjpeg-turbo 3.2.0, libwebp 1.6.0, libtiff 4.7.2, OpenJPEG 2.5.4, libavif 1.4.2 và zlib 2.3.3. Build recipe xác định zlib là zlib-ng. Lượt kiểm thử runner không cung cấp kiểm kê DLL đã nạp. [Recipe Windows](https://github.com/python-pillow/Pillow/blob/293218ad059d994baf1777d882911bed6a49704a/winbuild/build_prepare.py)
- **Advisory theo phạm vi.** Truy vấn PyPI và GitHub Advisory Database không thấy mục áp dụng cho pin Pillow 13.0.0. CVE-2026-75466 ở hàm đọc PNG của công cụ TurboJPEG. Recipe Windows liên kết `jpeg-static` và ứng dụng giải mã PNG bằng Pillow. CVE-2026-107080 ở encoder OpenJPEG. Bộ kiểm thử M5 chỉ dùng PNG, JPEG và WebP tổng hợp. Kết quả trùng tên zlib thuộc RubyGems. Audit toàn bộ codec nhúng và các nhánh nạp động vẫn **NOT VERIFIED**. [TurboJPEG](https://github.com/advisories/GHSA-8cx9-6hv6-67qj) · [OpenJPEG](https://github.com/advisories/GHSA-m2h8-hc63-r8ph) · [Ruby zlib](https://github.com/advisories/GHSA-g857-hhfv-j68w)
- **Provenance một phần.** Tag Pillow 13.0.0, attestation PyPI và chứng thư kèm theo liên kết publisher `python-pillow/Pillow`, `wheels.yml`, `release-pypi` và commit `293218ad059d994baf1777d882911bed6a49704a`. Subject khớp tên và SHA-256 của bytes đã tải. OpenSSL xác nhận chữ ký DSSE dưới khóa trong chứng thư kèm theo. Chuỗi tin cậy và Rekor inclusion **NOT VERIFIED**. [Attestation](https://pypi.org/integrity/pillow/13.0.0/pillow-13.0.0-cp314-cp314-win_amd64.whl/provenance)

### Cấu hình GitHub-hosted CPU

| Mục | Cấu hình cho một lượt chạy |
| --- | --- |
| Runner và quyền | Runner GitHub-hosted tiêu chuẩn `windows-2025` x64, một job `workflow_dispatch`, `timeout-minutes: 15`, `contents: read`. Checkout đúng commit M5 đã review. Chỉ dùng fixture tổng hợp và không cấp secret, dùng cache, upload artifact hay nâng quyền. |
| Python có sẵn | CPython **3.14.10 x64 có GIL** trong toolcache của image tham chiếu **20261129.346.1**. Ưu tiên `Python\3.14.10\x64\python.exe` dưới `RUNNER_TOOL_CACHE`. Khi chạy, kiểm tra `x64.complete`, phiên bản chính xác, ABI `win-amd64` và GIL, rồi ghi lại image thực tế. Dừng nếu cache hoặc ABI sai. Không dùng `setup-python` hoặc tải interpreter. [Ảnh runner tham chiếu](https://github.com/actions/runner-images/blob/6ae9baa5fd1cb2e305914f98e59af3e348f33148/images/windows/Windows2025-Readme.md) · [Toolset](https://github.com/actions/runner-images/blob/6ae9baa5fd1cb2e305914f98e59af3e348f33148/images/windows/toolsets/toolset-2025.json) |
| Action duy nhất | `actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803` (v6.1.0, Node 24, MIT), với `persist-credentials: false` và chính sách checkout an toàn mặc định. [Release](https://github.com/actions/checkout/releases/tag/v6.1.0) · [Manifest tại SHA đã khóa](https://github.com/actions/checkout/blob/d23441a48e516b6c34aea4fa41551a30e30af803/action.yml) |
| Chi phí và đăng ký workflow | GitHub cung cấp compute miễn phí cho standard hosted runner của repo Public. Workflow thủ công được đăng ký trên default branch `main`. Một lượt chạy được duyệt đã hoàn tất và job đã khôi phục khóa. [Runner](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) · [Chi phí](https://docs.github.com/en/actions/concepts/billing-and-usage) · [Kích hoạt thủ công](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow) |

**Phạm vi đã duyệt.** Chủ sở hữu duyệt một lượt thủ công trên GitHub-hosted CI với action đã khóa và đúng wheel đã xác minh. Workflow ghim URL PyPI, size và SHA-256, gọi trình cài offline từ staging với `--no-index --no-deps --require-hashes`, rồi chạy kiểm thử trên fixture tổng hợp. Phê duyệt này đã dùng cho run bên dưới.

**Kiểm thử trong job.** Parse mọi script PowerShell bằng parser có sẵn. Chạy `verify_download.ps1`, `setup.ps1`, `doctor.ps1`, `test.ps1` trong checkout thử có Unicode tiếng Việt và khoảng trắng. Kiểm tra venv mới, cài offline, import Pillow/Tcl, quyền ghi, lock Windows, no-clobber và dọn tệp. Thử từ chối junction hoặc symlink bằng fixture riêng và ghi ca thiếu quyền là SKIP. Kiểm tra đường dẫn startup của `start.ps1`/`start.bat`, gồm lỗi thiếu venv và GUI smoke hữu hạn nếu có display phù hợp. Xác nhận `security_check.ps1` từ chối Windows Server đúng hợp đồng. Giữ preflight Windows 11 ở cổng triển khai. Ghi mã thoát và PASS/FAIL/SKIP cho từng kiểm tra, không giữ ảnh hoặc tệp test trên GitHub.

### Kết quả lượt Windows CI đã duyệt

- GitHub ghi **SUCCESS** cho một job `windows-cpu` trên `windows-2025`, run `47246343237`, job `144750490778`, attempt `1`, event `workflow_dispatch`. Workflow head là `a1172e8f322e4f21b13015bf7093e1d82e3a978d`. Source checkout được kiểm thử là `24a9ea6ea0875343bdf1dd3879fef7f57d2b9813`. [Run](https://github.com/hoangbacay/local-fashion-ai/actions/runs/47246343237)
- **OWNER_SUPPLIED_CI_LOG_EVIDENCE**. Chủ sở hữu đọc log trực tiếp từ GitHub và cung cấp chi tiết bên dưới. Codex đã truy xuất trạng thái tổng hợp `success`, còn yêu cầu lấy log chi tiết từ host lưu log trước đó nhận HTTP 403. [Log job](https://github.com/hoangbacay/local-fashion-ai/actions/runs/47246343237/job/144750490778)

| Hạng mục trong log do chủ sở hữu cung cấp | Kết quả |
| --- | --- |
| Toolchain | **PASS** CPython 3.14.10 x64 có GIL, cài Pillow 13.0.0 và parse script PowerShell. |
| Đường dẫn và artifact | **PASS** đường dẫn Unicode có khoảng trắng, từ chối sai kích thước và SHA-256, từ chối NTFS reparse point và Windows file locking. |
| Setup và startup | **PASS** từ chối mở ứng dụng khi thiếu venv, bảo vệ venv có sẵn và từ chối Windows Server theo điều kiện preflight Windows 11 workstation. |
| Kiểm thử tự động | **78 PASS**, **0 FAIL**, **0 SKIP**. |
| GUI | **PASS** smoke test Tkinter hiển thị cửa sổ ứng dụng và preview tổng hợp trên runner. |

Trích log do chủ sở hữu cung cấp

```text
Ran 78 tests in 1.381s

OK

PASS: Tk mapped the Local Fashion AI window and synthetic preview.
```

- Đối chiếu Git giữa source được kiểm thử và checkpoint `6f3fda1` xác nhận diff chỉ gồm tài liệu và security manifest. Mã ứng dụng, script, test và lockfile giữ nguyên. **M5 đạt tiêu chí trong phạm vi Windows CI.** Windows 11 và GTX 1660 SUPER trên PC mục tiêu vẫn **NOT VERIFIED**. [Diff checkpoint](https://github.com/hoangbacay/local-fashion-ai/compare/24a9ea6...6f3fda1)
- Đã khôi phục `if: false` ngay sau khi GitHub tiếp nhận dispatch. Xác minh lại remote `main` tại commit khóa `7b988c5` trước khi tích hợp M5. Lượt chạy đã duyệt cung cấp đủ log, nên không cần dispatch lại. [Commit khóa](https://github.com/hoangbacay/local-fashion-ai/commit/7b988c5cd28f2227de87e32b990b47e0dc06833f)

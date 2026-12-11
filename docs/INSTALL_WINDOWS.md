# Kế hoạch triển khai an toàn trên Windows

**LOCAL DEPLOYMENT APPROVAL GATE.** Diffusers là engine chính cho ảnh tĩnh. Cloud CPU đã đạt M1B và RC kỹ thuật. Cấu hình đích là Windows 11 x64, GTX 1660 SUPER Turing, compute capability 7.5, VRAM 6 GiB và RAM từ 64 GiB. Windows/GPU đích chưa chạy. [Hồ sơ chuẩn bị M7](M7_PREPARATION.md) · [Danh mục artifact](../security/windows-m7.candidate.json)

Build Windows M7 vẫn HOLD. Trước khi chuẩn bị cài trên PC, cần xác minh runner, dựng và kiểm tra sáu wheel thay thế, rồi chạy tích hợp CPU khi đã có cách cung cấp artifact an toàn và chứng minh cách ly. Quyền chạy CI và phê duyệt thao tác trên PC là hai bước riêng. [Hồ sơ Security Gate](M7_WINDOWS_SOURCE_BUILD.md)

## Trình tự triển khai sau khi giải quyết Security Gate

1. **Duyệt preflight chỉ đọc trên PC.** Chủ sở hữu chọn thư mục dự án mới trên ổ NTFS cục bộ và phiên bản checkout đã duyệt. Dùng tài khoản thường để đọc Windows edition/build, cấu hình hiện hành của Defender/Firewall, dung lượng, RAM và GPU. Đọc `nvidia-smi` để ghi model, VRAM và driver đang có. Ghi phiên bản/hash/trust của CPython, Tcl/Tk, VC/UCRT và driver đang dùng. Đường dẫn tệp hoặc thư mục reparse, UNC, tiến trình elevated hoặc tình trạng bảo vệ UNKNOWN giữ cổng đóng.
2. **Chốt bản Windows đã vá.** Giải quyết các extension Rust và Pillow. Khóa nguồn/size/SHA-256/giấy phép/advisory cho mọi bản thay thế. Đối chiếu oneMKL và DLL thực tế của đúng wheel PyTorch, kiểm tra PE/delay-load trên host được phê duyệt và giữ model/config khớp pin. Dùng CPython đầy đủ đã được chấp nhận, ưu tiên profile tham chiếu 3.14.11 đã thẩm định tĩnh với Tcl/Tk. Nếu thiếu interpreter hoặc thành phần host đạt, ghi blocker để chủ sở hữu quyết định ngoài script dự án.
3. **Duyệt chuyển artifact và cài thử.** Chuẩn bị wheelhouse offline lưu ngoài checkout, model/config đúng SHA-256 và manifest nghiệm thu riêng. Chuyển đúng tập được duyệt vào staging có quyền ghi hạn chế, quét bằng Defender đang hoạt động và chạy kiểm tra hash lần cuối trước khi cài. Dùng venv mới theo version dưới thư mục dự án. Tạo requirements chỉ gồm pin tên/version và SHA-256 đã qua cổng, dùng `--no-index --no-deps --require-hashes --only-binary=:all:` với wheelhouse local đã kiểm tra. Khởi động phiên `-I -S` và cấu hình site riêng. Đối chiếu bản cài và đường nạp DLL trước khi chọn nó làm runtime hoạt động.
4. **Duyệt worker trên Windows.** Chạy smoke tổng hợp trên môi trường Windows được duyệt. App chỉ khởi động engine khi worker Windows thực sự qua kiểm tra ở bên dưới. Script Tkinter, backend, xử lý ảnh và mask giữ contract hiện tại. Dùng `scripts/windows/probe_job_object.py` để chuẩn bị kiểm thử timeout, hủy cây tiến trình và giới hạn bộ nhớ trên Windows. Chạy regression gồm tệp NTFS, original và no-clobber, kiểm soát đầu ra Safety Checker và tính chính xác mọi pixel ngoài mask.
5. **Duyệt inference GPU trên PC.** Dùng dữ liệu tổng hợp, đo profile 512 × 512 trước. Kiểm chứng driver, device capability, kiến trúc trong wheel và DLL được nạp thực tế. Chỉ bật profile GPU đã qua benchmark, Safety Checker cho ảnh sinh và composite đều bắt buộc. Chọn CPU bằng thao tác chủ động trên một profile Windows đã duyệt nếu GPU gặp OOM. [Thiết kế và benchmark](M7_PREPARATION.md)

Verifier staging chạy trên một thư mục chứa `wheels/`, `model/` và `diffusers/`. Khi khớp toàn bộ tập hiện hành, script in HOLD và trả mã 2. Hash sai hoặc tệp thiếu trả mã 1. Không dùng các lệnh cài đặt trong hồ sơ M5 cho candidate M7.

```text
<verified-python> -I -S -B scripts/windows/verify_m7_artifacts.py <local-staging>
```

Danh mục source riêng khóa đầu vào để thay sáu wheel đang HOLD. Xác minh source staging với `--sources`. Chỉ tạo requirements có hash cài đặt sau khi đủ bằng chứng cho sáu binary mới và mọi thành phần host. Lưu catalog nghiệm thu theo version, hash, đường dẫn prefix và source commit để so khi rollback. [Kế hoạch build Windows](M7_WINDOWS_SOURCE_BUILD.md)

## Worker và egress trên Windows

Dự kiến dùng Job Object với kill-on-close, giới hạn committed memory theo tiến trình và theo job. Tạo worker ở trạng thái suspended, gắn đúng Job Object trước khi resume, giữ handle ở controller và bật deadline độc lập. Không cho worker breakaway hoặc thừa hưởng handle/credential. Đặt cache và thư mục job private dưới cây dự án. Cấu hình env offline, chỉ sử dụng file local đã ghim, yêu cầu verdict của Safety Checker cả trước và sau ghép ảnh.

Job Object quản lý tiến trình và tài nguyên. Chính sách mạng cần một boundary riêng của Windows đã được phê duyệt. Dùng cấu hình Windows Sandbox mặc định không nối mạng và không vGPU cho thử nghiệm CPU của boundary này. File template không tự chạy lệnh và không có thư mục chia sẻ. Nếu đã được duyệt dùng Sandbox, chỉ thêm mapping đọc vào bản sao cấu hình để đưa fixture tổng hợp và probe vào guest. Hồ sơ GPU yêu cầu boundary đã được cấp riêng trên host, ví dụ AppContainer được chuẩn bị sẵn với quyền dự án tối thiểu, không cấp network capabilities và đã chứng minh CUDA hoạt động, hoặc host đã cô lập egress từ trước. Từ chối khởi động khi không chứng minh được boundary thực tế. Không áp dụng seccomp hay watchdog GNU cho Windows. [Job Objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects) · [Windows Sandbox](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file)

Dùng canary nội bộ đã được duyệt. Chứng minh control có thể kết nối tới cùng canary ngay trước và sau phép thử. Xác nhận worker và tiến trình con bị từ chối egress IPv4/IPv6 trong boundary, ghi trạng thái và bằng chứng mà không đưa credential vào probe. Smoke phải xác nhận timeout/cancel dừng cả cây, allocation vượt hạn mức bị từ chối, và thư mục job không tồn tại sau khi dọn. Nếu môi trường đích không cho tạo hoặc gắn Job Object, giữ trạng thái BLOCKED.

## Rollback và gỡ bỏ

Trước cài thử, ghi version đang hoạt động và tạo prefix M7 ở đường dẫn mới. Giữ ảnh gốc, ảnh xuất, file của người dùng và runtime cũ ngoài thư mục prefix thử. Nếu lỗi, dừng job, xác nhận cây tiến trình đã thoát, ngừng chọn prefix mới và chuyển lại đúng prefix trước đó nếu vẫn qua Security Gate. Giữ log đã lược thông tin riêng tư ở phạm vi dự án để chẩn đoán. Chỉ đổi tên hoặc gỡ các thư mục runtime/cache/dev do dự án tạo sau khi đối chiếu đường dẫn tuyệt đối, loại reparse point và xác nhận không có dữ liệu người dùng. Khi chưa có bản trước đạt, giữ app ở trạng thái không chạy inference. Không sửa Registry, driver, Defender, SmartScreen, Firewall, startup task hoặc service.

Trước khi kích hoạt lại prefix cũ, đối chiếu source commit, hash manifest, phiên bản Python, hash của wheel và model với hồ sơ nghiệm thu của prefix đó. Chạy lại smoke offline với mannequin và kiểm tra verdict, timeout, hủy và dọn job. Nếu một kiểm tra không đạt, giữ trạng thái HOLD và ghi kết quả cạnh manifest triển khai. Hồ sơ M7 hiện chưa có prefix Windows đạt điều kiện chuyển đổi. [Manifest triển khai offline](../security/windows-m7.offline-deployment.json)

ComfyUI tiếp tục là phương án dự phòng với cổng artifact riêng. [Hồ sơ ComfyUI](COMFYUI_CONTRACT.md)

## M5 · Hồ sơ kiểm thử desktop trước M7

Các lệnh trong phần lịch sử này thuộc hồ sơ kiểm thử M5. Danh mục M7 và cổng triển khai nằm ở đầu trang. Các script M5 trong `scripts/windows/` đã được kiểm thử trên Windows Server 2025 GitHub-hosted. Kết quả runner và phạm vi nghiệm thu nằm ở cuối trang. Windows 11 và GTX 1660 SUPER trên PC mục tiêu vẫn **NOT VERIFIED**. Cổng duyệt cài và chạy trên PC áp dụng riêng.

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

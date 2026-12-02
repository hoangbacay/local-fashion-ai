# Kế hoạch triển khai an toàn trên Windows

Tài liệu S0 dùng để chuẩn bị cho M7. Bắt đầu sau khi M6 đạt tiêu chí và chủ sở hữu duyệt. Xác minh mục tiêu Windows 11, GTX 1660 SUPER 6 GB và RAM từ 64 GB bằng PC thực tế ở M7.

1. Làm preflight chỉ đọc khi được cấp quyền. Kiểm tra phiên bản/edition Windows, Defender Real-time Protection và chữ ký, Firewall, GPU/VRAM/driver, Python, Git, dung lượng đĩa và phạm vi thư mục. Dùng công cụ sẵn có như `Get-MpComputerStatus`, `Get-NetFirewallProfile`, `nvidia-smi`, `python --version` và `git --version`. Nếu cơ chế bảo vệ quan trọng bị tắt hoặc chưa xác minh được, dừng ở BLOCKED.
2. Trình duyệt danh sách tải gồm commit/tag, publisher, version, URL, size, SHA-256, chữ ký nếu có, license, phụ thuộc, đích cài, quyền, rủi ro và cách xác minh theo [kế hoạch artifact](security/ARTIFACT_VERIFICATION.md).
3. Sau duyệt tải, lưu vào staging đã duyệt. Kiểm tra nguồn, hash/chữ ký, archive paths, nội dung script, CVE, quyền yêu cầu và quét bằng Defender. Staging chỉ là thư mục chuẩn bị. Có thể kiểm tra cô lập trong VM hoặc Windows Sandbox khi phù hợp, không dựa vào hỗ trợ CUDA tại đó.
4. Xin duyệt riêng trước khi cài/chạy và trước khi chạy GPU test trên host. Dùng tài khoản thường, venv, artifact xác minh và loopback, không chỉnh bảo mật Windows hay driver. Sau khi chạy smoke test GPU, đo hiệu năng thực tế, kiểm thử offline và privacy trước khi nghiệm thu.

## M5 · Chuẩn bị offline

Các script trong `scripts/windows/` mới được rà soát trên cloud. PowerShell, Windows 11, Tcl/Tk Windows và GUI **NOT VERIFIED**. Tài liệu này ghi trình tự cho lần kiểm thử được duyệt, chưa cấp quyền cài hay chạy trên PC.

1. `security_check.ps1` đọc trạng thái bảo mật bằng quyền thường. Kết quả UNKNOWN hoặc FAIL cần được xử lý theo quy trình phê duyệt hiện có. Script không sửa thiết lập Windows.
2. `doctor.ps1 -PythonPath <python.exe>` kiểm tra bản CPython 3.14 x64 có GIL, Tkinter/Tcl và metadata Pillow nếu đã có. Xác nhận riêng bản phân phối Python, Tcl/Tk thực tế và nguồn artifact. [Ma trận Python](PYTHON_COMPATIBILITY.md) · [Tcl/Tk](DESKTOP_DEPENDENCIES.md)
3. Sau duyệt tải, kiểm tra đúng wheel bằng `verify_download.ps1 -WheelPath <wheel>`. Sau duyệt cài/chạy, dùng `setup.ps1 -PythonExe <python.exe> -WheelPath <wheel>` trong checkout local đã duyệt. Setup yêu cầu venv đích mới và package offline đã khóa, không truy cập registry hay tìm package khác.
4. `test.ps1` chạy unit/imaging, gồm fixture Unicode, đường dẫn có khoảng trắng và phép thử tệp khóa bằng Windows API. `start.ps1` hoặc `start.bat` chạy desktop từ venv dự án. Bắt đầu bằng tài khoản thường và fixture tổng hợp. Nếu PowerShell chặn script, dừng và kiểm tra chính sách hiện hành. Không thay Execution Policy.
5. Kiểm thử trên NTFS local. Xác nhận từ chối tệp reparse, quyền ghi, không clobber, dọn staging và đóng UI. Đường dẫn trong test Linux không chứng minh semantics NTFS.

### Artifact ứng viên Windows

Ứng viên duy nhất cho M5 là wheel `pillow-13.0.0-cp314-cp314-win_amd64.whl` của `python-pillow/Pillow`, giấy phép MIT-CMU, **7.281.830 byte**, SHA-256 kỳ vọng `f7cbb7a64e7ec664775195e4f81923bc8a93d9451b963f844e59118f63147a7a`. Release JSON của PyPI còn ghi `yanked=false` ngày 2026-12-02. PyPI công bố attestation với publisher `python-pillow/Pillow`, workflow `wheels.yml`, môi trường `release-pypi` và subject trùng tên/hash. Chữ ký và chuỗi tin cậy, bytes của wheel, thư viện native đi kèm và runtime Windows vẫn **NOT VERIFIED**. [Metadata PyPI](https://pypi.org/pypi/pillow/13.0.0/json) · [URL wheel chính xác](https://files.pythonhosted.org/packages/50/e2/7ad17747517e4c813dca78257d6bb593466f8231baf1384bc98d92745edb/pillow-13.0.0-cp314-cp314-win_amd64.whl) · [Attestation](https://pypi.org/integrity/pillow/13.0.0/pillow-13.0.0-cp314-cp314-win_amd64.whl/provenance)

### Kế hoạch GitHub-hosted CPU

| Mục | Cấu hình cho một lượt chạy |
| --- | --- |
| Runner và quyền | Runner GitHub-hosted tiêu chuẩn `windows-2025` x64, một job `workflow_dispatch`, `timeout-minutes: 15`, `contents: read`. Checkout đúng commit M5 đã review. Chỉ dùng fixture tổng hợp và không cấp secret, dùng cache, upload artifact hay nâng quyền. |
| Python có sẵn | CPython **3.14.10 x64 có GIL** trong toolcache của image tham chiếu **20261129.346.1**. Ưu tiên `Python\3.14.10\x64\python.exe` dưới `RUNNER_TOOL_CACHE`. Khi chạy, kiểm tra `x64.complete`, phiên bản chính xác, ABI `win-amd64` và GIL, rồi ghi lại image thực tế. Dừng nếu cache hoặc ABI sai. Không dùng `setup-python` hoặc tải interpreter. [Ảnh runner tham chiếu](https://github.com/actions/runner-images/blob/6ae9baa5fd1cb2e305914f98e59af3e348f33148/images/windows/Windows2025-Readme.md) · [Toolset](https://github.com/actions/runner-images/blob/6ae9baa5fd1cb2e305914f98e59af3e348f33148/images/windows/toolsets/toolset-2025.json) |
| Action duy nhất | `actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803` (v6.1.0, Node 24, MIT), với `persist-credentials: false` và chính sách checkout an toàn mặc định. [Release](https://github.com/actions/checkout/releases/tag/v6.1.0) · [Manifest tại SHA đã khóa](https://github.com/actions/checkout/blob/d23441a48e516b6c34aea4fa41551a30e30af803/action.yml) |
| Chi phí và đăng ký workflow | GitHub cung cấp compute miễn phí cho standard hosted runner của repo Public. Repo xác nhận Public, default branch `main` và chưa có workflow. Kiểm tra Actions enablement và quota trước khi dispatch. GitHub yêu cầu workflow thủ công có mặt trên default branch, nên sau khi qua cổng artifact cần một checkpoint chỉ chứa cấu hình CI đã review trên `main`. Nội dung M5 giữ ở commit riêng cho đến khi có kết quả. [Runner](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) · [Chi phí](https://docs.github.com/en/actions/concepts/billing-and-usage) · [Kích hoạt thủ công](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow) |

**Cổng tiếp theo.** Xin duyệt tải đúng một wheel trên vào staging Codex Cloud để kiểm tra tĩnh. Đối chiếu bytes, metadata, provenance và advisory native trong phạm vi công cụ sẵn có. Sau review, xin duyệt riêng cho checkout action đã khóa và cho runner lấy đúng wheel đó, kiểm tra lại hash rồi cài/chạy offline từ staging. Không kích hoạt job trước khi cả hai cổng đạt.

**Kiểm thử trong job.** Parse mọi script PowerShell bằng parser có sẵn. Chạy `verify_download.ps1`, `setup.ps1`, `doctor.ps1`, `test.ps1` trong checkout thử có Unicode tiếng Việt và khoảng trắng. Kiểm tra venv mới, cài offline, import Pillow/Tcl, quyền ghi, lock Windows, no-clobber và dọn tệp. Thử từ chối junction hoặc symlink bằng fixture riêng và ghi ca thiếu quyền là SKIP. Kiểm tra đường dẫn startup của `start.ps1`/`start.bat`, gồm lỗi thiếu venv và GUI smoke hữu hạn nếu có display phù hợp. Xác nhận `security_check.ps1` từ chối Windows Server đúng hợp đồng. Giữ preflight Windows 11 ở cổng triển khai. Ghi mã thoát và PASS/FAIL/SKIP cho từng kiểm tra, không giữ ảnh hoặc tệp test trên GitHub.

Windows Server 2025 xác minh được hành vi của **runner**. Windows 11 mục tiêu và GTX 1660 SUPER vẫn **NOT VERIFIED**. GUI rendering chỉ đạt nếu quan sát được cửa sổ từ smoke test thật. Windows CI hiện **NOT RUN**.

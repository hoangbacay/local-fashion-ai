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

PyPI Release JSON và Simple thống nhất một wheel chưa yanked, `pillow-13.0.0-cp314-cp314-win_amd64.whl`, **7.281.830 byte**, SHA-256 kỳ vọng `f7cbb7a64e7ec664775195e4f81923bc8a93d9451b963f844e59118f63147a7a`. Đây là metadata cho CPython 3.14 x64 có GIL. Byte thật, SBOM native và hành vi runtime Windows chưa đối chiếu. Chưa chọn installer Python cụ thể. [PyPI](https://pypi.org/project/pillow/13.0.0/#files)

### Kế hoạch GitHub-hosted CPU

Nếu được duyệt, dùng một lượt thủ công trên runner chuẩn `windows-2025` x64 tại commit đã review, với quyền `contents: read`, timeout ngắn, fixture tổng hợp và không secret, cache hoặc upload artifact. Khóa SHA của action và chốt nguồn Python/Pillow trước khi triển khai workflow. Runner là Windows Server 2025, mức quyền và UAC của image khác máy Windows 11 mục tiêu. Có thể kiểm tra parser PowerShell, path, Unicode, locking và regression. GUI tương tác, Defender trên PC, GTX 1660 SUPER và inference không thuộc kết quả runner này.

GitHub công bố compute của standard hosted runner cho repo Public miễn phí; larger runner và lưu trữ có chính sách phí riêng. Giới hạn repo Free công bố tối đa 20 job chuẩn đồng thời, 6 giờ mỗi job. Quota đang dùng và Actions enablement của tài khoản/repo chưa xác minh. Chưa tạo workflow hoặc kích hoạt job. [Billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions) · [Giới hạn Actions](https://docs.github.com/en/actions/reference/limits) · [Runner images](https://github.com/actions/runner-images#available-images)

# Kế hoạch triển khai an toàn trên Windows

Tài liệu S0 dùng để chuẩn bị cho M7. Bắt đầu sau khi M6 đạt tiêu chí và chủ sở hữu duyệt. Xác minh mục tiêu Windows 11, GTX 1660 SUPER 6 GB và RAM từ 64 GB bằng PC thực tế ở M7.

1. Làm preflight chỉ đọc khi được cấp quyền. Kiểm tra phiên bản/edition Windows, Defender Real-time Protection và chữ ký, Firewall, GPU/VRAM/driver, Python, Git, dung lượng đĩa và phạm vi thư mục. Dùng công cụ sẵn có như `Get-MpComputerStatus`, `Get-NetFirewallProfile`, `nvidia-smi`, `python --version` và `git --version`. Nếu cơ chế bảo vệ quan trọng bị tắt hoặc chưa xác minh được, dừng ở BLOCKED.
2. Trình duyệt danh sách tải gồm commit/tag, publisher, version, URL, size, SHA-256, chữ ký nếu có, license, phụ thuộc, đích cài, quyền, rủi ro và cách xác minh theo [kế hoạch artifact](security/ARTIFACT_VERIFICATION.md).
3. Sau duyệt tải, lưu vào staging đã duyệt. Kiểm tra nguồn, hash/chữ ký, archive paths, nội dung script, CVE, quyền yêu cầu và quét bằng Defender. Staging chỉ là thư mục chuẩn bị. Có thể kiểm tra cô lập trong VM hoặc Windows Sandbox khi phù hợp, không dựa vào hỗ trợ CUDA tại đó.
4. Xin duyệt riêng trước khi cài/chạy và trước khi chạy GPU test trên host. Dùng tài khoản thường, venv, artifact xác minh và loopback, không chỉnh bảo mật Windows hay driver. Sau khi chạy smoke test GPU, đo hiệu năng thực tế, kiểm thử offline và privacy trước khi nghiệm thu.

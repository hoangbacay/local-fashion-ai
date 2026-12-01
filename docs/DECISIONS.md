# Quyết định dự án

| Quyết định | Trạng thái và cơ sở |
| --- | --- |
| Cloud-first, local-first | Đã xác định. S0–M6 làm trên cloud, M7 mới xác minh trực tiếp Windows/GPU khi được duyệt. |
| MVP text-based inpainting | Đã xác định. Một adapter ComfyUI dùng native nodes. Mock chỉ dùng trong test. |
| CPython 3.12 cho Foundation cloud | Dùng 3.12.14 có sẵn để kiểm thử mã nguồn trên Linux với dữ liệu tổng hợp. Ứng dụng dùng thư viện chuẩn ở M0. Bản CPython cho Windows và môi trường Python riêng của ComfyUI vẫn chờ thẩm định theo [ma trận tương thích](PYTHON_COMPATIBILITY.md). |
| Cấu hình, logging và contract ở M0 | Địa chỉ engine mặc định là loopback cố định, chỉ cấu hình port và log level qua biến môi trường. Console ghi sự kiện cố định. Engine interface độc lập transport. Mock nằm trong unit tests. |
| Pytest và Ruff | Toolchain chỉ dành cho phát triển. M0 đã chạy kiểm thử bằng unittest sẵn có. Việc tải, cài và chạy phiên bản đã khóa chờ phê duyệt theo [thẩm định dependency](security/DEPENDENCY_AUDIT.md). |
| SD 1.5 Inpainting safetensors | Ứng viên kiến trúc, chưa chọn artifact. Chặn tích hợp model nếu chưa xác minh nguồn, hash, giấy phép và tương thích. |
| Localhost và offline | Mặc định bắt buộc. Kiểm thử listener, telemetry và outbound thực tế trước khi công bố offline. |
| Giấy phép mã nguồn MIT | Đề xuất. Chờ xác nhận trước khi thêm LICENSE và thẩm định riêng điều kiện model/phụ thuộc. |
| Đồ bơi MVP | Giới hạn ở mannequin và người trưởng thành hư cấu. Chưa có cơ chế đủ tin cậy thì giữ preset liên quan vô hiệu hóa. |
| Thiết lập cloud cho S0 | Dùng checkout và tool có sẵn. S0 chỉ gồm kiểm tra và tài liệu, chưa cần script triển khai hoặc dịch vụ. |

# Quyết định dự án

| Quyết định | Trạng thái và cơ sở |
| --- | --- |
| Cloud-first, local-first | Đã xác định. S0–M6 làm trên cloud, M7 mới xác minh trực tiếp Windows/GPU khi được duyệt. |
| MVP text-based inpainting | Đã xác định. Một adapter ComfyUI dùng native nodes. Mock chỉ dùng trong test. |
| Python 3.11 | Ưu tiên, chưa khóa. Cloud S0 có 3.12.14. M0 phải xác minh interpreter và wheel tương thích Linux/Windows trước khi chốt. |
| SD 1.5 Inpainting safetensors | Ứng viên kiến trúc, chưa chọn artifact. Chặn tích hợp model nếu chưa xác minh nguồn, hash, giấy phép và tương thích. |
| Localhost và offline | Mặc định bắt buộc. Kiểm thử listener, telemetry và outbound thực tế trước khi công bố offline. |
| Giấy phép mã nguồn MIT | Đề xuất. Chờ xác nhận trước khi thêm LICENSE và thẩm định riêng điều kiện model/phụ thuộc. |
| Đồ bơi MVP | Giới hạn ở mannequin và người trưởng thành hư cấu. Chưa có cơ chế đủ tin cậy thì giữ preset liên quan vô hiệu hóa. |
| Thiết lập cloud cho S0 | Dùng checkout và tool có sẵn. S0 chỉ gồm kiểm tra và tài liệu, chưa cần script triển khai hoặc dịch vụ. |

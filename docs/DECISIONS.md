# Quyết định dự án

| Quyết định | Trạng thái và cơ sở |
| --- | --- |
| Cloud-first, local-first | Đã xác định. S0–M6 làm trên cloud, M7 mới xác minh trực tiếp Windows/GPU khi được duyệt. |
| MVP text-based inpainting | Đã xác định. Một adapter ComfyUI dùng native nodes. Mock chỉ dùng trong test. |
| CPython 3.12 cho Foundation cloud | Dùng 3.12.14 có sẵn để kiểm thử mã nguồn trên Linux với dữ liệu tổng hợp. M0 dùng thư viện chuẩn. |
| CPython 3.14 x64 bản có GIL cho ứng dụng Windows | Ưu tiên tạm thời vì lịch cập nhật binary chính thức và metadata Windows của Gradio, Pillow và các wheel native chính. Chốt sau khi khóa dependency và kiểm thử trên Windows. Môi trường Python của ComfyUI theo revision engine đã thẩm định. [Bằng chứng tương thích](PYTHON_COMPATIBILITY.md) |
| Cấu hình, logging và contract ở M0 | Địa chỉ engine mặc định là loopback cố định, chỉ cấu hình port và log level qua biến môi trường. Console ghi sự kiện cố định. Engine interface độc lập transport. Mock nằm trong unit tests. |
| Kiểm thử và lint M0 | `unittest` đáp ứng suite hiện tại, kể cả mock và các ca tham số dùng `subTest`. Hoãn Pytest đến khi fixture, parametrization hoặc báo lỗi của nó đem lại lợi ích rõ. Đề xuất Ruff để phát hiện lỗi tĩnh như tên chưa định nghĩa, import thừa và sai thứ tự import. Lock chỉ chứa wheel Ruff Linux đã đối chiếu metadata, chờ duyệt tải trước. [Thẩm định dependency](security/DEPENDENCY_AUDIT.md) |
| SD 1.5 Inpainting safetensors | Ứng viên kiến trúc, chưa chọn artifact. Chặn tích hợp model nếu chưa xác minh nguồn, hash, giấy phép và tương thích. |
| Localhost và offline | Mặc định bắt buộc. Kiểm thử listener, telemetry và outbound thực tế trước khi công bố offline. |
| Giấy phép mã nguồn MIT | Đề xuất. Chờ xác nhận trước khi thêm LICENSE và thẩm định riêng điều kiện model/phụ thuộc. |
| Đồ bơi MVP | Giới hạn ở mannequin và người trưởng thành hư cấu. Chưa có cơ chế đủ tin cậy thì giữ preset liên quan vô hiệu hóa. |
| Thiết lập cloud cho S0 | Dùng checkout và tool có sẵn. S0 chỉ gồm kiểm tra và tài liệu, chưa cần script triển khai hoặc dịch vụ. |

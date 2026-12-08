# Quyết định dự án

| Quyết định | Trạng thái và cơ sở |
| --- | --- |
| Cloud-first, local-first | Đã xác định. S0–M6 làm trên cloud, M7 mới xác minh trực tiếp Windows/GPU khi được duyệt. |
| GitHub Public và tự động hóa V3.2 | Chủ sở hữu chấp thuận giữ Public. Tự động commit, push và tích hợp có điều kiện sau test, rà soát bảo mật/diff và theo quy tắc nhánh. Kiểm chứng remote main trước khi bắt đầu mốc kế tiếp. Quyền này không thay đổi các cổng duyệt artifact, chi phí, PC và phát hành. |
| Tự chủ Cloud V4.0 | Chủ sở hữu cho phép tự tải, xác minh, cài và chạy trên Codex Cloud khi qua cổng tự động. Đổi engine cần chứng minh an toàn, model, safety checker và khả năng dùng contract hiện có. Main nhận checkpoint chính sách tại `51aa1fd`. Các quyền nền tảng, chi phí ngoài phạm vi, PC và stable release có cổng riêng. [Security Policy](security/SECURITY_POLICY.md) |
| Checkpoint V3.3 | Tích hợp M1A khi contract, kiểm thử và rà soát bảo mật đạt. M1B giữ cổng model, workflow và runtime. M2 độc lập chỉ bắt đầu sau khi xác minh M1A trên remote main. SD 1.5 Base chỉ là phương án dự phòng chưa duyệt. |
| MVP text-based inpainting | Đã xác định. Một adapter ComfyUI dùng native nodes. Mock chỉ dùng trong test. |
| Engine M1B ngày 2026-12-08 | Diffusers là engine đã nghiệm thu trên Cloud CPU cho MVP ảnh tĩnh. Chọn PyTorch CPU generic dùng OpenBLAS và ComfyUI giữ làm phương án dự phòng. [Hồ sơ runtime](M1B_PYTORCH_REMEDIATION.md) |
| Engine M1B ngày 2026-12-07 | Chủ sở hữu chọn ComfyUI làm engine chính và giữ Diffusers ở mức phương án dự phòng. Mở đánh giá PyAV khi có release chính thức hoặc bằng chứng bản vá mới. Xác minh tĩnh model có cổng riêng và có thể thực hiện khi tuyến tải được duyệt. [So sánh engine](M1B_ENGINE_FEASIBILITY.md) · [Hồ sơ model](MODEL_VERIFICATION.md) |
| Contract M1 | Pin source ComfyUI v0.47.0 cho adapter HTTP loopback. Graph cố định với hai PNG tạm và mask đỏ. Chỉ gửi checkpoint safetensors do operator duyệt. Workflow DRAFT và chưa có artifact model xác minh. [Contract](COMFYUI_CONTRACT.md) · [Model](MODEL_VERIFICATION.md) |
| UI MVP dùng Tkinter/ttk | Pillow M2 được tái sử dụng, không thêm wheel Python. Tcl/Tk là runtime native cần thẩm định riêng. Gradio giữ làm phương án mở rộng. [So sánh dependency](DESKTOP_DEPENDENCIES.md) |
| CPython 3.12 cho Foundation cloud | Dùng 3.12.14 có sẵn để kiểm thử mã nguồn trên Linux với dữ liệu tổng hợp. M0 dùng thư viện chuẩn. |
| CPython 3.14 x64 bản có GIL cho ứng dụng Windows | Ưu tiên tạm thời vì lịch cập nhật binary chính thức và metadata Windows của Pillow và Tcl/Tk của bản phân phối đã chọn. Chốt sau khi khóa dependency và kiểm thử trên Windows. Môi trường Python của ComfyUI theo revision engine đã thẩm định. [Bằng chứng tương thích](PYTHON_COMPATIBILITY.md) |
| Cấu hình, logging và contract ở M0 | Địa chỉ engine mặc định là loopback cố định, chỉ cấu hình port và log level qua biến môi trường. Console ghi sự kiện cố định. Engine interface độc lập transport. Mock nằm trong unit tests. |
| Kiểm thử và lint M0 | `unittest` đáp ứng suite hiện tại, kể cả mock và các ca tham số dùng `subTest`. Hoãn Pytest đến khi fixture hoặc parametrization đem lại lợi ích rõ. Lock chỉ chứa Ruff Linux cho lint. Ruff đã được phê duyệt, cài offline trong venv dev và chạy đạt trên Codex Cloud. [Thẩm định dependency](security/DEPENDENCY_AUDIT.md) |
| SD 1.5 Inpainting safetensors | Ứng viên kiến trúc, chưa chọn artifact. Chặn tích hợp model nếu chưa xác minh nguồn, hash, giấy phép và tương thích. |
| Localhost và offline | Mặc định bắt buộc. Kiểm thử listener, telemetry và outbound thực tế trước khi công bố offline. |
| Giấy phép mã nguồn MIT | Đề xuất. Chờ xác nhận trước khi thêm LICENSE và thẩm định riêng điều kiện model/phụ thuộc. |
| Đồ bơi MVP | Giới hạn ở mannequin và người trưởng thành hư cấu. Chưa có cơ chế đủ tin cậy thì giữ preset liên quan vô hiệu hóa. |
| Thiết lập cloud cho S0 | Dùng checkout và tool có sẵn. S0 chỉ gồm kiểm tra và tài liệu, chưa cần script triển khai hoặc dịch vụ. |

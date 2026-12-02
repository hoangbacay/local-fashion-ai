# Changelog

## V0.4.0 — M3 cloud implementation

- Chọn Tkinter/ttk cho MVP. Thêm giao diện desktop tối, song ngữ, preview, mask canvas, tùy chọn, worker theo job và export PNG không ghi đè. GUI và inference thật chưa xác minh.

## V0.2.0 — đang phát triển

- Tách M1A và M1B theo V3.3. Giữ workflow DRAFT ngoài đường chạy production và ghi hồ sơ model dự phòng.
- Thêm adapter REST loopback dùng thư viện chuẩn và graph native cố định cho ComfyUI v0.47.0.
- Thêm mock HTTP tests cho health, upload, kết quả, timeout và hủy theo ID. Workflow còn DRAFT, checkpoint và inference thật chờ xác minh.

## V0.1.0 — đang phát triển

- Ghi quy trình V3.2 cho repository Public, tự động hóa GitHub có điều kiện và cổng chuyển milestone sau khi xác minh remote main.
- Tạo cấu trúc package, cấu hình loopback và lệnh kiểm tra cấu hình bằng thư viện chuẩn.
- Thêm logging console với sự kiện cố định và engine interface độc lập transport.
- Thêm unit tests chạy được bằng unittest và mock engine chỉ dùng trong kiểm thử.
- Ghi đánh giá tương thích Python và danh mục wheel phát triển kèm hash kỳ vọng. Việc tải, cài và thực thi đang chờ duyệt.
- Giữ `unittest` cho M0 và thu hẹp lock phát triển còn Ruff Linux x86_64. Hoãn Pytest và các phụ thuộc của nó đến khi có nhu cầu cụ thể.
- Xác minh wheel Ruff 0.17.6, cài offline vào venv dev và đối chiếu binary đã cài trước khi chạy. Lint, 15 unittest và hai smoke test cấu hình đạt trên Codex Cloud.

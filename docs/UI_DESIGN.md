# M3 · Giao diện local

M3 có logic biểu mẫu và trạng thái độc lập với framework. Chưa chạy giao diện hoặc Gradio. M1B vẫn chặn gửi job production.

## Bố cục

- Một cột ảnh nguồn và mask, một cột kết quả và so sánh trên desktop. Trên điện thoại, xếp theo thứ tự ảnh nguồn, mask, tùy chọn, trạng thái, kết quả.
- Tiếng Việt mặc định, tiếng Anh tùy chọn. Nền tối có độ tương phản cho keyboard focus và thông báo. Chỉ hiển thị tác vụ hợp lệ cho trạng thái job hiện tại.
- Chọn preset, màu và seed. Seed nhập dưới dạng chuỗi thập phân để giữ chính xác miền 64 bit. UI chuyển key ổn định thành kiểu backend.
- Trạng thái đến từ backend. Khóa tạo và tải kết quả khi xác minh engine/workflow/model còn chờ. Tải chỉ khả dụng với kết quả PNG đã kiểm tra. Trạng thái cũ không được hiển thị thành inference mới.

## Điều kiện tích hợp Gradio

- Bind `127.0.0.1`, `share=False`, tắt analytics, không công bố API tạo job ra mạng. Kiểm tra listener, cấu hình hiệu lực và chế độ offline trước khi mở UI.
- Chỉ nhận upload local giới hạn 16 MiB mỗi tệp. Không nhận URL hoặc đường dẫn tùy ý. Dùng staging riêng với giới hạn kích thước và dọn sau tác vụ. Backend tiếp tục xác minh format, giới hạn decode và PNG đầu ra.
- Kết quả tải chỉ lấy từ job sở hữu và xuất bằng tên cố định. Nguồn, mask, kết quả và prompt không được đưa vào log hoặc tài nguyên truy cập tự do.
- Tiếp tục dùng unittest và Ruff cho dev; Gradio là dependency runtime có nhóm phê duyệt riêng. Dùng mock chỉ trong test.

Đối chiếu source `gradio@6.32.0`: pin `server_name="127.0.0.1"`, `share=False`, `strict_cors=True`, `max_file_size=16*1024*1024`, tắt analytics, monitoring, SSR, MCP và run history. Event dùng `api_visibility="private"`; local callback vẫn tồn tại. Làm sạch `GRADIO_ALLOWED_PATHS`, đặt `GRADIO_TEMP_DIR` riêng trước import và chặn telemetry Hub. Chế độ file binary không tự thực thi đuôi tệp nên giữ guard theo bytes của backend. Đây là cấu hình dự kiến, chưa xác minh listener hoặc egress runtime. [Source Gradio](https://github.com/gradio-app/gradio/tree/gradio%406.32.0)

Route tệp của Gradio có đường xử lý URL. Trước khi nghiệm thu UI, phải kiểm tra từ chối URL ngoài, giới hạn truy cập file/staging và xác minh chính sách egress ở mức tiến trình. Bind loopback, tắt share và ẩn event không đủ để suy ra outbound đã bị chặn. [Routes Gradio](https://github.com/gradio-app/gradio/blob/gradio%406.32.0/gradio/routes.py)

Dùng `File(type="binary")` cho upload và chuyển bytes qua bộ giải mã M2. Tránh preview tự giải mã trong `Image` và `ImageEditor` trước kiểm tra đầu vào. Giới hạn mỗi tệp của Gradio cần đi cùng quota tổng và số tệp của ứng dụng. Không dùng `gr.load()`, font/theme từ xa hoặc dữ liệu ví dụ trực tuyến.

# M3 · Giao diện desktop local

Tkinter/ttk là giao diện MVP. Pillow đã duyệt dùng để kiểm tra và tạo PNG preview. Giao diện không mở HTTP listener. Hồ sơ [Gradio](UI_DEPENDENCIES.md) giữ làm lịch sử. [Đánh giá dependency desktop](DESKTOP_DEPENDENCIES.md)

- Một cột tùy chọn và hai vùng ảnh nguồn, kết quả. Dark Mode, tiếng Việt mặc định, tiếng Anh tùy chọn. Mask Canvas có cỡ cọ, lớp phủ và chế độ xem riêng.
- Model, workflow và engine chưa xác minh thì nút tạo/hủy/tải vẫn khóa. Trạng thái GPU là chưa xác minh. Job và kết quả thật chỉ xuất hiện qua backend đã thẩm định.
- Mỗi lần chỉ có một worker. Tk cập nhật widget trên main thread. Polling có hạn giờ và quản lý theo ID đã sở hữu. Đóng cửa sổ có thời gian chờ hữu hạn. Nếu engine chưa xác nhận cleanup thì UI báo giới hạn, không coi đóng cửa sổ là hủy job.
- Chỉ nhận ảnh local, giới hạn bytes và dùng guard format của M2. Phác mask có giới hạn tổng điểm và ánh xạ về ảnh nguồn. Export PNG dùng công bố nguyên tử, không ghi đè. Filesystem cần hỗ trợ hardlink. Xóa trong phiên không chạm tệp đã xuất.
- GUI runtime **NOT VERIFIED**. Kiểm thử Windows sau khi được duyệt: mở cửa sổ, đổi ngôn ngữ, focus bàn phím, chọn ảnh tổng hợp, vẽ mask trước/sau resize, thử export không ghi đè và đóng cửa sổ khi worker bận. Inference thật vẫn thuộc M1B.

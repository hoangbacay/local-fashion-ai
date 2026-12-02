# Chính sách bảo mật dự án

- Tiến trình local chạy với quyền thường. Tkinter không mở listener. ComfyUI chỉ được phép bind loopback, không share hoặc public tunnel. Xác minh chính sách telemetry theo phiên bản và kiểm tra offline ở M7.
- Theo V3.3, workflow DRAFT chỉ có trong tài liệu hoặc test. Production từ chối gửi job trước khi có workflow và checkpoint đã xác minh. M1B vẫn chặn phát hành và triển khai PC.
- Dùng nguồn chính thức và phiên bản đã khóa. Giữ TLS verification, kiểm tra hash/chữ ký khi có. Không chạy script tải trực tiếp, installer không rõ nguồn, custom nodes hoặc model pickle.
- Repository Public đã được duyệt. Giữ ảnh, log riêng tư, secret, wheel, binary, model và venv ngoài Git/CI. Kiểm tra diff, tệp staged và phạm vi lịch sử liên quan trước mọi push. Chỉ dùng quyền GitHub đã cấp và tuân thủ quy tắc nhánh, PR và review bắt buộc khi tích hợp.
- Xin duyệt trước khi tải artifact mới, cài/đổi dependency, chạy mã ngoài lần đầu, mở mạng, dùng tài nguyên trả phí, đổi kiến trúc lớn, quyền hoặc visibility và phát hành. Việc tải, cài/chạy và kiểm thử GPU trên PC phải được duyệt theo các cổng riêng.
- Không thay thiết lập Windows, Defender, Firewall, SmartScreen, UAC, driver hoặc cấp quyền quản trị để chạy app. Xem [kế hoạch Windows](../INSTALL_WINDOWS.md).

## Kiểm soát tệp desktop M4

Ảnh local phải qua giới hạn bytes, guard container và đối chiếu định danh giữa tệp chọn và descriptor mở. Loại trừ reparse point ở phần tử cuối. Export chỉ ghi PNG đạt cấu trúc và whitelist chunk, rồi công bố nguyên tử bằng hardlink với chính sách không ghi đè. Không đánh đồng guard này với sandbox filesystem hoặc xác minh Windows. Test hồi quy chạy với fixture tổng hợp và không tạo credential. [Trạng thái M4](../PROJECT_STATUS.md)

## Quyền sử dụng ảnh

Trước từng job, người dùng xác nhận có quyền và sự đồng thuận cần thiết, với mục đích chỉnh trang phục. Giao diện và controller từ chối mặc định. Xác nhận không được ghi xuống đĩa. Đây là lời khai của người dùng, không phải xác minh tuổi, danh tính, quyền sở hữu hoặc sự đồng thuận. Không dùng dữ liệu trẻ em, ảnh không được phép hoặc tạo nội dung nhạy cảm. Kiểm thử cloud chỉ dùng dữ liệu tổng hợp. Preset đang hoạt động chỉ gồm các lựa chọn thời trang thông thường.

## Xử lý sự cố và báo cáo

Khi gặp checksum sai, chữ ký lỗi, secret bị lộ, artifact đáng ngờ, truy cập bất ngờ hoặc lỗ hổng nghiêm trọng, dừng thao tác liên quan, giữ bằng chứng trong phạm vi được phép và báo riêng cho chủ sở hữu. Báo revision, thành phần, triệu chứng, phạm vi và đề xuất xử lý đã lược bỏ dữ liệu nhạy cảm. Không chạy lại artifact, khôi phục file cách ly hoặc tự xóa bằng chứng. Nếu secret từng được commit, dừng phát hành và phối hợp thu hồi/đổi secret trước khi xử lý lịch sử. Chờ quyết định của chủ sở hữu để tiếp tục công việc liên quan.

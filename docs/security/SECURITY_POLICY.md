# Chính sách bảo mật dự án

- Tiến trình local chạy với quyền thường. Tkinter không mở listener. Diffusers chạy trong worker cách ly và chỉ đọc artifact local đã xác minh. ComfyUI dự phòng chỉ được bind loopback, không share hoặc public tunnel. Xác minh egress, timeout và cleanup ở từng hệ điều hành.
- Workflow DRAFT chỉ có trong tài liệu hoặc test. Cloud CPU đã qua M1B với Diffusers. Windows cần Security Gate riêng cho đúng artifact, checker và boundary mạng. Chờ chủ sở hữu duyệt trước triển khai PC hoặc phát hành Stable Release. [Chuẩn bị Windows](../INSTALL_WINDOWS.md)
- Dùng nguồn chính thức và phiên bản đã khóa. Giữ TLS verification, kiểm tra hash/chữ ký khi có. Không chạy script tải trực tiếp, installer không rõ nguồn, custom nodes hoặc model pickle.
- Repository Public đã được duyệt. Giữ ảnh, log riêng tư, secret, wheel, binary, model và venv ngoài Git/CI. Kiểm tra diff, tệp staged và phạm vi lịch sử liên quan trước mọi push. Chỉ dùng quyền GitHub đã cấp và tuân thủ quy tắc nhánh, PR và review bắt buộc khi tích hợp.
- Tuân thủ cơ chế tự chủ V4.0 và cổng kiểm tra tự động dưới đây. Chủ sở hữu duyệt riêng việc cấp quyền nền tảng, phát sinh chi phí ngoài phạm vi, tải hoặc cài/chạy trên PC, kiểm thử GPU mục tiêu và phát hành Stable Release. Giữ nguyên quyền tài khoản và visibility.
- Không thay thiết lập Windows, Defender, Firewall, SmartScreen, UAC, driver hoặc cấp quyền quản trị để chạy app. Xem [kế hoạch Windows](../INSTALL_WINDOWS.md).

## Cổng tự động Codex Cloud V4.0

Từ ngày 2026-12-08, chủ sở hữu cho phép tự động nghiên cứu, tải từ nguồn chính thức trong allowlist, xác minh, cài đặt cách ly và kiểm thử trên Codex Cloud. Áp dụng theo thứ tự nghiên cứu → tải staging → xác minh → audit → cài cách ly → kiểm thử → commit → push. Quy trình thay các lượt xin duyệt artifact và thực thi Cloud trong V3.0–V3.3. Giữ các cổng triển khai PC, Windows/GPU mục tiêu và stable release riêng. [Quy trình artifact](ARTIFACT_VERIFICATION.md)

- Trước cài hoặc chạy artifact, chốt publisher, revision, size, SHA-256 đối chiếu, license, lock dependency bắc cầu, advisory và kiểm tra nội dung. Ghi bằng chứng trong security manifest. Thiếu bằng chứng hoặc có rủi ro nghiêm trọng thì giữ artifact ngoài runtime, cách ly và tìm phương án thay thế.
- Chạy với quyền tối thiểu, thư mục và môi trường cách ly, không credential hoặc dữ liệu cá nhân, chặn Internet khi kiểm thử không cần mạng. Engine local chỉ bind loopback. Chỉ nạp weights safetensors đã xác minh, giữ kiểm soát nội dung và safety checker của engine. Không chạy remote code, unsafe pickle hoặc custom nodes chưa xác minh.
- Thay dependency hoặc engine trong phạm vi MVP chỉ sau khi xác minh an toàn, tương thích model, safety checker và contract backend. Chỉ một engine production. Khi mốc đạt tiêu chí, rà diff và dữ liệu công khai rồi tiếp tục qua quy trình Git đã cấp quyền. Một blocker chỉ dừng phần liên quan.

## Kiểm soát tệp desktop M4

Ảnh local phải qua giới hạn bytes, guard container và đối chiếu định danh giữa tệp chọn và descriptor mở. Loại trừ reparse point ở phần tử cuối. Export chỉ ghi PNG đạt cấu trúc và whitelist chunk, rồi công bố nguyên tử bằng hardlink với chính sách không ghi đè. Không đánh đồng guard này với sandbox filesystem hoặc xác minh Windows. Test hồi quy chạy với fixture tổng hợp và không tạo credential. [Trạng thái M4](../PROJECT_STATUS.md)

## Quyền sử dụng ảnh

Trước từng job, người dùng xác nhận có quyền và sự đồng thuận cần thiết, với mục đích chỉnh trang phục. Giao diện và controller từ chối mặc định. Xác nhận không được ghi xuống đĩa. Đây là lời khai của người dùng, không phải xác minh tuổi, danh tính, quyền sở hữu hoặc sự đồng thuận. Không dùng dữ liệu trẻ em, ảnh không được phép hoặc tạo nội dung nhạy cảm. Kiểm thử cloud chỉ dùng dữ liệu tổng hợp. Preset đang hoạt động chỉ gồm các lựa chọn thời trang thông thường.

## Xử lý sự cố và báo cáo

Khi gặp checksum sai, chữ ký lỗi, secret bị lộ, artifact đáng ngờ, truy cập bất ngờ hoặc lỗ hổng nghiêm trọng, dừng thao tác liên quan, giữ bằng chứng và báo riêng cho chủ sở hữu. Báo revision, thành phần, triệu chứng, phạm vi và hướng xử lý đã lược bỏ dữ liệu nhạy cảm. Không chạy lại artifact, khôi phục file cách ly hoặc tự xóa bằng chứng. Chủ động tìm phương án an toàn và tiếp tục phần độc lập. Nếu secret từng được commit, dừng phát hành và phối hợp thu hồi/đổi secret trước khi xử lý lịch sử. Nếu cần quyền nền tảng, chi phí hoặc quyết định về rủi ro hay license chưa giải quyết được, báo chủ sở hữu.

# Đặc tả Local Fashion AI

Local Fashion AI (LFA) là ứng dụng chỉnh sửa trang phục bằng text-based inpainting. Mục tiêu phát hành ổn định là V1.0.0. Giấy phép MIT cho mã nguồn là đề xuất đang chờ chủ sở hữu xác nhận. Giấy phép model và dependency được thẩm định riêng.

## MVP

- Nhập JPEG, PNG hoặc WebP và xem trước. Chọn preset, màu và vùng chỉnh sửa bằng mask. Cấu hình resolution, steps, CFG và seed.
- Preset dự kiến gồm bikini hai mảnh, đồ bơi một mảnh, đồ bơi thể thao, beachwear, váy body, váy dạ hội, váy xẻ tà, croptop, casual và công sở. Preset đồ bơi giới hạn ở mannequin và nhân vật trưởng thành hư cấu. Nếu ứng dụng chưa thực thi được giới hạn này một cách phù hợp thì giữ các preset liên quan ở trạng thái vô hiệu hóa.
- Hiển thị tình trạng engine/GPU thực tế, trạng thái job, lỗi, thời gian xử lý và hủy khi API hỗ trợ an toàn. Xem và so sánh trước/sau, xuất PNG/JPEG, tái sử dụng cấu hình, tạo lại và xóa kết quả local.
- Bảo toàn ảnh gốc và pixel ngoài mask trên canvas xuất khi kiểm thử chứng minh quy trình compositing giữ được chúng. Đánh giá khuôn mặt, tóc, tư thế và bối cảnh bằng fixture. JPEG là định dạng nén mất dữ liệu nên kiểm tra pixel chính xác trên bản composite hoặc PNG.
- Không hỗ trợ face swap, giả mạo khỏa thân, sexual deepfake, tình dục hóa trẻ vị thành niên hoặc chỉnh sửa nhạy cảm thiếu đồng thuận. Checkbox chỉ ghi nhận lời khai. Rà soát điều khoản, quyền riêng tư và pháp luật Việt Nam trước phát hành (**LEGAL REVIEW REQUIRED**).
- Thử đồ từ ảnh sản phẩm, thư viện nhân vật/trang phục, lịch sử, tự tạo mask, xuất độ phân giải cao, nhiều engine, bộ cài và batch processing nằm ngoài MVP.

## Phát triển cloud theo V3.2

Chủ sở hữu chấp thuận giữ repository GitHub ở chế độ Public. Codex có thể tự động commit, push và cập nhật main sau khi đạt tiêu chí milestone, rà soát dữ liệu công khai và tuân thủ quy tắc nhánh. Milestone kế tiếp chỉ bắt đầu khi xác minh milestone trước đã tích hợp trên remote main. V4.0 cho phép tự tải, xác minh, cài và chạy trong Codex Cloud theo cổng bảo mật. Triển khai PC, quyền nền tảng mới và stable release vẫn cần phê duyệt riêng. [Security Policy](security/SECURITY_POLICY.md)

## Runtime mục tiêu

V3.3 cho phép nghiệm thu M1A bằng contract và kiểm thử cloud, rồi triển khai phần backend M2 độc lập sau khi xác minh M1A trên remote main. M1B vẫn là cổng bắt buộc cho engine, model, workflow, inference và triển khai PC. SD 1.5 Base là ứng viên dự phòng chưa được duyệt. Workflow DRAFT không được dùng để gửi job production.

Windows 11, GTX 1660 SUPER 6 GB GDDR6, RAM từ 64 GB. Baseline đề xuất 512 × 512, batch 1, 20 steps, CFG 7, Euler, scheduler Normal, seed cấu hình được và ưu tiên low VRAM. Chỉ bổ sung 512 × 768 sau kiểm thử. Xác minh tương thích driver, PyTorch, CUDA runtime và ComfyUI trước khi chốt. Xử lý OOM bằng thông báo rõ và lựa chọn cấu hình đã kiểm chứng. Chuyển CPU cần quyết định rõ của người dùng.

Ứng dụng sau cài đặt hướng tới inference offline, UI và engine bind loopback, không cần cloud login hoặc API tạo ảnh trả phí. Windows/GPU, tốc độ và chất lượng inference chờ xác minh thực tế.

Xem [kiến trúc](ARCHITECTURE.md), [roadmap](ROADMAP.md) và [kế hoạch kiểm thử](TEST_PLAN.md).

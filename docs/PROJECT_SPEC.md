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

V3.3 tách nghiệm thu M1A (contract), M1B (runtime/model) và triển khai PC. M1B đã đạt cho Diffusers Cloud CPU với SD 1.5 Base Safetensors và Safety Checker CompVis. ComfyUI giữ làm phương án dự phòng với cổng runtime và workflow riêng. Triển khai local cần thẩm định artifact Windows, worker và phê duyệt chủ sở hữu. [An toàn Windows](INSTALL_WINDOWS.md)

Windows 11 x64, GTX 1660 SUPER Turing 6 GB GDDR6, compute capability 7.5 và RAM từ 64 GB. Baseline ứng viên Diffusers dùng 512 × 512 batch 1 và profile DDIM của Cloud RC. Thử FP16, offload, slicing và 512 × 768 theo ma trận M7 sau khi baseline đạt. Đối chiếu đúng driver, PyTorch/CUDA, DLL và worker trên máy đích. Xử lý OOM có giới hạn và giữ Safety Checker. Chuyển CPU cần quyết định rõ của người dùng. [Benchmark M7](M7_PREPARATION.md)

Ứng dụng sau cài đặt hướng tới inference offline trong worker cục bộ, không cần cloud login hoặc API tạo ảnh trả phí. Giao diện Tkinter và xử lý ảnh giữ contract hiện có. Windows/GPU, tốc độ và chất lượng trang phục ở máy đích chờ xác minh thực tế.

Xem [kiến trúc](ARCHITECTURE.md), [roadmap](ROADMAP.md) và [kế hoạch kiểm thử](TEST_PLAN.md).

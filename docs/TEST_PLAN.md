# Kế hoạch kiểm thử

| Mốc | Kiểm thử và bằng chứng |
| --- | --- |
| S0 | Đối chiếu HEAD với main, xác minh Git read và trạng thái nhánh PR, kiểm tra Python/Git, filesystem và policy mạng. Kiểm tra staged diff, liên kết tài liệu và quy tắc ignore bằng công cụ sẵn có. |
| M0 | Chạy unit test với `unittest` trên Python cloud hiện có. Cover config, logging và hợp đồng engine bằng test double trong thư mục test. Chạy Ruff sau khi được duyệt và xác minh artifact. |
| M1 | Dùng HTTP mock local để kiểm tra health, model availability, upload, submit, monitor, retrieval, timeout, lỗi, phục hồi và cleanup. Đối chiếu schema và mask bằng nguồn cho revision ComfyUI đã khóa. |
| M2–M3 | Fixture tổng hợp với JPEG/PNG/WebP, EXIF, mask, compositing, resize, trước/sau, xuất và xóa. Thử đường dẫn bất hợp lệ, ảnh vượt giới hạn, ảnh hỏng và nhiều job. Kiểm tra UI phản ánh đúng engine/status và không share. |
| M4–M6 | Regression, dependency audit, static analysis, secret scanning, Linux CPU và Windows GitHub-hosted. Kiểm tra quyền CI, action SHA, lock, license và reproducibility. Không tải model tự động trong CI. |
| M7 | Sau duyệt host, chạy smoke test Windows/GPU với ảnh tổng hợp hoặc có giấy phép, baseline 512 × 512, batch 1, 20 steps, CFG 7, Euler/Normal. Ghi seed, phiên bản OS/Python/PyTorch/CUDA/ComfyUI, model revision, thời gian, peak VRAM/RAM nếu đo được, lỗi và quan sát output. Kiểm tra local export, outbound và offline. |

Tách PASS, FAIL, SKIP, NOT RUN và NOT VERIFIED. Số test bằng 0 không được ghi là PASS. Không dùng mock hoặc kết quả cloud để xác nhận inference GPU.
